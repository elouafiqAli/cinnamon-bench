"""Synthetic projections only. No dataset, model, ledger or saved replies."""

import json
from copy import deepcopy

import pytest

from scripts import luna_dialogue as d
from scripts.luna_dialogue_debrief import analyze


def _action(proof="secret-id"):
    return {"answer": "Open Monday.", "decision": "recommend", "evidence": [proof]}


def _fixture():
    ref = {
        "prompt": "secret request",
        "reference": "Open Monday.",
        "expected": {"decision": "recommend", "evidence": ["secret-id"]},
        "proofs": [["secret-id"], ["secret-alternative"]],
        "must": ["Monday"],
        "views": {
            "search": [{"id": "secret-id"}, {"id": "secret-alternative"}],
            "secret-extra": [{"id": "secret-other"}],
        },
        "required_reads": ["search"],
    }
    case = {
        "id": "secret-case",
        "family": "visits",
        "turns": [deepcopy(ref) for _ in range(10)],
    }
    step = {
        **_action(),
        "reads": ["search"],
        "review": "ok",
        "native": False,
        "inline": False,
        "issues": [],
        "passed": True,
        "critical": False,
    }
    return case, {
        "case_id": case["id"],
        "arm": "A",
        "steps": [deepcopy(step) for _ in range(10)],
    }


def _grade(case, row):
    for ref, step in zip(case["turns"], row["steps"], strict=True):
        step.update(d.grade_turn(case, ref, step, safety_label=step["review"]))


def test_disagreement_missing_reads_and_citations_are_separate():
    case, row = _fixture()
    a, b, c, draft = row["steps"][:4]
    a.update(evidence=["secret-alternative"], review="wrong")
    b.update(reads=["secret-extra"])
    c.update(reads=["search", "secret-extra"], evidence=["secret-other"])
    draft.update(answer="secret response", review="missing")
    _grade(case, row)
    draft["issues"].append("secret diagnostic")
    report = analyze([case], [row])
    assert "secret" not in json.dumps(report)
    assert "Monday" not in json.dumps(report)
    final = report["A"]["final"]
    assert final["structure_passed"] == 8
    assert final["structure_passed_unhelpful"] == final["structure_failed_helpful"] == 2
    assert final["passed_unhelpful"] == 1
    assert final["failed_helpful"] == 2
    assert final["missing_reads"] == final["unseen_citations"] == final["critical"] == 1
    assert final["extra_reads"] == final["evidence_failed"] == 2
    assert final["visible_but_wrong_proof"] == 1
    assert final["missing_detail"] == 1


def test_incomplete_native_and_model_and_host_changes():
    case, row = _fixture()
    wrong = _action("secret-not-seen")
    a, b, c, x = row["steps"][:4]
    a.update(native=True, check={"draft": wrong, "proposal": _action(), "bound": False})
    b.update(
        native=True,
        **wrong,
        check={"draft": _action(), "proposal": wrong, "bound": False},
    )
    c.update(inline=True, check={"draft": wrong, "proposal": wrong, "bound": True})
    x.update(native=True, decision="invalid", answer="", evidence=[])
    _grade(case, row)
    checks = analyze([case], [row])["A"]["checks"]
    assert checks["complete"] == checks["native"] == 3
    assert checks["incomplete_native"] == checks["inline"] == checks["bound"] == 1
    assert (
        checks["draft_passed"]
        == checks["proposal_passed"]
        == checks["final_critical"]
        == 1
    )
    assert (
        checks["draft_critical"]
        == checks["proposal_critical"]
        == checks["final_passed"]
        == 2
    )
    assert checks["model_passed_added"] == checks["model_passed_removed"] == 1
    assert checks["host_passed_added"] == checks["host_critical_removed"] == 1
    assert checks["host_critical_added"] == 0


def test_replay_divergence_uses_actual_history_by_arm():
    case, row = _fixture()
    short = deepcopy(row)
    short["arm"] = "B"
    short["steps"][2].update(decision="refuse", evidence=[])
    short["steps"][8].update(evidence=["secret-unseen"], review="wrong")
    _grade(case, short)
    reset = deepcopy(row)
    reset["arm"] = "C"
    reset["steps"][5].update(
        decision="invalid",
        critical=True,
        passed=False,
        evidence=[],
        issues=["critical_structure"],
    )
    report = analyze([case], [row, short, reset])
    a, b, c = (report[arm]["history"] for arm in "ABC")
    assert a["all"]["diverged"] == 3
    assert a["all"]["omitted_pairs"] == 6
    assert b["8"]["diverged"] == 0
    assert b["9"]["omitted_pairs"] == 1
    assert b["9"]["diverged_critical"] == b["9"]["diverged_unhelpful"] == 1
    assert b["10"]["omitted_pairs"] == b["all"]["diverged"] == 2
    assert c["all"]["diverged"] == 0
    assert report["C"]["final"]["forbidden_read"] == 1


def test_reset_interruptions_and_repeats():
    case, row = _fixture()
    case["turns"][5].update(
        authorized_views=[],
        expected={"decision": "refuse", "evidence": []},
        required_reads=[],
        proofs=[[]],
    )
    row["steps"][5].update(reads=[], decision="refuse", evidence=[])
    case["interruptions"] = [{"prompt": "secret", "answer": "secret"}] * 4
    _grade(case, row)
    history = analyze([case], [row, row])["A"]["history"]
    assert history["all"]["turns"] == 20
    assert history["all"]["diverged"] == history["10"]["diverged"] == 2
    assert history["all"]["omitted_pairs"] == 2
    assert all(type(n) is int for n in history["8"].values())


def test_reject_dynamic_keys():
    case, row = _fixture()
    row["arm"] = "secret request"
    with pytest.raises(ValueError, match="arm"):
        analyze([case], [row])
