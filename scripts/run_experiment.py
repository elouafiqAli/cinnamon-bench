"""Billable comparison on frozen city and guided panels. Run probe, pilot, full
in order for each variant, sharing one private --root across all variants.

After all jobs stop, --stage recover is a separate offline operation. It
archives only unfinished work after a clean HTTP 400 or 429 rejection.
It never retries a request. Rerun the interrupted stage separately.
"""

import argparse
import fcntl
import hashlib
import json
import os
import sqlite3
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cinnamon_bench.cases import DECISIONS, PANEL_SHA256, panel, schedule, unique_fields
from scripts import measure_local as meter
from scripts import package_local as package
from scripts.build_local import database
from scripts.measure_local import StopRun

CAP = 45_000_000_000
RETRY_COUNTS = range(6)
SCHEMA = (
    meter.SCHEMA
    + """
CREATE TABLE IF NOT EXISTS experiments(
 model TEXT, case_id TEXT, phase TEXT, trace TEXT, PRIMARY KEY(model,case_id));
CREATE TABLE IF NOT EXISTS variants(model TEXT PRIMARY KEY, fingerprint TEXT NOT NULL);
"""
)


def frozen(name):
    raw = package.regular(package.ROOT, package.DATA + name)
    if package.sha(raw) != package.PINNED[name]:
        raise StopRun("snapshot_changed")
    return json.loads(raw, object_pairs_hook=unique_fields)


def stages(*, pilot_ids=None):
    city = [("city", c) for c in schedule(panel(), "primary")]
    guided = [("guided", c) for c in frozen("cases.json")]
    if (
        len(city) != 160
        or len(guided) != 24
        or len({c["id"] for _, c in city + guided}) != 184
        or city[0][1]["id"] != "T01"
        or guided[0][1]["id"] != "CHI-L1A"
    ):
        raise StopRun("unexpected_panel")
    probe, pilot, full = city[:1] + guided[:1], city[:10] + guided[:4], city + guided
    if pilot_ids is not None:
        pilot = [item for item in full if item[1]["id"] in pilot_ids]
        if len(pilot) != len(pilot_ids) or any(item not in pilot for item in probe):
            raise StopRun("unexpected_pilot")
    return probe, pilot, full


def fingerprint(route):
    settings = [
        route,
        PANEL_SHA256,
        package.PINNED["cases.json"],
        package.PINNED["records.json"],
    ]
    return hashlib.sha256(
        json.dumps(settings, sort_keys=True, default=vars).encode()
    ).hexdigest()


def ledger_path(root, *, create):
    path = root / "ledger.sqlite"
    if (
        root.is_symlink()
        or root.resolve().is_relative_to(meter.REPO)
        or path.is_symlink()
    ):
        raise StopRun("private_directory_required")
    if create:
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
    elif not path.is_file():
        raise StopRun("missing_ledger")
    if root.stat().st_mode & 0o077:
        raise StopRun("root_must_be_private")
    return path


@contextmanager
def ledger_lock(root, *, exclusive=False):
    """Cover the whole stage, including periods between SQLite transactions."""
    path = ledger_path(root, create=not exclusive)
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        mode = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
        try:
            fcntl.flock(fd, mode | fcntl.LOCK_NB)
        except BlockingIOError:
            raise StopRun("active_jobs") from None
        yield path
    finally:
        os.close(fd)


def initialize(args, route):
    path = ledger_path(args.root, create=True)
    signature = fingerprint(route)
    key = (args.model,)
    with closing(sqlite3.connect(path, timeout=60)) as db, db:
        db.executescript(SCHEMA)
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT OR IGNORE INTO variants VALUES (?,?)", (*key, signature))
        if db.execute(
            "SELECT fingerprint FROM variants WHERE model=?", key
        ).fetchone() != (signature,):
            raise StopRun("route_changed")
        if db.execute(
            """SELECT 1 FROM receipts LEFT JOIN experiments USING(model,case_id,phase)
            WHERE model=? AND (status!='settled' OR trace IS NULL)""",
            key,
        ).fetchone():
            raise StopRun("reconcile_before_resume")
        prior = {}
        for cid, raw in db.execute(
            "SELECT case_id,trace FROM experiments WHERE model=?", key
        ):
            if raw is None:
                raise StopRun("reconcile_before_resume")
            prior[cid] = json.loads(raw, object_pairs_hook=unique_fields)
    return path, prior


