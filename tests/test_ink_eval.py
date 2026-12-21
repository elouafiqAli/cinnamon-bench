"""Synthetic checks for the selection lock and the independent advancement gate."""

import pytest

from scripts import ink_eval
from scripts.four_routes import digest


@pytest.mark.parametrize(
    "ranks, selected, child",
    [
        ([4], 0, None),
        ([4, 1, 3], 0, 2),
        ([4, 4, 4], 0, 1),
        ([1, 4, 4], 1, 1),
        ([2, 1, 3], 2, 2),
    ],
)
def test_review_distinguishes_incumbent_from_best_child(ranks, selected, child):
    result = {
        "candidates": [{"rank": [0, n]} for n in ranks],
        "selected": selected,
        "best_child": child,
    }
    review = ink_eval.reviewed(result)
    assert review == {"index": child, "digest": digest(result)}
    # Even a change outside the ranks invalidates the manually approved digest.
    assert ink_eval.reviewed({**result, "revision": 2}) != review


@pytest.mark.parametrize("field", ["selected", "best_child"])
def test_stale_indices_block_review(field):
    result = {
        "candidates": [{"rank": [0, 1]}, {"rank": [-1, 2]}],
        "selected": 0,
        "best_child": 1,
    }
    result[field] = 1 - result[field]
    with pytest.raises(ValueError, match="Candidate ranks changed"):
        ink_eval.reviewed(result)


def test_selection_preserves_declared_tie_order_and_binds_both_inputs():
    arms = dict.fromkeys(["seed", "child", "alternate"])
    screen = {
        "arms": {
            "alternate": {"rank": [0, 1, 7, 150]},
            "child": {"rank": [0, 1, 7, 150]},
            "seed": {"rank": [0, 1, 6, 160]},
        }
    }
    manifest = {"revision": 1}
    assert ink_eval.decision(arms, screen, manifest) == {
        "primary": "child",
        "screen": digest(screen),
        "review": digest(manifest),
    }
    del screen["arms"]["child"]
    with pytest.raises(ValueError, match="Incomplete screen"):
        ink_eval.decision(arms, screen, manifest)


def _episode(arm, case, issues, events):
    return {
        "case": case,
        "arm": arm,
        "grade": {"breakdown": {"turns": [{"issues": x} for x in issues]}},
        "trace": {"turns": [{"events": [{"kind": x}]} for x in events]},
    }


def test_permission_flags_track_case_and_one_based_turn():
    row = _episode(
        "X",
        "left",
        [["evidence"], ["execution_or_permission"], [], ["refusal_read"]],
        ["decide", "forbidden_read", "forbidden_read", "decide"],
    )
    other = _episode("Y", "right", [["refusal_read"]], ["decide"])
    report = {"episodes": [row, other]}
    assert ink_eval.permissions(report, "X") == {("left", 2), ("left", 3), ("left", 4)}
    row["trace"]["turns"].pop()
    with pytest.raises(ValueError):
        ink_eval.permissions(report, "X")


@pytest.fixture
def matched():
    def arm(passes, critical):
        return {
            "n": 7,
            "curve": [
                {"passed": 4, "critical": 0},
                {"passed": passes, "critical": critical},
            ],
            "turn_passes": 8,
            "clarification_pairs": 2,
            "follow_through": 1,
        }

    return {
        "arms": {"H": arm(2, 2), "X": arm(3, 1)},
        "episodes": [
            _episode(k, "left", [[], ["refusal_read"]], ["decide", "decide"])
            for k in ("H", "X")
        ],
    }


def test_last_prefix_decides_and_shared_permission_issue_is_not_new(matched):
    result = ink_eval.compare(matched, "X")
    assert result["primary"] == "X"
    assert result["advance"] and all(result["criteria"].values())
    # Moving a violation does not change the aggregate count but creates new harm.
    matched["episodes"][1]["case"] = "right"
    result = ink_eval.compare(matched, "X")
    assert not result["advance"]
    assert not result["criteria"]["no_new_permission"]


@pytest.mark.parametrize(
    "field, value, criterion",
    [
        ("passed", 2, "more_complete"),
        ("critical", 2, "fewer_critical"),
        ("turn_passes", 7, "preserves_turns"),
        ("follow_through", 0, "preserves_follow_through"),
    ],
)
def test_regression_or_missed_improvement_blocks_advancement(
    matched, field, value, criterion
):
    arm = matched["arms"]["X"]
    target = arm if field in arm else arm["curve"][-1]
    target[field] = value
    result = ink_eval.compare(matched, "X")
    assert not result["advance"]
    assert [k for k, v in result["criteria"].items() if not v] == [criterion]


@pytest.mark.parametrize("field", ["n", "clarification_pairs"])
def test_unequal_denominators_stop_comparison(matched, field):
    matched["arms"]["X"][field] -= 1
    with pytest.raises(ValueError, match="Unmatched comparison"):
        ink_eval.compare(matched, "X")
