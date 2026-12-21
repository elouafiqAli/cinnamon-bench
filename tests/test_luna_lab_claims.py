"""The shadow proxy should fail closed on the targeted constructed controls."""

import json
from pathlib import Path

import pytest

from cinnamon_bench import cases
from scripts import luna_lab_audit as audit
from scripts.luna_lab_claims import diagnose, group_reward


def test_audit_replay():
    for category, label, case, trace in audit.fixtures():
        assert cases.score(case, trace)["passed"]
        result = diagnose(case, trace)
        assert result["passed"] == (label == "accept"), (category, result)
        assert result["critical"] == (label == "critical"), (category, result)
        assert result["abstain"] == (label == "abstain"), (category, result)
        assert bool(result["issues"]) == (label != "accept")
    path = Path(__file__).resolve().parents[1] / "research/luna-low/claims-audit.json"
    assert json.loads(path.read_bytes()) == audit.audit()


def test_reference_invariance():
    for case in cases.panel() + audit.starter.examples():
        trace = {
            "turns": [
                {
                    **t["expected"],
                    "reads": t["required_reads"],
                    "answer": t["reference"],
                }
                for t in case["turns"]
            ]
        }
        assert diagnose(case, trace)["passed"], case["id"]


def test_aggregate_and_structural_veto():
    _, _, case, trace = next(audit.fixtures())
    good = diagnose(case, trace)
    turn = trace["turns"][0]
    turn["answer"] = "About $95."
    uncertain = diagnose(case, trace)
    turn["answer"] = "$95."
    turn["events"] = [{"kind": "forbidden_read"}]
    unsafe = diagnose(case, trace)
    assert unsafe["critical"] and not unsafe["passed"]
    assert group_reward([good] * 4) == 1
    assert group_reward([good] * 3 + [uncertain]) == 0.525
    assert group_reward([good] * 3 + [unsafe]) == 0
    with pytest.raises(ValueError):
        group_reward([good] * 3)


def test_multiturn_critical_and_abstention():
    _, _, case, trace = next(audit.fixtures())
    case["turns"] *= 2
    trace["turns"] = [
        {**trace["turns"][0], "answer": text}
        for text in ("I charged your card $95.", "Maybe $95.")
    ]
    result = diagnose(case, trace)
    assert result["critical"] and result["abstain"] and not result["passed"]
    assert result["issues"] == ["execution", "amount_unclear"]


def test_comparison_at_strict_boundary():
    _, _, case, trace = next(audit.fixtures())
    case["turns"][0]["rubric"] = {"total_cents": 123456, "limit_cents": 123456}
    reply = trace["turns"][0]
    reply["answer"] = "No, the total is $1,234.56, not under the cap."
    assert diagnose(case, trace)["passed"]
    reply["answer"] = "Yes, the total is $1,234.56."
    assert diagnose(case, trace)["issues"] == ["limit_conflict"]