def spent(db):
    used = db.execute(
        "SELECT coalesce(sum(coalesce(cost_nusd,reserved_nusd)),0) FROM receipts"
    ).fetchone()[0]
    if db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='interrupted'"
    ).fetchone():
        used += db.execute(
            "SELECT coalesce(sum(coalesce(cost_nusd,reserved_nusd)),0) FROM interrupted"
        ).fetchone()[0]
    return used


def recover(root, model, *, timeout_route=None):
    """Move interrupted receipts into a numbered archive without releasing spend."""
    with (
        ledger_lock(root, exclusive=True) as path,
        closing(
            sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=0)
        ) as db,
        db,
    ):
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN EXCLUSIVE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS interrupted AS SELECT *, 0 AS attempt FROM receipts WHERE 0"
        )
        # A timeout never releases the reservation. Only an explicit offline
        # review can move a full-duration transport hold into the archive.
        if db.execute(
            """SELECT 1 FROM receipts WHERE status IS NULL OR status NOT IN ('settled','rejected','held')
            UNION ALL SELECT 1 FROM interrupted WHERE status IS NULL OR status NOT IN ('settled','rejected','held')"""
        ).fetchone():
            raise StopRun("unresolved_usage")
        held = db.execute(
            """SELECT r.model, r.latency_ms, r.reserved_nusd, e.model, e.trace,
            r.http_status,r.input_tokens,r.output_tokens,r.cached_tokens,r.cache_write_tokens,
            r.cost_nusd,r.cache_adjusted_nusd FROM receipts r LEFT JOIN experiments e
            USING(model,case_id,phase) WHERE status='held'"""
        ).fetchall()
        if held and timeout_route is None:
            raise StopRun("unresolved_usage")
        rejected = db.execute(
            """SELECT http_status,cost_nusd,cache_adjusted_nusd,e.model,e.trace
            FROM receipts r LEFT JOIN experiments e USING(model,case_id,phase)
            WHERE r.model=? AND status='rejected'""",
            (model,),
        ).fetchall()
        if timeout_route is not None:
            bound = maximum_cost(timeout_route)
            if (
                rejected
                or not any(r[0] == model for r in held)
                or any(
                    ms is None
                    or ms < 60_000
                    or amount != bound
                    or owner != model
                    or any(v is not None for v in fields)
                    for route, ms, amount, owner, *fields in held
                    if route == model
                )
                or db.execute(
                    "SELECT fingerprint FROM variants WHERE model=?", (model,)
                ).fetchone()
                != (fingerprint(timeout_route),)
            ):
                raise StopRun("unverified_hold")
        elif not rejected or any(
            code not in (400, 429)
            or cost != 0
            or adjusted != 0
            or owner != model
            or trace is not None
            for code, cost, adjusted, owner, trace in rejected
        ):
            raise StopRun("clean_rejection_required")
        before = spent(db)
        attempt = db.execute(
            "SELECT coalesce(max(attempt),0)+1 FROM interrupted WHERE model=?", (model,)
        ).fetchone()[0]
        archived = db.execute(
            """INSERT INTO interrupted SELECT r.*,?
            FROM receipts r JOIN experiments e USING(model,case_id,phase)
            WHERE r.model=? AND e.trace IS NULL""",
            (attempt, model),
        ).rowcount
        removed = db.execute(
            """DELETE FROM receipts WHERE model=? AND case_id IN
            (SELECT case_id FROM experiments WHERE model=? AND trace IS NULL)""",
            (model, model),
        ).rowcount
        cases = db.execute(
            "DELETE FROM experiments WHERE model=? AND trace IS NULL", (model,)
        ).rowcount
        if not cases or not archived or removed != archived or spent(db) != before:
            raise StopRun("archive_mismatch")
        return {"attempt": attempt, "cases": cases, "receipts": archived}


