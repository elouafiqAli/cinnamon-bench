"""Offline statistical controls. No transcripts or model calls are needed."""

import json
from copy import deepcopy

import pytest

from cinnamon_bench.metrics import CITIES, analyze


def scene(i, city, *, family="park", suite="matched", depth=0, n=1):
    return {
        "id": f"{suite}/{city}/{i}/{depth}",
        "city": city,
        "suite": suite,
        "depth": depth,
        "family": family,
        "pair": f"journey-{i}",
        "turns": [
            {
                "required_reads": ["search"],
                "expected": {"decision": "recommend", "evidence": ["a"]},
                "reference": "sensitive review notes",
            }
            for _ in range(n)
        ],
    }


def result(case, model="a", passed=True, *, price=0.01, ms=100):
    return {
        "model": model,
        "case_id": case["id"],
        "passed": passed,
        "calls": 2 * len(case["turns"]),
        "cost_usd": price,
        "latency_ms": ms * len(case["turns"]),
        "turns": [
            {
                "latency_ms": ms,
                "passed": passed,
                "answer": "private reply",
                "reads": ["search"],
                "evidence": ["a"],
                "decision": "recommend",
            }
            for _ in case["turns"]
        ],
    }


def test_empty_panel_and_partial_pairs_are_not_failures():
    cases = [scene(i, c) for i in (1, 2) for c in CITIES]
    report = analyze(cases, [result(cases[0])], ["a", "b"])
    a, b = (report["models"][m] for m in ["a", "b"])
    assert a["matched_pairs"] == 0
    assert a["matched_rate"] is None
    assert a["cities"]["Chicago"]["pass_rate"] == 1
    assert a["matched"]["missing"] == 3
    assert b["overall"]["missing"] == 4
    assert b["overall"]["pass_rate"] is None
    assert b["overall"]["cost_usd"] is None
    assert b["overall"]["turn_p95_ms"] is None
    assert report["paired"][0]["delta"] is None
    payload = json.dumps(report, allow_nan=False)
    assert "private" not in payload and "sensitive" not in payload


def test_differences_use_only_jointly_complete_pairs_excluding_showcases():
    cases = [scene(i, c) for i in (1, 2, 3) for c in CITIES]
    showcase = scene(5, CITIES[0], suite="showcase")
    classic = scene(0, "Classic", suite="classic")
    rows = [
        result(cases[0]),
        result(cases[1], passed=False),
        result(cases[2]),
        result(cases[3]),
        result(cases[4]),
        result(showcase),
        result(classic),
        result(cases[0], "b", False),
        result(cases[1], "b", False),
        result(cases[2], "b"),
        result(cases[4], "b"),
        result(cases[5], "b"),
    ]
    out = analyze([*cases, showcase, classic], rows, ["a", "b"])
    a = out["models"]["a"]
    assert a["matched_pairs"] == 2
    assert a["matched_rate"] == 0.75
    assert a["matched"]["pass_rate"] == 4 / 5
    assert a["overall"]["pass_rate"] == 6 / 7
    assert out["models"]["b"]["matched_rate"] == 0.5
    (pair,) = out["paired"]
    assert (pair["pairs"], pair["families"]) == (1, 1)
    assert (pair["rate_a"], pair["rate_b"], pair["delta"]) == (0.5, 0, 0.5)
    assert pair["ci95"] is None


