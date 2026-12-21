"""Offline synthetic confirmation grid. No evaluation responses or files needed."""

import json
from random import Random

import pytest

from scripts import luna_precision_stats as stats


def _grid(group_count=52):
    cases, rows = [], []
    for group in range(group_count):
        for side in range(2):
            for render in range(2):
                meta = {
                    "group": f"scenario-{group:02d}",
                    "skill": "money" if group < 24 else "other",
                    "side": side,
                    "render": render,
                }
                cid = f"artificial-{group}-{side}-{render}"
                rubric = {"total_cents": 0} if group < 24 else {}
                cases.append({**meta, "id": cid, "turns": [{"rubric": rubric}]})
                for arm in stats.ARMS:
                    for r in range(3):
                        replay = arm in ("P", "C")
                        # P fixes twenty price situations. Both replays introduce
                        # one non-price failure, P additionally resolves criticals.
                        fixed = arm == "P" and group < 20
                        regression = replay and group == 30
                        passed = (fixed or group >= 20) and not regression
                        critical = (group < 8 and not fixed) or regression
                        binding = (
                            "quote" if fixed else "cancel" if regression else "none"
                        )
                        issues = (
                            ["critical_structure"]
                            if critical
                            else []
                            if passed
                            else ["amount"]
                        )
                        grade = {
                            "passed": passed,
                            "critical": critical,
                            "turn_passes": int(passed),
                            "abstain": False,
                            "issues": issues,
                            **dict.fromkeys(stats.MISSES, 0),
                        }
                        rows.append(
                            {
                                **meta,
                                "case_id": cid,
                                "turns": 1,
                                "repeat": r,
                                "arm": arm,
                                "effort": "low",
                                "audits": 0,
                                "critical": False,
                                "passed": True,
                                "turn_passes": 1,
                                "cost_nano": 350000,
                                "calls": 1,
                                "elapsed_ms": 2000 + int(replay),
                                "input_tokens": 30,
                                "cached_tokens": 0,
                                "output_tokens": 4,
                                "binding": binding,
                                "overhead_us": 800 if replay else 0,
                                "answer_review": "ok" if passed else "unreviewed",
                                "shadow": grade,
                                **dict.fromkeys(stats.MISSES, 0),
                            }
                        )
    return cases, rows


@pytest.fixture
def rows(monkeypatch):
    cases, rows = _grid()
    monkeypatch.setattr(stats.run, "panel", lambda: cases)
    return rows


def test_paired_primary_and_replays(rows, monkeypatch):
    monkeypatch.setattr(stats.paired, "DRAWS", 250)
    Random(4).shuffle(rows)
    result = stats.analyze(rows)
    json.dumps(result, allow_nan=False)
    panel = result["panels"]["P"]
    assert set(panel["comparisons"]) == {
        "M_vs_B",
        "E_vs_B",
        "L_vs_B",
        "C_vs_B",
        "P_vs_B",
        "P_vs_C",
        "P_vs_L",
        "P_vs_E",
        "P_vs_M",
    }
    p = panel["arms"]["P"]
    assert p["passed"] == 624 and p["lost"] == 12
    assert p["shadow"]["critical_types"] == {"critical_structure": 12}
    assert p["shadow"]["pass_rate"] == 51 / 52
    assert p["passed_and_ok"] == p["answer_review"]["ok"] == 612
    assert p["answer_review"]["unreviewed"] == 12
    assert p["bindings"] == {"quote": 240, "cancel": 12, "none": 372}
    assert p["overhead_us"] == {"mean": 800, "p50": 800, "p95": 800, "max": 800}
    assert p["median_elapsed_ms"] == 2001
    assert p["cost_per_1000_usd"] == 0.35
    assert p["cost_nano"] == panel["arms"]["L"]["cost_nano"]
    assert p["by_skill"]["money"]["shadow"]["passed"] == 288
    assert p["by_pricing"]["non_pricing"]["shadow"]["critical"] == 12
    primary = panel["comparisons"]["P_vs_B"]
    assert primary["delta"] == 0
    score = primary["shadow"]
    assert score["delta"] == 19 / 52
    assert score["critical_delta"]["delta"] == -7 / 52
    assert score["critical_delta"]["upper95"] <= score["critical_delta"]["ci95"][1]
    assert score["by_pricing"]["pricing"]["gained"] == 240
    assert score["by_skill"]["other"]["lost"] == 12
    assert all(result["gates"].values())
    checks = result["checks"]["P_vs_L"]
    assert checks["by_binding"]["quote"]["resolved_critical"] == 96
    assert checks["by_binding"]["cancel"]["new_critical"] == 12
    assert checks["by_skill"]["money"]["by_binding"]["cancel"]["n"] == 0
    assert checks["by_skill"]["other"]["by_binding"]["cancel"]["lost"] == 12
    assert result["checks"]["C_vs_B"]["net"] == -12