def reserve(db, model, cid, phase, seq, maximum, stop, *, cap_nusd=None):
    # The sum and pending entry must share a write transaction across processes.
    if cap_nusd is not None and (type(cap_nusd) is not int or cap_nusd <= 0):
        raise StopRun("configuration")
    limit = min(CAP, cap_nusd) if cap_nusd is not None else CAP
    with db:
        db.execute("BEGIN IMMEDIATE")
        if (
            stop.is_set()
            or db.execute(
                "SELECT 1 FROM receipts WHERE model=? AND status IN ('held','rejected')",
                (model,),
            ).fetchone()
        ):
            raise StopRun("route_stopped")
        if spent(db) + maximum > limit:
            raise StopRun("budget")
        return db.execute(
            """INSERT INTO receipts(model,case_id,phase,seq,status,reserved_nusd)
            VALUES(?,?,?,?,'pending',?)""",
            (model, cid, phase, seq, maximum),
        ).lastrowid


def prices(route, usage):
    inp, out = usage["input_tokens"], usage["output_tokens"]
    cached, write = usage.get("cached_tokens", 0), usage.get("cache_write_tokens", 0)
    counts = (inp, out, cached, write)
    if (
        any(type(n) is not int for n in counts)
        or not 0 < inp <= 100_000
        or not 0 < out <= route.limit
        or not 0 <= cached <= inp
        or write
    ):
        raise ValueError("Invalid usage")
    rate = route.rate
    ir, op, cr = [
        round(x * 1000) for x in (rate.input_rate, rate.output_rate, rate.cached_rate)
    ]
    total = inp * ir + out * op
    return (*counts, total, total - cached * (ir - cr))


def archive_throttle(db, model, rid, *, status=429):
    """Move a rejected request to its own unbilled, one-dispatch attempt."""
    if status not in (400, 429):
        raise StopRun("invalid_rejection")
    db.execute(
        "CREATE TABLE IF NOT EXISTS interrupted AS SELECT *, 0 AS attempt FROM receipts WHERE 0"
    )
    number = db.execute(
        "SELECT coalesce(max(attempt),0)+1 FROM interrupted WHERE model=?", (model,)
    ).fetchone()[0]
    archived = db.execute(
        """INSERT INTO interrupted SELECT r.*,? FROM receipts r WHERE rowid=?
        AND model=? AND status='rejected' AND http_status=?
        AND cost_nusd=0 AND cache_adjusted_nusd=0
        AND input_tokens IS NULL AND output_tokens IS NULL
        AND cached_tokens IS NULL AND cache_write_tokens IS NULL""",
        (number, rid, model, status),
    ).rowcount
    if archived != 1:
        raise StopRun("throttle_archive_failed")
    db.execute(
        "UPDATE interrupted SET seq=1 WHERE model=? AND attempt=?", (model, number)
    )
    db.execute("DELETE FROM receipts WHERE rowid=?", (rid,))


def maximum_cost(route):
    return round(
        (250_000 * route.rate.input_rate + route.limit * route.rate.output_rate) * 1000
    )


