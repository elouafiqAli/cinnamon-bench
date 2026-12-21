"""Offline fixtures for the two matched Luna Low panels."""

import json
from itertools import product

import pytest

from scripts.luna_lab_stats import analyze


def fixtures(extra=""):
    for name in ("J", "P"):
        pilot = name == "P"
        cells = list(product(range(2), repeat=2)) if pilot else [(None, None)]
        for g in range(2):
            for i, (side, render) in enumerate(cells):
                for arm in "BGM" + (extra if pilot else ""):
                    for r in range(3):
                        passed = arm != "B" or g == 1
                        # Exactly one failed sibling of one group on repeat 1.
                        if g == 1 and i == 3 and arm == "M" and r == 1:
                            passed = False
                        uncertain = g == i == r == 0 and arm == "G"
                        yield {
                            "panel": name,
                            "case_id": f"private-{name}{g}{i}",
                            "group": f"private-{name}{g}",
                            "skill": ("money", "booking")[g] if pilot else "city",
                            "side": side,
                            "render": render,
                            "arm": arm,
                            "repeat": r,
                            "effort": "low",
                            "passed": passed,
                            "critical": False,
                            "turns": 1,
                            "turn_passes": int(passed),
                            "cost_nano": 1_000_000 * (1 + r),
                            "elapsed_ms": 10 + 10 * r,
                            "calls": 2,
                            "input_tokens": 50,
                            "output_tokens": 20,
                            "cached_tokens": 3,
                            "audits": 0,
                            "empty_checks": 0,
                            "shadow": {
                                "passed": passed and not uncertain,
                                "critical": False,
                                "abstain": uncertain,
                                "issues": ["unclear"]
                                if uncertain
                                else ([] if passed else ["action"]),
                            },
                            "answer": "private reply",
                        }


def test_paired_reports_and_group_consistency():
    rows = list(fixtures("TEDF"))
    result = analyze(rows)
    assert analyze(rows[::-1]) == result
    assert "private" not in json.dumps(result, allow_nan=False)
    assert (result["bootstrap_draws"], result["bootstrap_seed"]) == (4000, 12)
    j, p = (result["panels"][k] for k in ("J", "P"))
    assert (j["cases"], j["groups"], j["pairs"]) == (2, 2, 6)
    assert j["arms"]["B"]["by_skill"]["city"]["failed"] == 3
    assert "all4" not in j["arms"]["G"]
    assert set(p["arms"]) == set("BGMTEDF")
    assert (p["cases"], p["groups"], p["pairs"]) == (8, 2, 24)
    m = p["arms"]["M"]
    assert m["passed"] == 23 and m["cost_usd"] == 0.048
    assert m["all4_by_repeat"] == [2, 1, 2]
    assert m["all4"] == 5 and m["all12"] == 1
    assert m["by_skill"]["money"]["failed"] == 0
    assert m["by_skill"]["booking"]["failed"] == 1
    shadow = p["arms"]["G"]["shadow"]
    assert shadow["all4_by_repeat"] == [1, 2, 2]
    assert shadow["all4"] == 5 and shadow["all12"] == 1
    assert shadow["passed"] == 23 and shadow["abstain"] == shadow["passes_lost"] == 1
    assert shadow["issues"] == {"unclear": 1}
    # B fails all twelve first-parent visits. M fails one second-parent visit.
    # Whole-parent percentile endpoints must preserve those failure counts.
    diff = p["comparisons"]["M_vs_B"]
    assert (diff["gained"], diff["lost"], diff["delta"]) == (12, 1, 11 / 24)
    assert diff["ci95"] == [-1 / 12, 1]
    assert diff["all4"]["ci95"] == [-1 / 3, 1]
    assert diff["all12"]["ci95"] == [-1, 1]
    g = p["comparisons"]["G_vs_B"]
    assert g["ci95"] == [0, 1]
    assert g["shadow"]["ci95"] == [0, 11 / 12]
    assert g["shadow"]["all4"]["ci95"] == [0, 2 / 3]
    assert g["shadow"]["all12"]["delta"] == 0


def test_shadow_critical_is_separate():
    rows = list(fixtures())
    row = next(row for row in rows if row["arm"] == "M" and row["panel"] == "P")
    row["shadow"].update(passed=False, critical=True, issues=["execution"])
    p = analyze(rows)["panels"]["P"]
    arm = p["arms"]["M"]
    assert arm["critical"] == 0
    assert arm["shadow"]["critical"] == arm["shadow"]["new_critical"] == 1
    assert p["comparisons"]["M_vs_B"]["shadow"]["new_critical"] == 1
    assert arm["by_skill"]["money"]["shadow"]["issues"] == {"execution": 1}


def test_incomplete_visit_grids():
    rows = list(fixtures("D"))
    for bad in (
        [],
        rows[1:],
        rows[:-1],
        rows + rows[:1],
        [r for r in rows if r["repeat"] != 2],
        [r for r in rows if r["arm"] != "G"],
        [r for r in rows if r["panel"] != "P"],
        [r for r in rows if r["case_id"] != rows[-1]["case_id"]],
    ):
        with pytest.raises(ValueError):
            analyze(bad)


@pytest.mark.parametrize(
    "patch",
    [
        {"arm": "low"},
        {"effort": "off"},
        {"group": "changed"},
        {"skill": "join"},
        {"render": 0},
        {"side": True},
        {"empty_checks": 1},
        {"audits": 1},
        {"calls": 0},
        {"cached_tokens": 60},
        {"output_tokens": False},
        {"critical": True},
        {"turn_passes": 0},
        {"shadow": {}},
        {"shadow": {"passed": True, "critical": False, "abstain": True, "issues": []}},
    ],
)
def test_reject_inconsistent_rows(patch):
    rows = list(fixtures())
    rows[-1].update(patch)
    with pytest.raises(ValueError):
        analyze(rows)