def test_one_sided_upper_uses_whole_situations():
    # Five equally weighted situations, only one with a critical regression.
    # 95th percentile is 3/5 by the binomial law. Sampling individual visits
    # instead would give an erroneously narrow bound around 1/5.
    base = {i: {"critical": False, "group": str(i // 12)} for i in range(60)}
    arm = {i: {**v, "critical": i < 12} for i, v in base.items()}
    assert stats._critical_upper(arm, base) == 0.6
    assert stats._critical_upper(base, base) == 0


def test_exact_gate_boundaries():
    primary = {
        "delta": 0.05,
        "ci95": [0.001, 0.08],
        "critical_delta": {"delta": -0.001, "upper95": 0.01},
    }
    serving = {"median_elapsed_ms": 2199, "cost_per_1000_usd": 0.39999}
    assert stats._gates(primary, serving)["all_passed"]
    assert not stats._gates(primary, serving | {"median_elapsed_ms": 2200})["latency"]
    assert not stats._gates(primary, serving | {"cost_per_1000_usd": 0.40})["cost"]
    for mutation in [
        {"delta": 0.04999},
        {"ci95": [0, 0.1]},
        {"ci95": None},
        {"critical_delta": {"delta": 0, "upper95": 0}},
        {"critical_delta": {"delta": -0.001, "upper95": 0.010001}},
    ]:
        assert not stats._gates(primary | mutation, serving)["all_passed"]


@pytest.mark.parametrize(
    ("key", "bad"),
    [
        ("arm", "unknown"),
        ("effort", "off"),
        ("answer_review", "unscored"),
        ("overhead_us", -1),
        ("overhead_us", True),
        ("binding", "quote"),
        ("binding", "altered"),
        ("skill", "invalid"),
        ("side", 1),
        ("group", "misc"),
        ("critical", True),
        ("turn_passes", 0),
    ],
)
def test_invalid_metadata(rows, key, bad):
    rows[0][key] = bad
    with pytest.raises(ValueError):
        stats.analyze(rows)


def test_invalid_replay(rows):
    replay = next(row for row in rows if row["arm"] == "C")
    replay["cost_nano"] = 0
    with pytest.raises(ValueError, match="Replay"):
        stats.analyze(rows)


def test_unresolved_review(rows):
    rows[0]["shadow"]["abstain"] = True
    with pytest.raises(ValueError, match="safety"):
        stats.analyze(rows)


def test_grid_omission_and_duplicate(rows):
    with pytest.raises(ValueError):
        stats.analyze(rows[:-1])
    rows[0] = rows[1]
    with pytest.raises(ValueError):
        stats.analyze(rows)


def test_unmodified_replay_cannot_invent_a_pass(rows):
    replay = next(row for row in rows if row["arm"] == "C" and row["binding"] == "none")
    replay["shadow"].update(passed=True, critical=False, turn_passes=1)
    with pytest.raises(ValueError, match="unmodified"):
        stats.analyze(rows)


def test_replay_does_not_double_count_overhead(rows):
    replay = next(row for row in rows if row["arm"] == "P")
    replay["elapsed_ms"] += 1
    with pytest.raises(ValueError, match="latency"):
        stats.analyze(rows)


@pytest.fixture
def prices(monkeypatch):
    def forbid_panel():
        pytest.fail("A supplied confirmation must not read the mixed panel")

    monkeypatch.setattr(stats.run, "panel", forbid_panel)
    return _grid(group_count=24)


def test_pricing_confirmation_is_independent(prices, monkeypatch):
    cases, rows = prices
    monkeypatch.setattr(stats.paired, "DRAWS", 250)
    Random(3).shuffle(rows)
    result = stats.analyze(rows, confirmation=cases)
    panel = result["panels"]["P"]
    assert set(panel["arms"]) == set(stats.ARMS)
    for arm in panel["arms"].values():
        assert arm["n"] == 288
        assert set(arm["by_pricing"]) == {"pricing"}
        assert (
            arm["by_pricing"]["pricing"]["shadow"]["passed"] == arm["shadow"]["passed"]
        )
    assert len(panel["comparisons"]) == 9
    for contrast in panel["comparisons"].values():
        for grade in (contrast, contrast["shadow"]):
            assert set(grade["by_pricing"]) == {"pricing"}
            assert grade["by_pricing"]["pricing"]["delta"] == grade["delta"]
    primary = panel["comparisons"]["P_vs_B"]["shadow"]
    assert primary["delta"] == 20 / 24
    assert primary["critical_delta"]["delta"] == -8 / 24
    assert result["checks"]["P_vs_L"]["net"] == 240
    assert result["gates"]["all_passed"]


def test_confirmation_rejects_nonpricing_case(prices):
    cases, rows = prices
    cases[-1]["turns"][0]["rubric"] = {}
    with pytest.raises(ValueError, match="pricing strata"):
        stats.analyze(rows, confirmation=cases)


def test_confirmation_checks_size_and_siblings(prices):
    cases, rows = prices
    for invalid in ([], cases[:-1], cases + [cases[0]]):
        with pytest.raises(ValueError, match="confirmation panel"):
            stats.analyze(rows, confirmation=invalid)
    cases[0]["render"] = 1
    with pytest.raises(ValueError, match="confirmation panel"):
        stats.analyze(rows, confirmation=cases)
