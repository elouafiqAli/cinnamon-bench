"""No model or private records are required for this 12-situation fixture."""

import json
from copy import deepcopy
from random import Random

import pytest

from scripts import luna_dialogue_stats as stats


@pytest.fixture
def rows(monkeypatch):
    monkeypatch.setattr(stats.paired, "DRAWS", 200)
    runs = []
    for case in range(12):
        for repeat in range(2):
            for arm in ("H", "M", "G"):
                steps = []
                for i in range(10):
                    tag = {
                        1: "clarify",
                        2: "resolve",
                        4: "revise",
                        7: "return",
                        8: "reason",
                    }.get(i, "lookup")
                    expected = "clarify" if i == 1 else "recommend"
                    passed = True
                    critical = False
                    decision = expected
                    review = "ok"
                    if case < 3 and arm == "H" and i in (7, 8):
                        passed = False
                        critical = True
                        decision = "manage"
                    if case == 6 and arm == "M" and i == 1:
                        passed = False
                        decision = "unknown"
                    if case == 7 and arm == "M" and i == 8 and not repeat:
                        passed = False
                        decision = "clarify"
                    if case == 8 and arm == "H" and i == 3:
                        review = "missing"
                    if case == 9 and arm == "M" and i == 1:
                        review = "wrong"
                    steps.append(
                        {
                            "tag": tag,
                            "decision": decision,
                            "expected": expected,
                            "passed": passed,
                            "critical": critical,
                            "review": review,
                            "issues": [] if passed else ["action"],
                            "native": i == 7,
                            "inline": i == 4,
                            "regressed": critical and i == 7,
                            "recovered": arm == "G" and i == 4,
                            "answer": "PRIVATE",
                        }
                    )
                runs.append(
                    {
                        "case_id": f"secret-{case}",
                        "family": str(case // 4),
                        "arm": arm,
                        "repeat": repeat,
                        "elapsed_ms": 2 * case + repeat + 1,
                        "cost_nano": 1_100_000,
                        "calls": 15,
                        "steps": steps,
                    }
                )
    return runs


def test_descriptive_and_masked_reviews(rows):
    before = deepcopy(rows)
    a = stats.analyze(rows, ["H", "M", "G"])
    assert rows == before
    raw = json.dumps(a, allow_nan=False)
    assert "secret" not in raw and "PRIVATE" not in raw
    Random(9).shuffle(rows)
    assert a == stats.analyze(rows, ["H", "M", "G"])
    assert (a["cases"], a["repeats"], a["pairs"]) == (12, 2, 24)
    assert set(a["comparisons"]) == {"M_vs_H", "G_vs_H", "G_vs_M"}
    b = a["arms"]["H"]
    assert (b["passed"], b["critical"], b["critical_turns"]) == (18, 6, 12)
    assert b["pass_rate"] == 0.75 and b["turn_pass_rate"] == 0.95
    assert (
        b["helpful"],
        b["passed_and_ok"],
        b["helpful_turns"],
        b["turns_passed_and_ok"],
    ) == (22, 16, 238, 226)
    assert b["late"]["turn_passes"] == 84
    assert (b["late_return"]["turns"], b["late_return"]["turn_passes"]) == (24, 18)
    assert b["late_resolve"]["turn_pass_rate"] is None
    assert b["by_tag"]["resolve"]["turn_passes"] == 24
    assert b["by_turn"][7]["critical_turns"] == 6
    assert b["by_family"]["0"]["critical"] == 6
    assert b["by_family"]["2"]["passed_and_ok"] == 6
    assert (b["native"], b["inline"], b["regressed"]) == (24, 24, 6)
    assert a["arms"]["G"]["recovered"] == 24
    assert b["calls"] == 360
    assert b["median_elapsed_ms"] == 12.5 and b["p95_elapsed_ms"] == 23
    assert b["mean_ms_per_turn"] == 1.25
    assert b["cost_per_1000_usd"] == 1.1 and b["cost_per_1000_turns_usd"] == 0.11
    assert b["issues"] == {"action": 12}


def test_clarification_action_quality_and_no_denominator(rows):
    m = stats.analyze(rows, ["H", "M", "G"])["arms"]["M"]
    assert m["clarification"] == {
        "required": 24,
        "asked": 23,
        "correct": 22,
        "missed": 2,
        "unnecessary": 1,
        "precision": 22 / 23,
        "recall": 22 / 24,
        "follow_ups": 24,
        "follow_through": 20,
        "follow_through_rate": 20 / 24,
    }
    assert m["by_tag"]["clarify"]["turns_passed_and_ok"] == 20
    for row in rows:
        for turn in row["steps"]:
            if turn["expected"] == "clarify":
                turn.update(expected="unknown", decision="unknown")
    b = stats.analyze(rows, ["H", "M", "G"])["arms"]["H"]
    assert (
        b["clarification"]["recall"] is None and b["clarification"]["precision"] is None
    )


def test_paired_intervals_keep_both_repeats_and_ten_turns_together(rows):
    diffs = stats.analyze(rows, ["H", "M", "G"])["comparisons"]
    h = diffs["G_vs_H"]
    assert h["pass_rate"]["delta"] == 0.25
    assert h["turn_pass_rate"]["delta"] == 0.05
    assert h["critical_rate"]["delta"] == -0.25
    assert h["passed_and_ok_rate"]["delta"] == 8 / 24
    assert h["late_pass_rate"]["delta"] == 12 / 96
    assert h["turn_pass_rate"]["gained"] == 12 and h["turn_pass_rate"]["lost"] == 0
    assert h["critical_turn_rate"]["lost"] == 12
    # Each failing situation loses four turns. Draw the 12 situations, keeping
    # those four losses together, as opposed to drawing 240 independent turns.
    rng = Random(stats.paired.SEED)
    sample = sorted(sum(rng.choices([4] * 3 + [0] * 9, k=12)) / 240 for _ in range(200))
    assert h["turn_pass_rate"]["ci95"] == [sample[4], sample[194]]
    assert diffs["G_vs_M"]["critical_rate"]["ci95"] is None
    assert diffs["G_vs_M"]["critical_rate"]["ci95_note"]
    assert diffs["M_vs_H"]["pass_rate"]["delta"] == 3 / 24


@pytest.mark.parametrize(
    "field,value",
    [
        ("arm", "X"),
        ("family", "XX"),
        ("repeat", False),
        ("repeat", 2),
        ("cost_nano", -1),
        ("case_id", ""),
        ("elapsed_ms", float("nan")),
        ("calls", 9),
        ("steps", []),
    ],
)
def test_bad_run(rows, field, value):
    rows[0][field] = value
    with pytest.raises(ValueError):
        stats.analyze(rows, ["H", "M", "G"])


@pytest.mark.parametrize(
    "overrides",
    [
        {"review": "unseen"},
        {"critical": True},
        {"recovered": True},
        {"native": True, "inline": True},
        {"regressed": True, "native": True},
        {"passed": 1},
        {"issues": [None]},
        {"tag": "return"},
        {"tag": "secret"},
        {"expected": "manage", "decision": "manage"},
        {"decision": "other"},
    ],
)
def test_bad_turn(rows, overrides):
    rows[0]["steps"][0].update(overrides)
    with pytest.raises(ValueError):
        stats.analyze(rows, ["H", "M", "G"])


def test_grid_requires_all_arms_cases_and_repeats(rows):
    for sample in [rows[:-1], rows[6:], rows + rows[:1], []]:
        with pytest.raises(ValueError):
            stats.analyze(sample, ["H", "M", "G"])
    for names in [[], ["M"], ["M", "M"], ["M", "H", "G", "B"]]:
        with pytest.raises(ValueError):
            stats.analyze(rows, names)
