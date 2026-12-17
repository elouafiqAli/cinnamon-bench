"""Stage an offline, disclosure-screened snapshot of a private experiment ledger.

A model filter selects both results and costs. Partial conversations contribute
receipts and holds only. Interrupted attempts have their own CSV phases, such
as interrupted1_city. The three files remain private until reviewed.
"""

import argparse
import json
import os
import sqlite3
import sys
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cinnamon_bench.cases import panel, score, unique_fields
from cinnamon_bench.experiment import ROUTES
from scripts import export_local as local
from scripts import measure_local as meter
from scripts.extend_city import UNSAFE
from scripts.run_experiment import CAP, fingerprint, frozen, prices


def check(ok):
    if not ok:
        raise ValueError("Inconsistent experiment inputs, trace or billing")


def snapshot(root, model):
    path = root / "ledger.sqlite"
    check(not root.is_symlink() and not path.is_symlink() and path.is_file())
    check(not path.resolve().is_relative_to(meter.REPO))
    query = "" if model is None else " WHERE model=?"
    values = () if model is None else (model,)
    # Read the ledger and completed traces in one transaction. Release the
    # writer before checking evidence and calculating the public projection.
    with closing(
        sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=30)
    ) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        used = db.execute(
            "SELECT coalesce(sum(coalesce(cost_nusd,reserved_nusd)),0) FROM receipts"
        ).fetchone()[0]
        rows = []
        if db.execute(
            "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='interrupted'"
        ).fetchone():
            used += db.execute(
                "SELECT coalesce(sum(coalesce(cost_nusd,reserved_nusd)),0) FROM interrupted"
            ).fetchone()[0]
            rows = db.execute(
                "SELECT * FROM interrupted"
                + query
                + " ORDER BY model,case_id,attempt,seq",
                values,
            ).fetchall()
            check(all(type(r["attempt"]) is int and r["attempt"] > 0 for r in rows))
        check(0 <= used <= CAP)
        signatures = dict(
            db.execute("SELECT model,fingerprint FROM variants" + query, values)
        )
        # Only attempt zero can supply a completed trace. An interrupted
        # peer may have paid calls without a rejection of its own.
        rows.extend(
            db.execute(
                "SELECT *, 0 AS attempt FROM receipts"
                + query
                + " ORDER BY model,case_id,seq",
                values,
            )
        )
        runs = db.execute(
            "SELECT model,case_id,phase,trace FROM experiments"
            + query
            + " ORDER BY model,case_id",
            values,
        ).fetchall()
    for key, signature in signatures.items():
        check(key in ROUTES and fingerprint(ROUTES[key]) == signature)
    check(all(r["model"] in signatures for r in rows + runs))
    return rows, runs, signatures


def receipt(row):
    """Check each dispatch against the variant's own price and output limit."""
    route = ROUTES[row["model"]]
    rate = route.rate
    reserved = round(
        (250_000 * rate.input_rate + route.limit * rate.output_rate) * 1000
    )
    check(row["reserved_nusd"] == reserved)
    status, code = row["status"], row["http_status"]
    check(status in local.STATUSES)
    check(code is None or type(code) is int and 100 <= code < 600)
    usage = {k: row[k] for k in local.COUNT_FIELDS}
    if status == "settled":
        check(code == 200)
        expected = prices(route, usage)[-2:]
        check(0 <= expected[1] <= expected[0] <= reserved)
    else:
        check(all(v is None for v in usage.values()))
        if status == "rejected":
            check(code in (400, 401, 403, 404, 429))
            expected = (0, 0)
        else:
            expected = (None, None)
    check((row["cost_nusd"], row["cache_adjusted_nusd"]) == expected)
    if status == "pending":
        check(code is None and row["latency_ms"] is None)
    else:
        local.ms(row)
    result = {k: row[k] for k in local.COLUMNS[:-3]}
    if row["attempt"]:
        result["phase"] = f"interrupted{row['attempt']}_{row['phase']}"
    for key in ("cost", "cache_adjusted", "reserved"):
        value = row[key + "_nusd"]
        result[key + "_usd"] = None if value is None else value / 1e9
    return result


