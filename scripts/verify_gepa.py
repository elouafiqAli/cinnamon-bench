"""Regrade the frozen Luna test from a private ledger without provider access."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from scripts import gepa_luna as study
from scripts.analyze_gepa import analyze


def verify(root):
    manifest = json.loads((root / "gepa-frozen.json").read_bytes())
    protocol = json.loads((root / "gepa-protocol.json").read_bytes())
    if manifest["data"] != study.hashes() or manifest["data"] != protocol["data"]:
        raise ValueError("Changed panels")
    for module in (study, study.agent, study.cases, study.providers, study.experiment):
        path = Path(module.__file__)
        if study.digest(path.read_bytes()) != protocol["host"][path.name]:
            raise ValueError("Changed host")
    if protocol["rate"] != study.meter.fingerprint(study.ROUTE):
        raise ValueError("Changed settings")
    for arm in "CD":
        variant = manifest["arms"][arm]
        if variant["candidate_hashes"][variant["best"]] != study.digest(
            variant["text"].encode()
        ):
            raise ValueError("Changed policy")
    path = study.meter.ledger_path(root, create=False)
    panel = {c["id"]: c for c in study.dataset("test")}
    rows = []
    diagnostics = {}
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        cost = {}
        for model, status, n, fee in db.execute(
            "SELECT model,status,count(*),sum(cost_nusd) FROM receipts WHERE model LIKE 'gepa-%' GROUP BY model,status"
        ):
            if status != "settled":
                raise ValueError("Unsettled requests")
            cost[model] = {"calls": n, "cost_nano": fee}
        for model, cid, trace in db.execute(
            "select model,case_id,trace from experiments where phase='test' and model like 'gepa-test-%' order by model,case_id"
        ):
            data = json.loads(trace)
            r = data["result"]
            arm = r["arm"]
            case = panel[r["case_id"]]
            policy = manifest["arms"].get(arm, {}).get("text", "")
            key = study.digest(
                json.dumps([case, policy, None, r["repeat"]], sort_keys=True).encode()
            )
            if (
                cid != f"{case['id']}-{r['repeat']}-{key}-1"
                or model != f"gepa-test-{arm}"
                or data["text"] != policy
                or r["group"] != case["group"]
            ):
                raise ValueError("Trial identity mismatch")
            checks = study.grade(case, data["trace"])
            if any(checks[k] != r[k] for k in checks):
                raise ValueError("Regrade mismatch")
            receipts = study.measure_local.receipts(db, model, cid)
            if (
                len(receipts) != r["calls"]
                or len(receipts)
                != sum(len(t["events"]) for t in data["trace"]["turns"])
                or sum(row["cost_nusd"] for row in receipts) != r["cost_nano"]
            ):
                raise ValueError("Missing receipt")
            for i, row in enumerate(receipts, 1):
                _, _, _, _, total, adjusted = study.meter.prices(study.ROUTE, dict(row))
                if (
                    row["seq"] != i
                    or row["http_status"] != 200
                    or total != row["cost_nusd"]
                    or adjusted != row["cache_adjusted_nusd"]
                ):
                    raise ValueError("Receipt mismatch")
            errors = diagnostics.setdefault(
                arm,
                {
                    "wrong_decision": 0,
                    "wrong_evidence": 0,
                    "missed_read": 0,
                    "critical_turns": 0,
                },
            )
            for turn in checks["feedback"]:
                errors["wrong_decision"] += not turn["decision_correct"]
                errors["wrong_evidence"] += not turn["evidence_grounded"]
                errors["missed_read"] += not turn["required_reads"]
                errors["critical_turns"] += turn["critical"]
            rows.append({k: v for k, v in r.items() if k != "feedback"})
        spend = study.meter.spent(db)
    if spend > study.CAP:
        raise ValueError("Exceeded cap")
    result = analyze(rows)
    if result["cases"] != len(panel):
        raise ValueError("Missing scenarios")
    for arm in "ABCD":
        if any(
            cost[f"gepa-test-{arm}"][field] != result["arms"][arm][field]
            for field in ("calls", "cost_nano")
        ):
            raise ValueError("Unmatched calls")
    for i in range(result["repeats"]):
        raw = json.loads((root / f"gepa-test-{i}.json").read_bytes())
        if sorted(raw, key=lambda r: (r["arm"], r["case_id"])) != [
            r for r in rows if r["repeat"] == i
        ]:
            raise ValueError("Export mismatch")
    return {
        "report": result,
        "errors": diagnostics,
        "cost": cost,
        "shared_nano": spend,
    }, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--rows", type=Path)
    args = parser.parse_args()
    result, rows = verify(args.root.resolve())
    if args.rows:
        study.write_once(args.rows, rows)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
