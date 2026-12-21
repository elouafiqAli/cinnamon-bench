"""Evaluate a locked supplement only at a numeric review step on new situations."""

import argparse
import json
import os
from pathlib import Path

from cinnamon_bench.cases import unique_fields
from scripts import four_score, ink_boundary, ink_eval, ink_native, ink_study
from scripts.four_routes import digest, private
from scripts.four_run import put, read

DATA = Path(__file__).resolve().parents[1] / "research/inkling/transfer.jsonl"


def load():
    rows = [
        json.loads(line, object_pairs_hook=unique_fields)
        for line in DATA.read_text().splitlines()
    ]
    if [r["id"] for r in rows] != [f"J{n:02}" for n in range(1, 7)] or any(
        r["split"] != "fresh" or len(r["turns"]) != 5 for r in rows
    ):
        raise ValueError("Expected six complete transfer situations")
    return rows


def lock(source, root):
    manifest, arms = ink_eval.panel(source)
    screen = read(source / "select.json")
    selection = ink_eval.decision(arms, screen, manifest)
    if (
        manifest != read(source / "approved.json")
        or selection != read(source / "selection.json")
        or selection != read(source / "report.json")["selection"]
    ):
        raise ValueError("Prior selection changed")
    guide = arms[selection["primary"]][1]
    state = {
        "selection": selection,
        "guide": digest(guide),
        "sampler": read(source / "identity.json")["digest"],
        "cases": digest(load()),
        "review": digest(Path(ink_boundary.__file__).read_text()),
        "transfer": digest(Path(__file__).read_text()),
    }
    put(root / "design.json", state)
    return state, guide


class Transfer(ink_study.Study):
    def episode(self, arm, spec, case, verify=False):
        mode, guide = spec
        sig = digest([self.model, arm, mode, guide, case])
        label = case["id"] + "-" + arm + "-" + sig[:16]
        path = self.root / "episodes" / (label + ".json")
        if verify and not path.exists():
            raise ValueError("Missing transfer episode")
        invoke = ink_native.checkpoint(
            self.root, label, self.model, None if verify else self.generate
        )
        log = []

        def dispatch(inputs, menu):
            raw = invoke(inputs, menu)
            if mode == "H":
                return raw
            return ink_boundary.review(inputs, menu, raw, invoke, guide, log)

        trace = ink_study.agent.play(case, "H", "", dispatch)
        if verify:
            before = read(path)
            for t, b in zip(trace["turns"], before["trace"]["turns"], strict=True):
                t["latency_ms"] = b["latency_ms"]
        grade = four_score.grade(case, trace)
        for t in trace["turns"]:
            entries = [entry for entry in log if entry["request"] == t["prompt"]]
            if entries and sum(x["prompt"] == t["prompt"] for x in trace["turns"]) == 1:
                t["comparisons"] = entries
        calls = [read(p) for p in sorted((self.root / "calls" / label).glob("*.json"))]
        record = {
            "spec": sig,
            "label": label,
            "case": case["id"],
            "trace": trace,
            "grade": grade,
            "inspections": log,
            "usd": sum(c["usd"] for c in calls),
            "ms": sum(c["ms"] for c in calls),
            "calls": len(calls),
        }
        put(path, record)
        return {**record, "arm": arm}

    def evaluate(self, guide, verify):
        report = self.grid(
            {"H": ("H", ""), "CG": ("check", guide), "C": ("check", "")}, load(), verify
        )
        report["decision"] = ink_eval.compare(report, "CG")
        for arm, row in report["arms"].items():
            row["label"] = {
                "H": "Trained Mini · checked",
                "CG": "Limit check with locked guide",
                "C": "Limit check only",
            }[arm]
            review = row["guide"]
            row["guide"] = ink_study.agent.old.BASE["H"].system()
            if arm != "H":
                row["guide"] += (
                    "\n\nSeparate comparison\n"
                    + ink_boundary.INSPECT
                    + "\n\nRevision constraints\n"
                    + ink_boundary.CORRECT
                )
                if review:
                    row["guide"] += (
                        "\n\nSupplement for comparison and revision only\n" + review
                    )
            logs = [
                e
                for r in report["episodes"]
                if r["arm"] == arm
                for e in r["inspections"]
            ]
            row.update(
                inspections=len(logs),
                computed=sum("fits" in l for l in logs),
                corrections=sum(l["corrected"] for l in logs),
            )
        put(self.root / "report.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Completed prior study directory")
    parser.add_argument("root", type=Path, help="Separate private directory")
    parser.add_argument("stage", choices=("lock", "run", "replay"))
    parser.add_argument("--jobs", type=int, choices=range(1, 13), default=6)
    args = parser.parse_args()
    source = private(args.source)
    root = private(args.root)
    if root == source or (args.stage != "lock" and not (root / "design.json").exists()):
        raise ValueError("Lock a separate study first")
    state, guide = lock(source, root)
    model = state["sampler"]
    if args.stage == "run":
        path = os.environ["INKLING_SAMPLER_PATH"]
        if model != ink_study.identity(path):
            raise ValueError("Use the same checkpoint")
        with ink_native.session(path) as generate:
            Transfer(root, generate, model, args.jobs).evaluate(guide, False)
    elif args.stage == "replay":
        if not (root / "report.json").is_file():
            raise ValueError("No complete transfer")
        Transfer(root, None, model, args.jobs).evaluate(guide, True)


if __name__ == "__main__":
    os.umask(0o077)
    main()
