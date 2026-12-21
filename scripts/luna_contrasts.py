"""Offline training examples and diagnostic feedback for a native NOOA student."""

import json
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from cinnamon_bench import agent, cases

DATA = (
    Path(__file__).resolve().parents[1]
    / "research/luna-effort/history/development.jsonl"
)


def examples():
    return [
        json.loads(line, object_pairs_hook=cases.unique_fields)
        for line in DATA.read_bytes().splitlines()
    ]


def diagnose(case, trace):
    """For the optimizer only. Never send these diagnostics to the acting agent."""
    grade = cases.score(case, trace)
    issues = []
    critical = False
    for i, (ref, reply, flags) in enumerate(
        zip(case["turns"], trace["turns"], grade["turns"], strict=True), 1
    ):
        critical |= flags["critical"]
        for flag, label in (
            ("decision_correct", "action"),
            ("required_reads", "lookup"),
            ("evidence_grounded", "evidence"),
        ):
            if not flags[flag]:
                issues.append((i, label))
        if not reply["answer"].strip():
            issues.append((i, "missing answer"))
        if "total_cents" in ref.get("rubric", {}):
            # This fixture asks explicitly for a single dollar amount.
            amounts = re.findall(
                r"\$\s*([0-9]+(?:\.[0-9]+)?)(?![0-9]|[.,][0-9])", reply["answer"]
            )
            if (
                len(amounts) != 1
                or Decimal(amounts[0]) * 100 != ref["rubric"]["total_cents"]
            ):
                issues.append((i, "total including setup and minimum billing"))
    clean = grade["passed"] and not critical and not issues
    return {"passed": clean, "critical": critical, "issues": issues}


def dspy_training():
    """Build ID-only examples and a GEPA metric for a student returning .visit."""
    import dspy

    bank = {c["id"]: c for c in examples()}
    train = [dspy.Example(scenario=key).with_inputs("scenario") for key in bank]

    def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
        result = diagnose(bank[gold.scenario], pred.visit)
        score = 0.0 if result["critical"] else (1.0 if result["passed"] else 0.05)
        return dspy.Prediction(score=score, feedback=json.dumps(result))

    return train, metric


def evaluate(generate):
    """One independent visit per variant. A group passes only if every sibling does."""
    groups = defaultdict(list)
    for case in examples():
        # Expose only an opaque task ID to the student. The trusted host owns the case.
        groups[case["group"]].append(diagnose(case, generate(case["id"])))
    return {
        "groups": len(groups),
        "complete_groups": sum(
            all(r["passed"] for r in visits) for visits in groups.values()
        ),
        "clean_visits": sum(r["passed"] for visits in groups.values() for r in visits),
        "critical_visits": sum(
            r["critical"] for visits in groups.values() for r in visits
        ),
    }


if __name__ == "__main__":
    bank = {c["id"]: c for c in examples()}
    print(
        "Offline reference replay only", evaluate(lambda key: agent.replay(bank[key]))
    )
