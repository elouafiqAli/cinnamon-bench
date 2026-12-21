"""Prefix pass rates must reconcile with the unchanged whole-dialogue grades."""

import pytest

from scripts.ink_prefix import progressive


def grade(sequence):
    return {
        "passed": all(x == "p" for x in sequence),
        "critical": "c" in sequence,
        "breakdown": {
            "turns": [
                {
                    "passed": x == "p",
                    "critical": x == "c",
                    "issues": [] if x == "p" else ["action", "action", "evidence"],
                }
                for x in sequence
            ]
        },
    }


def test_prefix_ignores_later_recovery_and_retains_late_criticals():
    result = progressive([grade(x) for x in ("fpc", "ppp", "pcp", "pff")])
    assert result["n"] == 4
    curve = result["curve"]
    assert [p["turn"] for p in curve] == [1, 2, 3]
    assert [p["passed"] for p in curve] == [3, 1, 1]
    assert [p["rate"] for p in curve] == [0.75, 0.25, 0.25]
    assert [p["turn_passes"] for p in curve] == [3, 2, 2]
    assert [p["critical"] for p in curve] == [0, 1, 2]
    assert [p["first_failures"] for p in curve] == [1, 2, 0]
    assert [p["conditional_rate"] for p in curve] == [0.75, 1 / 3, 1]
    assert curve[1]["first_issues"] == {"action": 2, "evidence": 2}
    assert curve[2]["first_issues"] == {}


def test_empty_survivor_set_has_no_conditional_rate():
    curve = progressive([grade("fpp"), grade("cpp")])["curve"]
    assert [p["conditional_rate"] for p in curve] == [0, None, None]
    assert curve[-1]["rate"] == 0 and curve[-1]["turn_passes"] == 2


@pytest.mark.parametrize(
    "episodes",
    [
        None,
        [],
        [None],
        [{}],
        [grade("")],
        [grade("f"), grade("ff")],
        [dict(grade("p"), passed=False)],
        [dict(grade("c"), critical=False)],
        [dict(grade("p"), passed=1)],
        [dict(grade("p"), breakdown={"turns": [None]})],
    ],
)
def test_bad_episodes(episodes):
    with pytest.raises(ValueError):
        progressive(episodes)


@pytest.mark.parametrize(
    "update",
    [
        {"critical": 0},
        {"passed": 1},
        {"critical": True},
        {"issues": "evidence"},
        {"issues": [None]},
    ],
)
def test_bad_turn(update):
    g = grade("p")
    g["breakdown"]["turns"][0].update(update)
    with pytest.raises(ValueError):
        progressive([g])


def test_wrong_totals():
    g = grade("pc")
    for k in ("turn_passes", "critical_turns"):
        g["breakdown"][k] = 2
        with pytest.raises(ValueError):
            progressive([g])
        del g["breakdown"][k]