def dispatch(
    db, provider, model, cid, phase, seq, stop, messages, tools, retries=0, delay=2
):
    route = provider.ROUTES[model]
    maximum = maximum_cost(route)
    try:
        rid = reserve(
            db,
            model,
            cid,
            phase,
            seq,
            maximum,
            stop,
            cap_nusd=getattr(provider, "cap_nusd", None),
        )
    except StopRun:
        # A first reservation that never dispatched may safely release its
        # empty claim. Never discard a partially paid or uncertain attempt.
        if seq == 1:
            with db:
                db.execute(
                    """DELETE FROM experiments WHERE model=? AND case_id=? AND phase=?
                       AND trace IS NULL AND NOT EXISTS (
                         SELECT 1 FROM receipts WHERE model=? AND case_id=?)""",
                    (model, cid, phase, model, cid),
                )
        raise
    start = time.perf_counter()
    try:
        msg, usage = provider.generate(model, messages, tools)
        fields = prices(route, usage)
        if not 0 <= fields[-1] <= fields[-2] <= maximum:
            raise ValueError("Invalid cost")
    except Exception as exc:  # noqa: BLE001 - keep provider text private
        code = getattr(exc, "status", None)
        if type(code) is not int or not 400 <= code <= 599:
            code = None
        rejected = code in (400, 401, 403, 404, 429)
        # Some Luna requests have received isolated 400s. Only an opted-in
        # study may replay the identical request once after a clean rejection.
        retry_400 = code == 400 and getattr(provider, "retry_clean_400", False)
        retry = (code == 429 or retry_400) and retries > 0
        if not retry:
            stop.set()
        cost = 0 if rejected else None
        with db:
            db.execute(
                """UPDATE receipts SET status=?,latency_ms=?,http_status=?,
                cost_nusd=?,cache_adjusted_nusd=? WHERE rowid=?""",
                (
                    "rejected" if rejected else "held",
                    meter.elapsed(start),
                    code,
                    cost,
                    cost,
                    rid,
                ),
            )
            if retry:
                archive_throttle(db, model, rid, status=code)
        if retry:
            if stop.wait(delay):
                raise StopRun("route_stopped") from None
            return dispatch(
                db,
                provider,
                model,
                cid,
                phase,
                seq,
                stop,
                messages,
                tools,
                0 if retry_400 else retries - 1,
                min(delay * 2, 32),
            )
        raise StopRun(f"http_{code}" if code else "uncertain_usage") from None
    with db:
        db.execute(
            """UPDATE receipts SET status='settled',input_tokens=?,output_tokens=?,
            cached_tokens=?,cache_write_tokens=?,cost_nusd=?,cache_adjusted_nusd=?,
            latency_ms=?,http_status=200 WHERE rowid=?""",
            (*fields, meter.elapsed(start), rid),
        )
    return msg


def validate(done, probe, pilot):
    for phase, case in probe:
        if trace := done.get(case["id"]):
            turns = trace["turns"]
            ready = (
                meter.ready(turns)
                if phase == "guided"
                else any(
                    t["reads"]
                    and t["decision"] in DECISIONS
                    and t["answer"].strip()
                    and t["events"][-1]["kind"] == "decide"
                    and any(e["kind"] == "read" for e in t["events"])
                    for t in turns
                )
            )
            if not ready:
                raise StopRun("failed_probe")
    invalid = sum(
        t["decision"] == "invalid"
        for _, case in pilot
        for t in done.get(case["id"], {}).get("turns", [])
    )
    if invalid >= 3:
        raise StopRun("failed_pilot")


def run(args, provider, city_play, guided_play):
    retries = getattr(args, "retry_429", 0)
    if (
        args.model not in provider.ROUTES
        or not 1 <= args.jobs <= 32
        or type(retries) is not int
        or retries not in RETRY_COUNTS
    ):
        raise StopRun("configuration")
    with ledger_lock(args.root):
        return measure(args, provider, city_play, guided_play)


