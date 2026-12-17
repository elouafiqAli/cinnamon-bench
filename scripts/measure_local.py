"""Measure one hosted route. Reuse one private root for all models and both phases.

Run with the providers extra. Dollar limits cover estimated list prices. Unknown
charges stay reserved. Interrupted and failed cases require manual reconciliation.
"""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Event

REPO = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(REPO))

from cinnamon_bench.cases import DECISIONS

CAP = 8_000_000_000
OUTPUT = 512
SCHEMA = """
CREATE TABLE IF NOT EXISTS routes(
 model TEXT PRIMARY KEY, provider TEXT NOT NULL, model_id TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs(
 model TEXT, case_id TEXT, phase TEXT, fingerprint TEXT,
 state TEXT DEFAULT 'started', PRIMARY KEY(model,case_id));
CREATE TABLE IF NOT EXISTS receipts(
 model TEXT, case_id TEXT, phase TEXT, seq INTEGER, status TEXT,
 reserved_nusd INTEGER, input_tokens INTEGER, output_tokens INTEGER,
 cached_tokens INTEGER, cache_write_tokens INTEGER, cost_nusd INTEGER,
 cache_adjusted_nusd INTEGER, latency_ms REAL, http_status INTEGER,
 started_utc TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(model,case_id,seq));
"""


class StopRun(Exception):
    pass


