"""Evaluate five Luna policies on two fresh panels, without DSPy in production."""

import argparse
import json
import os
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from scripts import beyond_search as search
from scripts import beyond_stats as stats
from scripts import beyond_verify_arm as verifier
from scripts import gepa_luna as g

REPEATS = 3
NAMES = ("north", "south")


def panel():
    return [
        json.loads(line, object_pairs_hook=g.cases.unique_fields)
        for name in NAMES
        for line in (search.DATA / f"{name}.jsonl").read_bytes().splitlines()
    ]


def check():
    test = panel()
    if len(test) != 48 or sum(len(c["turns"]) for c in test) != 60:
        raise ValueError("Expected 48 tasks and 60 turns")
    all_cases = test + [c for split in search.panels() for c in split]
    for key in ("group", "id"):
        if len({c[key] for c in all_cases}) != len(all_cases):
            raise ValueError("Duplicate " + key)

    def prompts(cs):
        return {t["prompt"] for c in cs for t in c["turns"]}

    if prompts(test) & prompts(all_cases[len(test) :]):
        raise ValueError("Development overlap")
    for case in test:
        if not g.grade(case, g.agent.replay(case))["passed"]:
            raise ValueError("Invalid reference " + case["id"])
    if {t["expected"]["decision"] for c in test for t in c["turns"]} != set(
        g.cases.DECISIONS
    ):
        raise ValueError("Missing actions")


def protocol(root):
    manifest = json.loads((root / "beyond-frozen.json").read_bytes())
    if manifest["search"] != search.protocol() or manifest["policies"]["G"][
        "text"
    ] != search.instruction("C"):
        raise ValueError("Training protocol mismatch")
    return {
        "search": manifest["search"],
        "repeats": REPEATS,
        "policies": g.digest((root / "beyond-frozen.json").read_bytes()),
        "data": {n: g.digest((search.DATA / f"{n}.jsonl").read_bytes()) for n in NAMES},
        "host": {
            Path(p).name: g.digest(Path(p).read_bytes())
            for p in [__file__, verifier.__file__]
        },
    }


def policies(root):
    data = json.loads((root / "beyond-frozen.json").read_bytes())["policies"]
    return {"B": "", "V": data["G"]["text"], **{a: data[a]["text"] for a in "GSM"}}


def schedule():
    items = []
    for r in range(REPEATS):
        rng = random.Random(search.SEED + r)
        cases = panel()
        rng.shuffle(cases)
        for case in cases:
            for arm in rng.sample(stats.ARMS, len(stats.ARMS)):
                items.append((r, case, arm))
    return items


def evaluate(study, texts, jobs):
    def run(item):
        r, c, a = item
        if a == "V":
            return verifier.run_verifier(study, c, texts[a], r)
        out = study.run("beyond-test-" + a, "B" if a == "B" else "C", c, texts[a], r)
        return {**out, "arm": a}

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for i, _ in enumerate(pool.map(run, schedule()), 1):
            if i % 120 == 0:
                print("Finished", i, "of 720", flush=True)