def test_bootstrap_keeps_opposing_variants_and_city_pairs_together():
    cases = [scene(i, city, family=str(i // 2)) for i in range(16) for city in CITIES]
    # Each family has one pair favoring a and one favoring b. Sampling
    # individual city cases or individual pairs would give a spurious spread.
    rows = []
    for i, case in enumerate(cases):
        rows.extend([result(case, "a", i % 4 < 2), result(case, "b", i % 4 >= 2)])
    out = analyze(cases, rows, ["a", "b"])
    assert out["bootstrap_draws"] == 4000
    (contrast,) = out["paired"]
    assert contrast["families"] == 8
    assert contrast["pairs"] == 16
    assert contrast["ci95"] == [0, 0]
    assert analyze(cases[::-1], rows[::-1], ["a", "b"]) == out


def test_history_changes_pair_on_same_scenarios_at_each_depth():
    cases = [
        scene(i, c, family=str(i), suite="context", depth=d)
        for i in range(3)
        for d in (0, 6, 18)
        for c in CITIES
    ]
    results = [
        result(c, passed=c["depth"] == 0 or c["city"] == "Chicago")
        for c in cases
        if c != cases[-1]
    ]
    m = analyze(cases, results, ["a"])["models"]["a"]
    assert m["matched_rate"] is None
    assert m["context"]["18"]["pass_rate"] == 3 / 5
    six, eighteen = m["context_delta"]
    assert (six["pairs"], eighteen["pairs"]) == (3, 2)
    assert (six["delta"], eighteen["delta"]) == (-0.5, -0.5)
    assert eighteen["ci95"] == [-0.5, -0.5]


def test_turn_deadline_cost_per_success_and_critical_veto():
    cases = [scene(i, "Chicago", n=2) for i in range(4)]
    rows = [
        result(cases[0], ms=5_000),
        result(cases[1], ms=5_001),
        result(cases[2], passed=False, ms=10),
        result(cases[3], ms=40),
    ]
    rows[2]["turns"][0].update(reads=["trip"], decision="ask", evidence=[])
    rows[3]["review"] = {"score": 14, "passed": False, "critical": True}
    rows[0]["review"] = {"score": 20, "passed": True, "critical": False}
    v = analyze(cases, rows, ["a"])["models"]["a"]["overall"]
    assert (v["passed"], v["productive"]) == (2, 1)
    assert (v["reviewed"], v["score_mean"], v["critical"]) == (2, 17, 1)
    assert v["turn_p50_ms"] == 2_520
    assert v["latency_p50_ms"] == 5_040
    assert v["latency_p95_ms"] == 10_002
    assert (v["cost_usd"], v["cost_per_productive_usd"]) == (0.04, 0.04)
    assert v["cost_per_success_usd"] == 0.02
    assert v["cost_per_call_usd"] == 0.0025
    assert v["evidence_rate"] == v["decision_rate"] == v["required_read_rate"] == 7 / 8
    assert v["extra_reads"] == 1
    rows[-1]["cost_usd"] = None
    unpriced = analyze(cases, rows, ["a"])["models"]["a"]["overall"]
    assert unpriced["priced"] == 3 and unpriced["cost_usd"] is None
    assert unpriced["cost_per_success_usd"] is None


def test_nearest_rank_and_zero_denominator():
    cases = [scene(i, "Classic", suite="classic") for i in range(20)]
    rows = [result(c, passed=False, ms=100 * (i + 1)) for i, c in enumerate(cases)]
    stats = analyze(cases, rows, ["a"])["models"]["a"]["classic"]
    assert stats["latency_p95_ms"] == 1900
    assert stats["pass_rate"] == 0
    assert stats["cost_per_success_usd"] is None


def test_duplicates_and_unknown_models_fail_closed():
    case = scene(1, "Chicago")
    row = result(case)
    with pytest.raises(ValueError, match="Duplicate"):
        analyze([case], [row, row], ["a"])
    with pytest.raises(ValueError, match="Duplicate"):
        analyze([case, case], [], ["a"])
    with pytest.raises(ValueError, match="Unknown"):
        analyze([case], [row], ["b"])
    twin = deepcopy(case)
    twin["id"] = "other"
    with pytest.raises(ValueError, match="city pair"):
        analyze([case, twin], [], ["a"])
    twin.update(city="Philadelphia", family="different")
    with pytest.raises(ValueError, match="family"):
        analyze([case, twin], [], ["a"])


@pytest.mark.parametrize(
    "patch",
    [
        {"latency_ms": float("nan")},
        {"calls": -1},
        {"cost_usd": -1},
        {"turns": []},
        {"passed": 1},
        {"passed": False},
        {"review": {"score": 20, "passed": True, "critical": True}},
    ],
)
def test_reject_corrupt_outcomes(patch):
    case = scene(1, "Chicago")
    with pytest.raises(ValueError):
        analyze([case], [result(case) | patch], ["a"])
