"""Synthetic complete factorial panels, without provider requests."""

import json
import subprocess
import sys
from itertools import product

import pytest

from scripts.luna_stages_stats import analyze


def runs():
    levels = ("off", "low")
    for policy, actor, checker, case, repeat in product(
        "VH", levels, levels, range(1, 25), range(3)
    ):
        audits = int(case > 1)
        yield {
            "arm": policy,
            "effort": actor,
            "checker": checker,
            "case_id": f"F{case:02}",
            "group": f"private-{case}",
            "repeat": repeat,
            "turns": 2,
            "passed": False,
            "turn_passes": 1,
            "critical": False,
            "elapsed_ms": 3 * case + repeat + 50 * (actor == "low"),
            "cost_nano": 1_000_000 + 100_000 * (checker == "low"),
            "calls": 2 + 2 * audits,
            "audits": audits,
            "empty_checks": int(checker == "low" and case == 2),
            "input_tokens": 100,
            "output_tokens": 15,
            "cached_tokens": 5,
            "dialogue": [{"answer": "private answer"}],
        }


def test_stage_contrasts_and_stability():
    rows = list(runs())
    for row in rows:
        if row["arm"] == "V" and row["checker"] == "off":
            if row["effort"] == "off":
                if row["case_id"] == "F01":
                    row.update(passed=True, turn_passes=2)
            elif row["case_id"] == "F02" or (
                row["case_id"] == "F03" and row["repeat"] == 0
            ):
                row.update(passed=True, turn_passes=2)
            elif row["case_id"] == "F01":
                row["critical"] = True
    out = analyze(rows)
    assert out == analyze(rows[::-1])
    assert (out["cases"], out["pairs"], out["groups"]) == (24, 72, 24)
    assert len(out["arms"]) == len(out["comparisons"]) == 8
    arm = out["arms"]["V_low_off"]
    assert arm["passes_by_repeat"] == [2, 1, 1]
    assert arm["cases_passed_all_repeats"] == 1
    assert arm["cases_with_mixed_results"] == 1
    assert arm["cases_passed_no_repeats"] == 22
    assert arm["p50_elapsed_ms"] == 88.5
    assert arm["p95_elapsed_ms"] == 121
    assert arm["mean_cost_usd"] == pytest.approx(0.001)
    assert arm["critical"] == 3
    assert arm["pass_rate"] == 4 / 72
    action = out["comparisons"]["V_low_off_vs_V_off_off"]
    assert action["stage"] == "actor"
    assert (action["gained"], action["lost"], action["tied"]) == (4, 3, 65)
    assert action["delta"] == 1 / 72
    assert action["delta_p50_elapsed_ms"] == action["delta_p95_elapsed_ms"] == 50
    assert action["new_critical"] == 3
    check = out["comparisons"]["V_low_low_vs_V_low_off"]
    assert check["stage"] == "checker"
    assert check["delta"] == -4 / 72
    assert check["resolved_critical"] == 3
    assert check["delta_mean_cost_usd"] == 0.0001
    both = out["arms"]["V_low_low"]
    assert both["empty_checks"] == 3
    assert both["empty_check_rate"] == 3 / 69
    assert out["interactions"]["V"]["delta"] == -1 / 72
    assert out["interactions"]["H"]["net"] == 0


def test_resamples_four_paired_settings_and_all_repeats_in_each_group():
    rows = list(runs())
    for row in rows:
        # Two groups of 12 cases. One has offsetting gains and losses,
        # the other gains a pass whenever both stages use low effort.
        case = int(row["case_id"][1:])
        row["group"] = "mixed" if case <= 12 else "gain"
        winning_actor = "off" if case <= 6 else "low"
        if row["checker"] == "low" and row["effort"] == winning_actor:
            row.update(passed=True, turn_passes=2)
    out = analyze(rows)
    assert (out["bootstrap_draws"], out["bootstrap_seed"]) == (4000, 12)
    actor = out["comparisons"]["H_low_low_vs_H_off_low"]
    assert actor["sign_test"]["tied"] == 1
    assert actor["ci95"] == [0, 1]
    assert out["interactions"]["H"]["ci95"] == [0, 1]
    assert out["interactions"]["H"]["delta"] == 0.5


def test_requires_exact_schedule():
    rows = list(runs())
    for bad in (
        [],
        rows[:-1],
        rows + rows[:1],
        [r for r in rows if r["case_id"] != "F01"],
        [dict(r, case_id="N01") if r["case_id"] == "F01" else r for r in rows],
        [dict(r, repeat=r["repeat"] + 1) for r in rows],
    ):
        with pytest.raises(ValueError):
            analyze(bad)


@pytest.mark.parametrize(
    "patch",
    [
        {"arm": "M"},
        {"effort": "high"},
        {"checker": "none"},
        {"group": "different"},
        {"empty_checks": True},
        {"empty_checks": -1},
        {"empty_checks": 1},
        {"audits": 3, "calls": 9},
        {"audits": 1, "calls": 2},
        {"cached_tokens": 101},
        {"passed": True},
        {"turn_passes": 2},
        {"passed": True, "turn_passes": 2, "critical": True},
    ],
)
def test_rejects_bad_measurements(patch):
    rows = list(runs())
    rows[0].update(patch)
    with pytest.raises(ValueError):
        analyze(rows)


def test_cli_reports_aggregates_only(tmp_path):
    path = tmp_path / "scores.json"
    cmd = [sys.executable, "-m", "scripts.luna_stages_stats", str(path)]
    rows = list(runs())
    path.write_text(json.dumps(rows))
    output = subprocess.check_output(cmd, text=True)
    assert "private" not in output and "F01" not in output
    assert json.loads(output)["arms"]["H_low_off"]["passed"] == 0
    path.write_text('[{"checker": "low", "checker": "off"}]')
    completed = subprocess.run(cmd, check=False, capture_output=True, text=True)
    assert completed.returncode and not completed.stdout
    assert "Duplicate JSON key" in completed.stderr
