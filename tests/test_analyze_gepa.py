"""Paired four-arm reports on synthetic task scores, without model calls."""

import json
import subprocess
import sys

import pytest

from scripts.analyze_gepa import analyze


def runs(case, winners, *, group=None, repeat=0, critical="", cost=1):
    return [
        {
            "arm": arm,
            "case_id": case,
            "group": group or case,
            "repeat": repeat,
            "passed": arm in winners,
            "critical": arm in critical,
            "turns": 2,
            "turn_passes": 2 if arm in winners else 1,
            "cost_nano": cost,
            "calls": 3,
            "elapsed_ms": 10 * cost,
            "answer": "private text",
        }
        for arm in "ABCD"
    ]


def test_arm_rates_stability_and_critical_flags_on_different_repeats():
    rows = [
        *runs("X01", "BC", critical="C"),
        *runs("X01", "BC", repeat=1, critical="B", cost=10),
        *runs("X02", "AC", cost=11),
        *runs("X02", "BC", repeat=1, cost=20),
    ]
    out = analyze(rows)
    assert out == analyze(rows[::-1])
    assert out["cases"] == out["groups"] == out["repeats"] == 2
    assert out["pairs"] == 4
    assert out["arms"]["C"] == {
        "passed": 3,
        "pass_rate": 0.75,
        "cases_passed_all_repeats": 1,
        "cases_with_mixed_results": 1,
        "critical": 1,
        "turns": 8,
        "turn_passes": 8,
        "turn_pass_rate": 1.0,
        "cost_nano": 42,
        "mean_cost_nano": 10.5,
        "calls": 12,
        "median_elapsed_ms": 105,
    }
    pairs = out["comparisons"]
    assert set(pairs) == {"C_vs_B", "D_vs_B", "A_vs_B"}
    c = pairs["C_vs_B"]
    assert c["primary"] and not pairs["D_vs_B"]["primary"]
    assert not pairs["A_vs_B"]["primary"]
    assert pairs["A_vs_B"]["delta"] == -0.25
    assert pairs["D_vs_B"]["delta"] == -0.5
    assert (c["gained"], c["lost"], c["tied"], c["net"]) == (2, 1, 1, 1)
    assert c["delta"] == 0.25
    assert c["new_critical"] == c["resolved_critical"] == 1
    assert c["ci95"] == [0, 0.5] and "Descriptive" in c["ci95_note"]
    assert c["sign_test"]["tied"] == 1


def test_bootstrap_and_exact_sign_test_keep_whole_groups_together():
    # One group with two opposing cases contributes six pairs but no sign.
    rows = []
    for repeat in range(3):
        for i in range(6):
            rows.extend(runs(f"X{i}", "C" if i < 5 else "B", repeat=repeat))
        rows.extend(runs("Y", "C", group="shared", repeat=repeat))
        rows.extend(runs("Z", "B", group="shared", repeat=repeat))
    out = analyze(rows)
    assert out["pairs"] == 24 and out["groups"] == 7
    assert out["bootstrap_draws"] == 4_000
    c = out["comparisons"]["C_vs_B"]
    assert c["delta"] == 0.5
    assert c["sign_test"] == {
        "positive": 5,
        "negative": 1,
        "tied": 1,
        "p_two_sided": 14 / 64,
    }
    assert c["ci95_note"] is None
    assert c["ci95"][0] <= 0 < c["ci95"][1] == 1
    assert out == analyze(rows[::-1])
    once = analyze([row for row in rows if row["repeat"] == 0])
    single = once["comparisons"]["C_vs_B"]
    assert single["ci95"] == c["ci95"] and single["sign_test"] == c["sign_test"]


def test_no_artificial_precision_with_one_group_or_no_variation():
    one = analyze(runs("X", "C"))["comparisons"]["C_vs_B"]
    assert one["ci95"] is None and one["ci95_note"]
    assert one["sign_test"]["p_two_sided"] == 1
    tied = analyze(runs("X", "BC") + runs("Y", "A"))["comparisons"]["C_vs_B"]
    assert tied["ci95"] is None and tied["ci95_note"]
    assert tied["sign_test"]["tied"] == 2
    assert tied["sign_test"]["p_two_sided"] == 1


def test_rejects_duplicate_and_unmatched_runs():
    rows = runs("X", "C")
    with pytest.raises(ValueError, match="Duplicate"):
        analyze(rows + rows[:1])
    with pytest.raises(ValueError, match="Incomplete"):
        analyze(rows[:-1])
    with pytest.raises(ValueError, match="Incomplete"):
        analyze(rows + runs("X", "C", repeat=1) + runs("Y", "C"))
    with pytest.raises(ValueError, match="group"):
        analyze(rows + runs("X", "C", group="other", repeat=1))


@pytest.mark.parametrize(
    "patch",
    [
        {"arm": "E"},
        {"group": ""},
        {"case_id": None},
        {"passed": 1},
        {"critical": "false"},
        {"repeat": True},
        {"calls": -1},
        {"turns": 0},
        {"turn_passes": 3},
        {"turn_passes": 1},
        {"cost_nano": 1.5},
        {"elapsed_ms": -10},
    ],
)
def test_rejects_malformed_scores(patch):
    rows = runs("X", "A")
    rows[0].update(patch)
    with pytest.raises(ValueError):
        analyze(rows)


def test_cli_prints_only_aggregates_and_rejects_bad_input(tmp_path):
    path = tmp_path / "scores.json"
    rows = runs("private case", "C")
    path.write_text(json.dumps(rows))
    cmd = [sys.executable, "-m", "scripts.analyze_gepa", str(path)]
    output = subprocess.check_output(cmd, text=True)
    assert json.loads(output) == analyze(rows)
    assert "private" not in output
    path.write_text("[]")
    error = subprocess.run(cmd, check=False, capture_output=True, text=True)
    assert error.returncode and not error.stdout and "nonempty" in error.stderr