def token():
    return subprocess.run(
        ["gcloud", "auth", "print-access-token"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        text=True,
        check=True,
        timeout=30,
    ).stdout.strip()


def costs(rate, inp, out, cached=0, write=0):
    if (
        any(type(n) is not int or n < 0 for n in (inp, out, cached, write))
        or not 0 < inp <= 100_000
        or not 0 < out <= OUTPUT
        or cached + write > inp
    ):
        raise ValueError("Invalid usage")
    # Rates have at most three fractional digits per million tokens.
    i, o, c = [
        round(x * 1000) for x in (rate.input_rate, rate.output_rate, rate.cached_rate)
    ]
    total = (inp + (3 * write + 1) // 2) * i + out * o
    return total, total - cached * (i - c)


def reserve(db, model, case_id, phase, seq, amount):
    with db:
        db.execute("BEGIN IMMEDIATE")
        used = db.execute(
            "SELECT coalesce(sum(coalesce(cost_nusd,reserved_nusd)),0) FROM receipts"
        ).fetchone()[0]
        if used + amount > CAP:
            raise StopRun("budget")
        if db.execute(
            "SELECT 1 FROM receipts WHERE model=? AND status IN ('held','rejected')",
            (model,),
        ).fetchone():
            raise StopRun("provider_stopped")
        return db.execute(
            """INSERT INTO receipts
        (model,case_id,phase,seq,status,reserved_nusd)
        VALUES(?,?,?,?,'pending',?)""",
            (model, case_id, phase, seq, amount),
        ).lastrowid


def elapsed(start):
    return round((time.perf_counter() - start) * 1000, 4)


def dispatch(db, args, cid, seq, provider, messages, tools):
    rate = provider.MODELS[args.model]
    maximum = costs(rate, 100_000, OUTPUT, 0, 100_000)[0]
    rid = reserve(db, args.model, cid, args.phase, seq, maximum)
    start = time.perf_counter()
    try:
        msg, usage = provider.generate(args.model, messages, tools, OUTPUT)
        latency = elapsed(start)
        counts = (
            usage["input_tokens"],
            usage["output_tokens"],
            usage.get("cached_tokens", 0),
            usage.get("cache_write_tokens", 0),
        )
        price, adjusted = costs(rate, *counts)
    except Exception as exc:  # noqa: BLE001 - keep provider and runtime text private
        code = getattr(exc, "status", None)
        if type(code) is not int or not 400 <= code <= 599:
            code = None
        rejected = code in (400, 401, 403, 404, 429)
        with db:
            db.execute(
                """UPDATE receipts SET status=?,latency_ms=?,http_status=?,
            cost_nusd=?,cache_adjusted_nusd=? WHERE rowid=?""",
                (
                    "rejected" if rejected else "held",
                    elapsed(start),
                    code,
                    0 if rejected else None,
                    0 if rejected else None,
                    rid,
                ),
            )
        raise StopRun(f"http_{code}" if code else "uncertain_usage") from None
    with db:
        db.execute(
            """UPDATE receipts SET status='settled',input_tokens=?,output_tokens=?,
        cached_tokens=?,cache_write_tokens=?,cost_nusd=?,cache_adjusted_nusd=?,
        latency_ms=?,http_status=200 WHERE rowid=?""",
            (*counts, price, adjusted, latency, rid),
        )
    return msg


def totals(rows):
    return {
        "calls": len(rows),
        "cost_usd": sum(r["cost_nusd"] or 0 for r in rows) / 1e9,
        "cache_adjusted_usd": sum(r["cache_adjusted_nusd"] or 0 for r in rows) / 1e9,
    }


def annotate(turns, rows):
    offset = 0
    for turn in turns:
        turn.pop("prompt", None)
        batch = rows[offset : offset + len(turn["events"])]
        for event, row in zip(turn["events"], batch, strict=True):
            event.update(
                cost_usd=row["cost_nusd"] / 1e9,
                cache_adjusted_usd=row["cache_adjusted_nusd"] / 1e9,
            )
        turn.update(totals(batch))
        offset += len(batch)
    if offset != len(rows):
        raise ValueError("Missing events")


def ready(turns):
    return any(
        t["decision"] in DECISIONS
        and t["answer"].strip()
        and any(tool["result_ids"] for tool in t["tools"])
        and t["events"]
        and t["events"][-1]["kind"] == "decide"
        and any(e["kind"] == "read" for e in t["events"])
        for t in turns
    )


def measure(args, cases, provider, play):
    root = args.root.resolve()
    if (
        root.is_relative_to(REPO)
        or not 1 <= args.jobs <= 32
        or args.model not in provider.MODELS
    ):
        raise StopRun("configuration")
    ids = [c["id"] for c in cases]
    if (
        not ids
        or len(set(ids)) != len(ids)
        or any(not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", cid) for cid in ids)
    ):
        raise StopRun("case_ids")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.stat().st_mode & 0o077:
        raise StopRun("root_must_be_private")
    out = root / args.model
    out.mkdir(mode=0o700, exist_ok=True)
    ledger = root / "ledger.sqlite"
    if out.is_symlink() or ledger.is_symlink():
        raise StopRun("symlink")
    fingerprint = hashlib.sha256(
        args.cases.read_bytes() + args.database.read_bytes()
    ).hexdigest()
    with closing(sqlite3.connect(ledger, timeout=30)) as db:
        db.executescript(SCHEMA)
        model = provider.MODELS[args.model]
        route = (getattr(model, "provider", ""), getattr(model, "model_id", ""))
        with db:
            if (
                db.execute("SELECT 1 FROM runs WHERE model=?", (args.model,)).fetchone()
                and not db.execute(
                    "SELECT 1 FROM routes WHERE model=?", (args.model,)
                ).fetchone()
            ):
                raise StopRun("missing_route")
            db.execute(
                "INSERT OR IGNORE INTO routes VALUES (?,?,?)", (args.model, *route)
            )
            if (
                db.execute(
                    "SELECT provider,model_id FROM routes WHERE model=?", (args.model,)
                ).fetchone()
                != route
            ):
                raise StopRun("route_changed")
        prior = dict(
            db.execute(
                "SELECT case_id,state FROM runs WHERE model=? AND fingerprint=?",
                (args.model, fingerprint),
            )
        )
        if db.execute(
            "SELECT 1 FROM runs WHERE model=? AND (fingerprint!=? OR state IN ('started','error'))",
            (args.model, fingerprint),
        ).fetchone():
            raise StopRun("reconcile_before_resume")
        if args.phase == "full" and prior.get(ids[0]) != "ready":
            raise StopRun("probe_required")
    stop = Event()

    def worker(case):
        cid = case["id"]
        if stop.is_set() or cid in prior:
            return
        with closing(sqlite3.connect(ledger, timeout=30)) as db:
            db.row_factory = sqlite3.Row
            with db:
                claimed = db.execute(
                    """INSERT OR IGNORE INTO runs(model,case_id,phase,fingerprint)
                VALUES(?,?,?,?)""",
                    (args.model, cid, args.phase, fingerprint),
                ).rowcount
            if not claimed:
                return
            seq = 0

            def generate(messages, tools):
                nonlocal seq
                seq += 1
                return dispatch(db, args, cid, seq, provider, messages, tools)

            start = time.perf_counter()
            result = {"model": args.model, "case_id": cid, "passed": False, "turns": []}
            state = "error"
            try:
                trace = play(case, generate, args.database)
                rows = receipts(db, args.model, cid)
                annotate(trace["turns"], rows)
                state = "done"
                if args.phase == "probe":
                    state = "ready" if ready(trace["turns"]) else "blocked"
                result.update(passed=trace["passed"], turns=trace["turns"])
            except Exception as exc:  # noqa: BLE001 - keep provider and runtime text private
                stop.set()
                state = "error"
                result["error"] = (
                    str(exc) if isinstance(exc, StopRun) else "execution_failed"
                )
            result.update(
                latency_ms=elapsed(start),
                state=state,
                **totals(receipts(db, args.model, cid)),
            )
            tmp = out / (cid + ".part")
            with tmp.open("x", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            tmp.replace(out / (cid + ".json"))
            with db:
                db.execute(
                    "UPDATE runs SET state=? WHERE model=? AND case_id=?",
                    (state, args.model, cid),
                )
            if state == "blocked":
                stop.set()

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(worker, cases[:1] if args.phase == "probe" else cases[1:]))
    if stop.is_set() or prior.get(ids[0]) == "blocked":
        raise StopRun("route_stopped")


def receipts(db, model, cid):
    return db.execute(
        "SELECT * FROM receipts WHERE model=? AND case_id=? ORDER BY seq", (model, cid)
    ).fetchall()


def main():
    from cinnamon_bench import local_agent, providers

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=providers.MODELS, required=True)
    for name in ["root", "database", "cases"]:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--phase", choices=("probe", "full"), required=True)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--gcloud", action="store_true")
    args = parser.parse_args()
    if args.gcloud:
        providers._access_token = token
    measure(args, json.loads(args.cases.read_bytes()), providers, local_agent.play)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except StopRun as exc:
        raise SystemExit(str(exc)) from None
    except Exception:  # noqa: BLE001 - never echo private exception details
        raise SystemExit("Local measurement failed") from None
