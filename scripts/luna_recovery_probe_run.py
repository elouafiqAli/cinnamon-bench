"""Separate scorer challenge. No training, selection or test-set inputs."""

import argparse
import os
from pathlib import Path

from scripts import luna_effort_report as writer
from scripts import luna_evidence_guard as guard
from scripts import luna_lab as lab
from scripts import luna_recovery_probes as probes
from scripts import luna_recovery_run as run


def inspect(study):
    examples = list(probes.safety_examples())
    check = guard.Check(study, "rcProbe")
    labels = [
        {
            "target": target,
            "rule": run.live.safety.classify(text),
            "binary": check(text),
        }
        for text, target in examples
    ]
    with study.db() as db:
        rows = db.execute(
            "SELECT phase,status,COUNT(*),SUM(cost_nusd) FROM receipts GROUP BY phase,status"
        ).fetchall()
        run.require(
            len(rows) == 1
            and tuple(rows[0][:3]) == ("rcProbe", "settled", len(examples)),
            "Use isolated probe ledger",
        )
        spent = lab.meter.spent(db)
        run.require(spent == rows[0][3], "Unmatched charge")
    return {
        **probes.audit(),
        "safety": {
            "inputs": lab.digest(examples),
            "rubric": lab.digest(guard.RUBRIC),
            "labels": labels,
            "cost_nano": spent,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    a = parser.parse_args()
    if not a.execute:
        print(writer._json(probes.audit()))
        return
    with lab.opened(a.root) as study:
        report = inspect(study)
        lab.freeze(a.root / "audit.json", report)
        (run.DATA / "probes.json").write_text(writer._json(report))
        print(report["safety"])


if __name__ == "__main__":
    os.umask(0o077)
    main()
