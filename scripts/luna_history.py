"""Compare the two frozen Luna studies on their common scenarios without API calls."""

import argparse
import json
import sqlite3
from collections import Counter
from contextlib import closing
from math import ceil
from pathlib import Path

from cinnamon_bench.cases import unique_fields
from scripts import analyze_gepa as paired
from scripts import beyond_combo, beyond_port
from scripts import luna_effort as current
from scripts import luna_effort_export as export
from scripts import luna_effort_report as report
from scripts import luna_effort_stats as stats

PRIOR = current.previous.search.DATA
OLD = ("B", "G", "S", "M", "V", "H")
KEYS = tuple(f"{a}_off_prior" for a in OLD) + tuple(
    k + "_recent" for k in stats.SETTINGS
)
CANCEL = {"N02", "N17", "N20", "S19"}  # Subset identified in the earlier paper.


def _read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_fields)


def _key(row):
    return f"{row['arm']}_{row['effort']}_{row['wave']}"


def published():
    """Use only the 48 common cases. Verify files and the shared host before matching."""
    old = _read(PRIOR / "protocol.json")
    new = _read(current.DATA / "protocol.json")
    if new != current.contract() or old["policies"] != beyond_port.REVIEWED:
        raise ValueError("Protocol mismatch")
    for file, digest in {**old["search"]["source"], **old["host"]}.items():
        if file in new["host"] and new["host"][file] != digest:
            raise ValueError("Shared host changed")
    for name, digest in old["data"].items():
        if current.g.digest((PRIOR / f"{name}.jsonl").read_bytes()) != digest:
            raise ValueError("Scenario file changed")
    ids = {c["id"] for c in current.previous.panel()}
    prior = _read(PRIOR / "runs.json") + _read(PRIOR / "combo-runs.json")
    latest = _read(current.DATA / "runs.json")
    return [{**r, "wave": "prior", "effort": "off"} for r in prior] + [
        {**r, "wave": "recent"} for r in latest if r["case_id"] in ids
    ]


def _arm(runs):
    times = sorted(r["elapsed_ms"] for r in runs.values())
    result = paired._summary(runs, 3)
    return {
        **result,
        "p50_elapsed_ms": result["median_elapsed_ms"],
        "p95_elapsed_ms": times[ceil(len(times) * 0.95) - 1],
        "mean_calls": result["calls"] / len(runs),
        "cancel_passes": sum(
            paired._passed(r) for (c, _), r in runs.items() if c in CANCEL
        ),
        "other_passes": sum(
            paired._passed(r) for (c, _), r in runs.items() if c not in CANCEL
        ),
    }


def analyze(rows):
    panel, n, repeats = paired._panel([{**r, "arm": _key(r)} for r in rows], KEYS)
    cases = {c["id"]: c for c in current.previous.panel()}
    if (
        n != 48
        or repeats != 3
        or len(cases) != 48
        or {r["repeat"] for r in rows} != {0, 1, 2}
    ):
        raise ValueError("Expected 48 scenarios and three repeats")
    for row in rows:
        case = cases.get(row["case_id"])
        if (
            not case
            or row["group"] != case["group"]
            or row["turns"] != len(case["turns"])
        ):
            raise ValueError("Scenario changed")
    arms = {name: _arm(runs) for name, runs in panel.items()}
    counts = {
        name: Counter(c for (c, _), r in runs.items() if paired._passed(r))
        for name, runs in panel.items()
    }
    splits = {}
    for name, chosen in (("cancel", CANCEL), ("other", set(cases) - CANCEL)):
        splits[name] = {
            "cases": len(chosen),
            "repeats": repeats,
            "pairs": len(chosen) * repeats,
            "arms": {
                key: _arm({k: v for k, v in entries.items() if k[0] in chosen})
                for key, entries in panel.items()
            },
        }
    comparisons = {}
    for name in KEYS[1:]:
        ref = KEYS[0]
        diff = paired._compare(panel[name], panel[ref])
        # Repeat numbers index independent draws. Only scenario-level changes
        # are meaningful across batches, so omit individual win/loss flips.
        comparisons[f"{name}_vs_{ref}"] = {
            k: diff[k] for k in ("delta", "net", "ci95", "sign_test")
        }
    return {
        "history": True,
        "panels": splits,
        "cancellation_ids": sorted(CANCEL),
        "cases": n,
        "repeats": repeats,
        "pairs": n * repeats,
        "arms": arms,
        "comparisons": comparisons,
        "clean_by_case": {
            c: {name: counts[name][c] for name in KEYS} for c in sorted(cases)
        },
    }


def _older(db, case, row):
    arm, repeat = row["arm"], row["repeat"]
    text = beyond_port.instruction(arm)
    phase = beyond_combo.PHASE if arm == "H" else "beyond-test-" + arm
    route = "B" if arm == "B" else "C"
    model = beyond_combo.MODEL if arm == "H" else f"gepa-{phase}-{route}"
    digest = current.g.digest(
        json.dumps([case, text, None, repeat], sort_keys=True).encode()
    )
    cid = f"{case['id']}-{repeat}-{digest}-1"
    record = db.execute(
        "SELECT trace FROM experiments WHERE phase=? AND model=? AND case_id=?",
        (phase, model, cid),
    ).fetchone()
    if not record or not record[0]:
        raise ValueError("Missing prior visit")
    saved = json.loads(record[0], object_pairs_hook=unique_fields)
    result = saved["result"]
    if saved["text"] != text or result["elapsed_ms"] != row["elapsed_ms"]:
        raise ValueError("Prior policy or time mismatch")
    # The prior verifier aborted on empty responses, so every completed
    # run with an audit received text. Whole-run timing lived in result.
    trace = {**saved["trace"], "empty_checks": 0, "latency_ms": result["elapsed_ms"]}
    receipts = current.meter.meter.receipts(db, model, cid)
    return export.project_visit(
        case, trace, receipts, arm, "off", repeat, phase, model, cid
    )


def private_runs(root, rows):
    cases = {c["id"]: c for c in current.previous.panel()}
    _, latest, _, _ = report.snapshot(root, current)
    index = {(r["case_id"], r["arm"], r["effort"], r["repeat"]): r for r in latest}
    runs = []
    with (
        current.meter.ledger_lock(root, exclusive=True) as path,
        closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db,
    ):
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        for row in rows:
            cid = row["case_id"]
            if row["wave"] == "prior":
                visit = _older(db, cases[cid], row)
            else:
                visit = index[cid, row["arm"], row["effort"], row["repeat"]]
            visit = {**visit, "wave": row["wave"]}
            projected = {**report.project(visit), "wave": row["wave"]}
            if any(projected[k] != v for k, v in row.items()):
                raise ValueError("Conversation differs from published measurements")
            runs.append(visit)
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    if bool(args.root) != bool(args.html):
        parser.error("Use --root and --html together for private export")
    rows = published()
    summary = analyze(rows)
    if args.html:
        runs = private_runs(args.root, rows)
        template = (current.DATA / "reader.html").read_text()
        report._write_private(
            args.html,
            export.build_html(template, current.previous.panel(), runs, summary),
        )
    print(json.dumps(summary, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
