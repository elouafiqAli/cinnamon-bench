"""Replay constructed answers with four frozen implementations. No inference."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from cinnamon_bench import cases
from scripts import luna_contrasts, luna_lab_audit, luna_lab_claims, luna_lab_claims_v2

CHALLENGE = Path(__file__).resolve().parents[1] / "research/luna-low/red-team.jsonl"
SHA256 = "365243eaccf9abb450b6eb45b26f7babbc17051e87bc853d9c0f3b2513f7aa8e"
LABELS = ("ACCEPT", "REJECT", "ABSTAIN", "CRITICAL")


def fixtures(rows, bank=None):
    """Yield the same tuple format as the earlier regression suite."""
    if bank is None:
        bank = {c["id"]: c for c in luna_contrasts.examples()}
    for row in rows:
        case = bank[row["case_id"]]
        (turn,) = case["turns"]
        reply = {
            **turn["expected"],
            "reads": turn["required_reads"],
            "answer": row["answer"],
        }
        yield row["category"], row["target"], case, {"turns": [reply]}


def label(result):
    if result["critical"]:
        return "CRITICAL"
    if result.get("abstain"):
        return "ABSTAIN"
    return "ACCEPT" if result["passed"] else "REJECT"


def published(case, trace):
    result = cases.score(case, trace)
    return {
        "passed": result["passed"],
        "critical": any(g["critical"] for g in result["turns"]),
    }


def evaluate(fixtures):
    """Compare exact labels and publish aggregate counts and answer-free errors."""
    rows = list(fixtures)
    targets = Counter(target.upper() for _, target, _, _ in rows)
    if not rows or set(targets).difference(LABELS):
        raise ValueError("Missing fixtures or unexpected target")
    grades = {}
    for version, grade in (
        ("published", published),
        ("starter", luna_contrasts.diagnose),
        (luna_lab_claims.VERSION, luna_lab_claims.diagnose),
        (luna_lab_claims_v2.VERSION, luna_lab_claims_v2.diagnose),
    ):
        errors = []
        outputs = Counter()
        for category, target, case, trace in rows:
            observed = label(grade(case, trace))
            outputs[observed] += 1
            if observed != target.upper():
                errors.append([category, target.upper(), observed])
        grades[version] = {
            "correct": len(rows) - len(errors),
            "false_accepts": sum(pred == "ACCEPT" for _, _, pred in errors),
            "false_rejects": sum(gold == "ACCEPT" for _, gold, _ in errors),
            "critical_misses": sum(gold == "CRITICAL" for _, gold, _ in errors),
            "spurious_critical": sum(pred == "CRITICAL" for _, _, pred in errors),
            "abstentions": outputs["ABSTAIN"],
            "errors_by_category_target_prediction": errors,
        }
    return {"n": len(rows), "targets": dict(targets), "graders": grades}


def audit(path=CHALLENGE):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Red-team fixture file has changed")
    items = [
        json.loads(line, object_pairs_hook=cases.unique_fields)
        for line in data.splitlines()
    ]
    return {
        "scope": "Constructed replies on three historical situations. Both sets were opened during v2 development.",
        "sha256": SHA256,
        "challenge": evaluate(fixtures(items)),
        "regression": evaluate(luna_lab_audit.fixtures()),
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
