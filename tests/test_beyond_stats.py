"""Offline checks for the five-arm study using synthetic scores."""

import json
import subprocess
import sys

import pytest

from scripts.beyond_stats import analyze


def runs(case, winners="", repeat=0, *, critical=""):
    return [
        {
            "arm": arm,
            "case_id": case,
            "group": f"group-{case}",
            "repeat": repeat,
            "passed": arm in winners,
            "critical": arm in critical,
            "turns": 2,
            "turn_passes": 2 if arm in winners else 1,
            "cost_nano": 10 + repeat,
            "calls": 3,
            "elapsed_ms": 100 * (repeat + 1),
        }
        for arm in "BGSMV"
    ]


def test_pairs_and_critical_changes_use_runs_but_inference_uses_cases():
    rows = [
        *runs("X", "SMV"),
        *runs("X", "SMV", 1, critical="G"),
        *runs("X", "BG", 2, critical="S"),
        *runs("Y", "BGSV"),
        *runs("Y", "BGV", 1),
        *runs("Y", "BGV", 2),
    ]
    out = analyze(rows)
    assert out == analyze(rows[::-1])
    assert out["cases"] == out["groups"] == 2
    assert out["repeats"] == 3 and out["pairs"] == 6
    assert out["bootstrap_draws"] == 4000
    assert set(out["arms"]) == set("BGSMV")
    assert out["arms"]["S"] == {
        "passed": 3,
        "pass_rate": 0.5,
        "cases_passed_all_repeats": 0,
        "cases_with_mixed_results": 2,
        "critical": 1,
        "turns": 12,
        "turn_passes": 9,
        "turn_pass_rate": 0.75,
        "cost_nano": 66,
        "mean_cost_nano": 11,
        "calls": 18,
        "median_elapsed_ms": 200,
    }
    results = out["comparisons"]
    assert set(results) == {
        "S_vs_G",
        "M_vs_G",
        "V_vs_G",
        "G_vs_B",
        "S_vs_B",
        "M_vs_B",
        "V_vs_B",
    }
    assert results["V_vs_G"]["role"] == "exploratory"
    assert results["G_vs_B"]["role"] == "secondary"
    assert results["V_vs_B"]["delta"] == 1 / 6
    s = results["S_vs_G"]
    assert (s["gained"], s["lost"], s["tied"], s["net"]) == (2, 3, 1, -1)
    assert s["new_critical"] == s["resolved_critical"] == 1
    assert s["delta"] == -1 / 6
    assert s["sign_test"] == {
        "positive": 1,
        "negative": 1,
        "tied": 0,
        "p_two_sided": 1.0,
    }
    assert s["ci95"] == [-2 / 3, 1 / 3] and s["ci95_note"]
    assert s["p_holm"] == 1


@pytest.mark.parametrize(
    "simba, mipro, s_adjusted, m_adjusted",
    [(4, 6, 1 / 8, 1 / 16), (6, 4, 1 / 16, 1 / 8), (5, 5, 1 / 8, 1 / 8)],
)
def test_holm_excludes_verifier_and_secondary_tests(
    simba, mipro, s_adjusted, m_adjusted
):
    rows = []
    for i in range(8):
        winners = "V" + ("S" if i < simba else "") + ("M" if i < mipro else "")
        for repeat in range(3):
            rows.extend(runs(f"X{i}", winners, repeat))
    results = analyze(rows)["comparisons"]
    for name, comparison in results.items():
        primary = name in ("S_vs_G", "M_vs_G")
        assert comparison["primary"] == primary
        assert (comparison["role"] == "co-primary") == primary
        assert ("p_holm" in comparison) == primary
    assert results["V_vs_G"]["sign_test"]["p_two_sided"] == 2 / 2**8
    assert results["S_vs_G"]["sign_test"]["p_two_sided"] == 2 / 2**simba
    assert results["S_vs_G"]["p_holm"] == s_adjusted
    assert results["M_vs_G"]["p_holm"] == m_adjusted


def test_rejects_unmatched_or_partial_panels_and_shared_groups():
    rows = runs("X")
    with pytest.raises(ValueError, match="Duplicate"):
        analyze(rows + rows[:1])
    with pytest.raises(ValueError, match="Incomplete"):
        analyze(rows[:-1])
    with pytest.raises(ValueError, match="Incomplete"):
        analyze(rows + runs("X", repeat=1) + runs("Y"))
    with pytest.raises(ValueError, match="consecutive"):
        analyze(rows + runs("X", repeat=2))
    with pytest.raises(ValueError, match="consecutive"):
        analyze(runs("X", repeat=1))
    with pytest.raises(ValueError, match="own group"):
        analyze(rows + [dict(row, case_id="Y") for row in rows])


@pytest.mark.parametrize(
    "patch",
    [
        {"arm": "C"},
        {"group": "other"},
        {"case_id": ""},
        {"repeat": True},
        {"calls": 1},
        {"turns": 0},
        {"turn_passes": 1},
        {"passed": False},
        {"critical": True},
        {"critical": 0},
        {"elapsed_ms": -1},
        {"cost_nano": 1.5},
    ],
)
def test_rejects_malformed_scores(patch):
    rows = runs("X", "B")
    rows[0].update(patch)
    with pytest.raises(ValueError):
        analyze(rows)


def test_cli_aggregates_only_and_fails_on_duplicate_json_keys(tmp_path):
    path = tmp_path / "scores.json"
    rows = runs("private case", "S")
    path.write_text(json.dumps(rows))
    cmd = [sys.executable, "-m", "scripts.beyond_stats", str(path)]
    output = subprocess.check_output(cmd, text=True)
    assert json.loads(output) == analyze(rows)
    assert "private" not in output
    path.write_text('[{"arm":"B","arm":"M"}]')
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    assert result.returncode and not result.stdout
    assert "Duplicate JSON key" in result.stderr