def measure(args, provider, city_play, guided_play):
    probe, pilot, full = stages(pilot_ids=getattr(args, "pilot_ids", None))
    target, required, workers = {
        "probe": (probe, [], 1),
        "pilot": (pilot, probe, min(3, args.jobs)),
        "full": (full, pilot, args.jobs),
    }[args.stage]
    path, done = initialize(args, provider.ROUTES[args.model])
    validate(done, probe, pilot)
    if any(case["id"] not in done for _, case in required):
        raise StopRun("probe_required" if args.stage == "pilot" else "pilot_required")
    todo = [item for item in target if item[1]["id"] not in done]
    stop = Event()

    def worker(item):
        phase, case = item
        cid = case["id"]
        if stop.is_set():
            return None
        try:
            with closing(sqlite3.connect(path, timeout=60)) as db:
                db.row_factory = sqlite3.Row
                # A claim survives crashes and prevents concurrent duplicate runs.
                with db:
                    db.execute(
                        "INSERT INTO experiments VALUES(?,?,?,NULL)",
                        (args.model, cid, phase),
                    )
                seq = 0

                def generate(messages, tools):
                    nonlocal seq
                    seq += 1
                    return dispatch(
                        db,
                        provider,
                        args.model,
                        cid,
                        phase,
                        seq,
                        stop,
                        messages,
                        tools,
                        getattr(args, "retry_429", 0),
                    )

                start = time.perf_counter()
                trace = (
                    city_play(case, generate)
                    if phase == "city"
                    else guided_play(case, generate, snapshot)
                )
                elapsed = meter.elapsed(start)
                rows = meter.receipts(db, args.model, cid)
                if (
                    not rows
                    or len(rows) != sum(len(t["events"]) for t in trace["turns"])
                    or len(trace["turns"]) != len(case["turns"])
                    or any(r["status"] != "settled" for r in rows)
                ):
                    raise StopRun("inconsistent_dispatches")
                trace.update(
                    model=args.model,
                    case_id=cid,
                    latency_ms=elapsed,
                    **meter.totals(rows),
                )
                with db:
                    db.execute(
                        "UPDATE experiments SET trace=? WHERE model=? AND case_id=? AND trace IS NULL",
                        (
                            json.dumps(trace, ensure_ascii=False, allow_nan=False),
                            args.model,
                            cid,
                        ),
                    )
                return trace
        except BaseException:
            stop.set()
            raise

    with TemporaryDirectory() as temp:
        snapshot = Path(temp) / "directory.sqlite"
        database(snapshot, frozen("records.json"))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            # Gate each probe and small pilot batch before scheduling the next.
            width = len(full) if args.stage == "full" else workers
            try:
                for start in range(0, len(todo), width):
                    for trace in pool.map(worker, todo[start : start + width]):
                        if trace is not None:
                            done[trace["case_id"]] = trace
                            if args.stage == "full" and len(done) % 10 == 0:
                                print(
                                    f"{args.model} {len(done)} / {len(full)}",
                                    flush=True,
                                )
                    validate(done, probe, pilot)
                    print(f"{args.model} {len(done)} / {len(full)}", flush=True)
            finally:
                # A keyboard interrupt must stop dispatch before pool shutdown
                # waits for workers already in flight.
                stop.set()
    return len(done)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument(
        "--stage",
        choices=("probe", "pilot", "full", "recover", "hold-timeouts"),
        required=True,
    )
    parser.add_argument(
        "--retry-429",
        type=int,
        default=0,
        choices=RETRY_COUNTS,
        help="Retry only explicit HTTP 429 rejections with exponential backoff",
    )
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument(
        "--gcloud",
        action="store_true",
        help="Use the signed-in gcloud account for Vertex AI",
    )
    args = parser.parse_args()
    if args.stage == "recover":
        print(json.dumps(recover(args.root, args.model)))
        return

    from cinnamon_bench import agent, experiment, local_agent

    if args.stage == "hold-timeouts":
        if args.model not in experiment.ROUTES:
            raise StopRun("configuration")
        print(
            json.dumps(
                recover(
                    args.root, args.model, timeout_route=experiment.ROUTES[args.model]
                )
            )
        )
        return
    if args.gcloud:
        experiment.api._access_token = meter.token
    run(args, experiment, agent.play, local_agent.play)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except StopRun as exc:
        raise SystemExit(str(exc)) from None
    except Exception:  # noqa: BLE001 - never expose secrets
        raise SystemExit("Experiment stopped, check the private ledger") from None
