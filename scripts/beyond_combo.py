"""Exploratory MIPROv2 plus verifier, run after the five-arm study."""

import argparse
import json
import os
import random
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from scripts import beyond_search as search
from scripts import beyond_trial as trial
from scripts import beyond_verify_arm as verifier
from scripts import gepa_luna as g
from scripts.analyze_gepa import _compare, _summary

PHASE = "combo-test"
MODEL = "gepa-combo-test-V-C"


def compare(rows, extras):
    if trial.stats.analyze(rows)["pairs"] != 144:
        raise ValueError("Expected the complete main panel")
    index = lambda xs: {(r["case_id"], r["repeat"]): r for r in xs}
    arms = {a: index([r for r in rows if r["arm"] == a]) for a in trial.stats.ARMS}
    hybrid = index(extras)
    if len(extras) != 144 or hybrid.keys() != arms["M"].keys():
        raise ValueError("Missing or repeated cases")
    if any(
        r["arm"] != "H" or r["group"] != arms["M"][k]["group"]
        for k, r in hybrid.items()
    ):
        raise ValueError("Invalid hybrid identity")
    return {
        "arm": _summary(hybrid, trial.REPEATS),
        "comparisons": {
            f"H_vs_{a}": _compare(hybrid, base) for a, base in arms.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    root = args.root
    with g.meter.ledger_lock(root, exclusive=True) as path:
        if trial.protocol(root) != json.loads(
            (root / "beyond-trial.json").read_bytes()
        ):
            raise ValueError("Changed original study")
        original = json.loads((root / "beyond-runs.json").read_bytes())
        text = trial.policies(root)["M"]
        study = g.Study(path)
        study.cap_nusd = search.CAP
        items = [(c, r) for r in range(trial.REPEATS) for c in trial.panel()]
        random.Random(43).shuffle(items)
        if args.execute:
            if not os.getenv("OPENAI_API_KEY", "").strip():
                parser.error("Configure OPENAI_API_KEY")
            if not (root / "before-combo.sqlite").exists():
                with (
                    closing(study.connect()) as source,
                    closing(sqlite3.connect(root / "before-combo.sqlite")) as backup,
                ):
                    source.backup(backup)
            # Single-purpose process, changing only receipt identity. All
            # verification and actor logic is identical to the frozen V arm.
            with (
                patch.object(verifier, "PHASE", PHASE),
                patch.object(verifier, "MODEL", MODEL),
                ThreadPoolExecutor(max_workers=12) as pool,
            ):
                list(
                    pool.map(
                        lambda item: verifier.run_verifier(
                            study, item[0], text, item[1]
                        ),
                        items,
                    )
                )
        rows = []
        with closing(study.connect()) as db:
            verified, report = trial.verify(root, db)
            snapshot = json.loads((root / "beyond-results.json").read_bytes())
            # The previous ledger total predates the additional H arm.
            if verified != original or any(
                report[k] != snapshot[k] for k in ("report", "diagnostics", "cost")
            ):
                raise ValueError("Changed main trial results")
            for c, r in items:
                key = g.digest(json.dumps([c, text, None, r], sort_keys=True).encode())
                cid = f"{c['id']}-{r}-{key}-1"
                row = db.execute(
                    "SELECT trace FROM experiments WHERE model=? AND phase=? AND case_id=?",
                    (MODEL, PHASE, cid),
                ).fetchone()
                if not row or not row[0]:
                    raise ValueError("Missing hybrid run")
                data = json.loads(row[0])
                tr, result = data["trace"], data["result"]
                grade = g.grade(c, tr)
                if (
                    any(result[k] != v for k, v in grade.items())
                    or data["text"] != text
                    or (result["case_id"], result["repeat"]) != (c["id"], r)
                ):
                    raise ValueError("Regrade mismatch")
                receipts = g.measure_local.receipts(db, MODEL, cid)
                if (
                    len(receipts) != result["calls"]
                    or len(receipts)
                    != sum(len(t["events"]) + bool(t["reads"]) for t in tr["turns"])
                    or sum(x["cost_nusd"] for x in receipts) != result["cost_nano"]
                ):
                    raise ValueError("Receipt mismatch")
                for i, receipt in enumerate(receipts, 1):
                    if (
                        receipt["status"] != "settled"
                        or receipt["seq"] != i
                        or g.meter.prices(g.ROUTE, dict(receipt))[-2]
                        != receipt["cost_nusd"]
                    ):
                        raise ValueError("Unpriced request")
                rows.append(
                    {**{k: v for k, v in result.items() if k != "feedback"}, "arm": "H"}
                )
        result = compare(original, rows)
        if args.execute:
            g.write_once(root / "combo-runs.json", rows)
        elif rows != json.loads((root / "combo-runs.json").read_bytes()):
            raise ValueError("Changed hybrid export")
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    os.umask(0o077)
    main()