def verify(root, db):
    """Regrade every test conversation, including verifier calls and costs."""
    contract = json.loads((root / "beyond-trial.json").read_bytes())
    if contract != protocol(root):
        raise ValueError("Changed study")
    totals = {}
    for model, status, n, cost in db.execute(
        "SELECT model,status,count(*),sum(cost_nusd) FROM receipts WHERE model LIKE 'gepa-beyond-%' GROUP BY model,status"
    ):
        if status != "settled":
            raise ValueError("Unresolved calls")
        totals[model] = {"calls": n, "cost_nano": cost}
    texts = policies(root)
    rows = []
    errors = {a: Counter() for a in stats.ARMS}
    for r, case, arm in schedule():
        phase = "beyond-test-" + arm
        route = "B" if arm == "B" else "C"
        model = f"gepa-{phase}-{route}"
        text = texts[arm]
        key = g.digest(json.dumps([case, text, None, r], sort_keys=True).encode())
        cid = f"{case['id']}-{r}-{key}-1"
        record = db.execute(
            "SELECT trace from experiments where model=? and case_id=? and phase=?",
            (model, cid, phase),
        ).fetchone()
        if not record or not record[0]:
            raise ValueError("Incomplete test")
        saved = json.loads(record[0])
        trace = saved["trace"]
        result = saved["result"]
        grade = g.grade(case, trace)
        if any(grade[k] != result[k] for k in grade) or saved["text"] != text:
            raise ValueError("Regrade mismatch")
        if (result["case_id"], result["group"], result["repeat"], result["arm"]) != (
            case["id"],
            case["group"],
            r,
            "V" if arm == "V" else route,
        ):
            raise ValueError("Trial mismatch")
        receipts = g.measure_local.receipts(db, model, cid)
        audits = sum(bool(t["reads"]) for t in trace["turns"]) if arm == "V" else 0
        calls = sum(len(t["events"]) for t in trace["turns"]) + audits
        if (
            trace.get("audit_count", 0) != audits
            or len(receipts) != calls
            or result["calls"] != calls
        ):
            raise ValueError("Call mismatch")
        if sum(row["cost_nusd"] for row in receipts) != result["cost_nano"]:
            raise ValueError("Fee mismatch")
        for i, row in enumerate(receipts, 1):
            *_, full, adjusted = g.meter.prices(g.ROUTE, dict(row))
            if (
                row["seq"],
                row["http_status"],
                row["cost_nusd"],
                row["cache_adjusted_nusd"],
            ) != (i, 200, full, adjusted):
                raise ValueError("Invalid receipt")
        counts = errors[arm]
        counts["audits"] += audits
        for turn in grade["feedback"]:
            counts["wrong_action"] += not turn["decision_correct"]
            counts["wrong_evidence"] += not turn["evidence_grounded"]
            counts["missed_read"] += not turn["required_reads"]
            counts["invalid"] += turn["action"] == "invalid"
        rows.append(
            {**{k: v for k, v in result.items() if k != "feedback"}, "arm": arm}
        )
    report = stats.analyze(rows)
    if (report["cases"], report["repeats"]) != (48, REPEATS):
        raise ValueError("Incomplete panel")
    for a, res in report["arms"].items():
        route = "B" if a == "B" else "C"
        if totals[f"gepa-beyond-test-{a}-{route}"] != {
            k: res[k] for k in ("calls", "cost_nano")
        }:
            raise ValueError("Unmatched test receipts")
    return rows, {
        "report": report,
        "cost": totals,
        "diagnostics": errors,
        "ledger_nano": g.meter.spent(db),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 25), default=16)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--execute", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    check()
    if not args.execute and not args.verify:
        print("48 cases, 5 policies, 3 repeats. Offline reference checks passed.")
        return
    root = args.root
    if not root:
        parser.error("Private --root required")
    with g.meter.ledger_lock(root, exclusive=True) as path:
        if args.execute:
            if not os.getenv("OPENAI_API_KEY", "").strip():
                parser.error("Configure OPENAI_API_KEY")
            study = g.Study(path)
            study.cap_nusd = search.CAP
            frozen = protocol(root)
            lock = root / "beyond-trial.json"
            if not lock.exists():
                g.write_once(lock, frozen)
            if json.loads(lock.read_bytes()) != frozen:
                raise ValueError("Panel changed")
            evaluate(study, policies(root), args.jobs)
        import sqlite3

        with closing(
            sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as db:
            db.row_factory = sqlite3.Row
            rows, result = verify(root, db)
        if args.execute:
            g.write_once(root / "beyond-runs.json", rows)
            g.write_once(root / "beyond-results.json", result)
        elif rows != json.loads(
            (root / "beyond-runs.json").read_bytes()
        ) or result != json.loads((root / "beyond-results.json").read_bytes()):
            raise ValueError("Export changed")
        print("Verified", len(rows), "runs", result["ledger_nano"], flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    main()