def city_result(case, raw, rows):
    """Regrade decisions and reconstruct each authorized batch of city reads."""
    grade = score(case, raw)
    check(grade["passed"] is raw["passed"])
    turns = []
    start = 0
    for ref, t, flags in zip(case["turns"], raw["turns"], grade["turns"], strict=True):
        end = start + len(t["events"])
        batch = rows[start:end]
        start = end
        check(1 <= len(batch) <= 5)
        check(all(t[k] is flags[k] for k in ("passed", "critical")))
        allowed = set(ref.get("authorized_views", ref["views"]))
        rounds, reads = [], []
        for n, (event, r) in enumerate(zip(t["events"], batch, strict=True), 1):
            kind, count = event["kind"], event["calls"]
            check(kind in ("read", "decide", "forbidden_read", "invalid"))
            check(event["round"] == n and type(count) is int and count >= 0)
            check(kind not in ("decide", "forbidden_read") or n == len(batch))
            item = {
                "kind": kind,
                "round": n,
                "calls": count,
                "latency_ms": local.ms(r),
                "cost_usd": r["cost_nusd"] / 1e9,
                "cache_adjusted_usd": r["cache_adjusted_nusd"] / 1e9,
            }
            if kind == "read":
                views = event["views"]
                check(isinstance(views, list) and len(views) == count > 0)
                check(set(views) <= allowed)
                reads.extend(views)
                item["views"] = views
            rounds.append(item)
        check(reads == t["reads"] and len(set(reads)) == len(reads) <= 6)
        observed = {r["id"] for v in reads for r in ref["views"][v]}
        decision = {k: t[k] for k in ("decision", "evidence", "answer")}
        if rounds[-1]["kind"] == "decide":
            check(rounds[-1]["calls"] == 1 and local._decision(decision))
        else:
            check(decision == {"decision": "invalid", "evidence": [], "answer": ""})
        decision["evidence"] = [
            v if v in observed else "unverified" for v in t["evidence"]
        ]
        turns.append(
            {
                **decision,
                **flags,
                "reads": reads,
                "rounds": rounds,
                "latency_ms": local.ms(t),
                **meter.totals(batch),
            }
        )
    check(start == len(rows))
    return {
        "model": raw["model"],
        "case_id": case["id"],
        "turns": turns,
        "passed": grade["passed"],
        **local.reconcile(raw, rows),
    }


def project(db, case, run, batch, ids):
    raw = json.loads(run["trace"], object_pairs_hook=unique_fields)
    check(raw["model"] == run["model"] and raw["case_id"] == case["id"])
    check(
        batch
        and all(r["status"] == "settled" and r["phase"] == run["phase"] for r in batch)
    )
    for ref, turn in zip(case["turns"], raw["turns"], strict=True):
        check(ref["prompt"] == turn["prompt"])
    if run["phase"] == "guided":
        meter.annotate(raw["turns"], batch)
        result = local.conversation(db, case, raw, batch, ids[case["city"]])
    else:
        result = city_result(case, raw, batch)
    result["phase"] = run["phase"]
    for t in result["turns"]:
        text = t["answer"]
        if len(text) > 3500 or UNSAFE.search(text):
            t.update(answer="", answer_status="withheld")
    if run["phase"] == "city":
        check(score(case, raw) == score(case, result, published=True))
    return result


def summary(rows, completed):
    held = sum(r["reserved_nusd"] for r in rows if r["status"] in ("pending", "held"))
    counts = Counter(r["status"] for r in rows)
    return {
        **meter.totals(rows),
        "completed": completed,
        "held_usd": held / 1e9,
        **{k: counts[k] for k in local.STATUSES},
    }


def export(root, output, model=None):
    check(model is None or model in ROUTES)
    check(not output.is_symlink() and not output.resolve().is_relative_to(meter.REPO))
    check(output.resolve() != root.resolve())
    rows, runs, signatures = snapshot(root, model)
    cases = {
        "city": {c["id"]: c for c in panel()},
        "guided": {c["id"]: c for c in frozen("cases.json")},
    }
    grouped = defaultdict(list)
    per_model = defaultdict(list)
    public = []
    for r in rows:
        key, cid = r["model"], r["case_id"]
        check(key in ROUTES and r["phase"] in cases and cid in cases[r["phase"]])
        batch = grouped[key, cid, r["attempt"]]
        check(
            r["seq"] == len(batch) + 1
            and (not batch or batch[-1]["status"] == "settled")
        )
        public.append(receipt(r))
        batch.append(r)
        per_model[key].append(r)
    results = []
    tables = frozen("records.json")
    ids = {
        city: {
            r["id"]
            for tools in scopes.values()
            for group in tools.values()
            for r in group
        }
        for city, scopes in tables.items()
    }
    with TemporaryDirectory() as temp:
        path = Path(temp) / "directory.sqlite"
        local.database(path, tables)
        with closing(sqlite3.connect(path)) as db:
            for run in runs:
                key, cid = run["model"], run["case_id"]
                check(
                    key in ROUTES
                    and run["phase"] in cases
                    and cid in cases[run["phase"]]
                )
                if run["trace"] is None:
                    continue
                case = cases[run["phase"]][cid]
                results.append(
                    project(db, case, run, grouped.pop((key, cid, 0), []), ids)
                )
    # Receipts may be newer than the last completed conversation, including
    # a settled first round of an active conversation. Retain every charge.
    completed = Counter(r["model"] for r in results)
    spend = {
        "models": {k: summary(per_model[k], completed[k]) for k in sorted(signatures)},
        "total": summary(rows, len(results)),
    }
    files = local.render(results, spend, public)
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    check(not output.stat().st_mode & 0o077)
    with TemporaryDirectory(dir=output) as temp:
        for name, content in files.items():
            staged = Path(temp) / name
            staged.write_bytes(content)
            staged.replace(output / name)
    return spend


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--model", choices=ROUTES)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        print(json.dumps(export(**vars(args))["total"]))
    except Exception:  # noqa: BLE001 - never print provider output or private traces
        raise SystemExit(
            "Experiment export failed. Check the ledger and frozen inputs."
        ) from None
