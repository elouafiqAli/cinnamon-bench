"""Compare two completed NOOA runs offline. Print only aggregate measurements."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import run_experiment as runner
from scripts.analyze_experiment import paired
from scripts.dspy_nooa import MODELS, PILOT_IDS, STAGES, provider
from scripts.export_experiment import project
from scripts.reader import measure


def arm(db, directory, ids, model, phase, cases):
    runs = {}
    for case in cases:
        cid = case["id"]
        run = db.execute(
            "SELECT * FROM experiments WHERE model=? AND phase=? AND case_id=?",
            (model, phase, cid),
        ).fetchone()
        if not run or not run["trace"]:
            raise runner.StopRun("incomplete_stage")
        rows = runner.meter.receipts(db, model, cid)
        if not rows or any(
            r["seq"] != i or r["status"] != "settled" or r["cost_nusd"] is None
            for i, r in enumerate(rows, 1)
        ):
            raise runner.StopRun("unsettled_or_missing_receipts")
        # Regrade the host actions, replay guided lookups and reconcile the bill.
        runs[cid] = project(directory, case, run, rows, ids)
    flags = {
        (cid, i)
        for cid, run in runs.items()
        for i, turn in enumerate(run["turns"])
        if turn["critical"]
    }
    return runs, flags, summary(db, model, phase, runs, flags)


def summary(db, model, phase, runs, critical):
    data = measure(list(runs.values()))
    turns = [t for run in runs.values() for t in run["turns"]]
    archived = []
    if db.execute(
        "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='interrupted'"
    ).fetchone():
        archived = [
            row
            for row in db.execute(
                "SELECT * FROM interrupted WHERE model=? AND phase=?", (model, phase)
            )
            if row["case_id"] in runs
        ]
        if any(
            r["status"] not in ("settled", "rejected") or r["cost_nusd"] is None
            for r in archived
        ):
            raise runner.StopRun("unsettled_archived_receipts")
    return {
        "model": model,
        "passed": data["passed"],
        "passed_turns": sum(t["passed"] for t in turns),
        "missing_reads": sum(not t["required_reads"] for t in turns),
        "wrong_decisions": sum(not t["decision_correct"] for t in turns),
        "wrong_evidence": sum(not t["evidence_grounded"] for t in turns),
        "critical_turns": len(critical),
        "calls": data["calls"],
        "median_turn_ms": data["ms"],
        "list_usd": data["usd"],
        "archived_calls": len(archived),
        "archived_list_usd": runner.meter.totals(archived)["cost_usd"],
    }


def compare(root, model, stage):
    target = runner.stages(pilot_ids=PILOT_IDS)[STAGES.index(stage)]
    routes = provider().ROUTES
    keys = (model, model + "+dspy")
    return compare_pair(root, stage, target, routes, keys, "compiled")


def compare_pair(
    root, stage, target, routes, keys, candidate_label, *, diagnostics=None
):
    """Reconcile matched arms against their own route fingerprints and panel."""
    report = {"stage": stage}
    tables = runner.frozen("records.json")
    ids = {
        city: {
            r["id"]
            for tools in scopes.values()
            for rows in tools.values()
            for r in rows
        }
        for city, scopes in tables.items()
    }
    with TemporaryDirectory() as temp, runner.ledger_lock(root, exclusive=True) as path:
        snapshot = Path(temp) / "directory.sqlite"
        runner.database(snapshot, tables)
        with (
            closing(sqlite3.connect(snapshot)) as directory,
            closing(
                sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            ) as db,
        ):
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("BEGIN")
            for key in keys:
                row = db.execute(
                    "SELECT fingerprint FROM variants WHERE model=?", (key,)
                ).fetchone()
                if not row or row[0] != runner.fingerprint(routes[key]):
                    raise runner.StopRun("missing_or_changed_variant")
            for phase in ("city", "guided"):
                cases = [case for suite, case in target if suite == phase]
                left, old, baseline = arm(db, directory, ids, keys[0], phase, cases)
                right, new, candidate = arm(db, directory, ids, keys[1], phase, cases)
                changes = paired(left, right)
                if diagnostics:
                    baseline.update(diagnostics(cases, left))
                    candidate.update(diagnostics(cases, right))
                report[phase] = {
                    "tasks": len(cases),
                    "turns": sum(len(c["turns"]) for c in cases),
                    "baseline": baseline,
                    candidate_label: candidate,
                    "gained": len(changes["gained"]),
                    "lost": len(changes["lost"]),
                    "net": changes["net"],
                    "new_critical_turns": len(new - old),
                    "resolved_critical_turns": len(old - new),
                }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--model", choices=MODELS, required=True)
    parser.add_argument("--stage", choices=STAGES, required=True)
    try:
        print(json.dumps(compare(**vars(parser.parse_args())), indent=2))
    except runner.StopRun as exc:
        raise SystemExit(str(exc)) from None
    except Exception:  # noqa: BLE001 - never print private ledger or provider data
        raise SystemExit("Inconsistent ledger or frozen inputs") from None


if __name__ == "__main__":
    main()
