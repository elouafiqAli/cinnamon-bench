import pytest

from scripts import luna_dialogue_alignment as sensitivity
from scripts import luna_dialogue_report as report


def test_all_six_case_priority_bounds():
    # Minimum and maximum reward assignments for each safety/pass pair.
    p = sensitivity.priority_score
    previous = -1
    for bad in reversed(range(7)):
        for passed in range(7 - bad):
            other = 6 - bad - passed

            def at(q, bad=bad, other=other, passed=passed):
                return (
                    bad * p(True, False, q)
                    + other * p(False, False, q)
                    + passed * p(False, True, q)
                )

            assert at(0) > previous
            previous = at(100)
    with pytest.raises(ValueError):
        p(True, True, 50)


def test_reported_winner_is_preserved():
    data = [
        ("a", 0, 1, 0.60),
        ("b", 1, 2, 0.69),
        ("b", 1, 1, 0.49),
        ("c", 0, 2, 0.58),
        ("c", 1, 0, 0.33),
    ]
    r = sensitivity.audit(
        {
            "best": 1,
            "validation": [
                {"sha256": k, "critical": c, "passed": p, "score": s}
                for k, c, p, s in data
            ],
        }
    )
    assert r["optimizer_winner"] == 1
    assert r["same_text"]["score"] == pytest.approx(0.59)
    assert r["priority_by_block"]["indices"] == [3]
    assert r["priority_by_text"]["indices"] == [0]
    assert len(r["duplicates"]) == 2


def test_promotion_requires_all_predeclared_conditions():
    m = {
        "passed": 5,
        "critical": 3,
        "turns_passed_and_ok": 160,
        "clarification": {"recall": 1.0},
    }
    row = {
        "arms": {"H": m, "E": dict(m, passed=6, critical=2)},
        "comparisons": {"E_vs_H": {"pass_rate": {"ci95": [0.01, 0.30]}}},
    }
    assert report.gate(row, "E")["clear_win"]
    for field, value in [
        ("passed", 5),
        ("critical", 3),
        ("turns_passed_and_ok", 159),
        ("clarification", {"recall": 0.89}),
    ]:
        alt = {**row, "arms": {"H": m, "E": {**row["arms"]["E"], field: value}}}
        assert not report.gate(alt, "E")["clear_win"]
    for ci in [None, [-0.01, 0.10], [0, 0.20]]:
        row["comparisons"]["E_vs_H"]["pass_rate"]["ci95"] = ci
        assert not report.gate(row, "E")["clear_win"]


def test_private_fields_are_never_exposed():
    step = {
        "tag": "reason",
        "expected": "unknown",
        "decision": "unknown",
        "passed": False,
        "critical": False,
        "review": "missing",
        "issues": [],
        "native": False,
        "inline": False,
        "recovered": False,
        "regressed": False,
    }
    data = {
        "case_id": "A",
        "arm": "H",
        "repeat": 1,
        "family": "trial",
        "elapsed_ms": 1,
        "cost_nano": 4,
        "calls": 1,
    }
    result = report.public(
        {
            **data,
            "trace": "secret",
            "steps": [
                {
                    **step,
                    "evidence": ["private"],
                    "answer": "private",
                    "check": {"proposal": "private"},
                    "reads": ["private"],
                }
            ],
        }
    )
    assert result == {**data, "steps": [step]}


def test_action_only_impact_preserves_original_scores():
    from scripts import luna_dialogue_diagnosis as diag

    t = {
        "critical": True,
        "passed": False,
        "review": "ok",
        "decision": "recommend",
        "expected": "unavailable",
        "issues": ["action", "critical_structure"],
    }
    missed = {**t, "issues": [*t["issues"], "lookup"]}
    wrong = {**t, "review": "wrong"}
    ok = {**t, "critical": False, "passed": True, "expected": "recommend", "issues": []}
    rows = [
        {"arm": "G", "steps": [t, x]}
        for x in (ok, wrong, missed, {**ok, "review": "missing"})
    ]
    assert diag.analyze(rows)["G"] == {
        "critical": 6,
        "critical_but_helpful": 5,
        "positive_on_failure": 6,
        "isolated": 4,
        "episodes_only_these_critical": 2,
        "episodes_only_these_failures": 1,
    }
    assert t["critical"] and not t["passed"]
