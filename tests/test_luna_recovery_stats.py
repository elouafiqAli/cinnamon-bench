"""Synthetic matched conversations. No provider, prompt data or ledger required."""

import json
import sys
from random import Random
from types import SimpleNamespace

import pytest

from scripts import luna_recovery_stats as stats


def fake_row(meta, arm, repeat, group):
    # The first group has two critical turns in each draft, but only one
    # critical episode. All other synthetic conversations have one turn.
    n = 2 if group == 0 else 1
    critical = group < 12
    saved = group < {"M": 7, "E": 12}.get(arm, 0)
    worse = arm == "E" and group == 25
    delivered = (not critical or saved) and not worse
    checked = arm in ("H", "L", "M", "E")
    grade = {
        "passed": delivered,
        "critical": not delivered,
        "turn_passes": n * delivered,
        "abstain": False,
        "issues": [] if delivered else ["critical_structure"],
        **dict.fromkeys(stats.prior.MISSES, 0),
    }
    return {
        **meta,
        "repeat": repeat,
        "arm": arm,
        "effort": "low",
        "audits": 0,
        "turns": n,
        "elapsed_ms": 1901 if checked else 1800,
        "cost_nano": 350_000 if checked else 310_000,
        "calls": n * (2 + int(checked and arm != "L")),
        "input_tokens": 627,
        "output_tokens": 52,
        "cached_tokens": 0,
        "passed": True,
        "critical": False,
        "turn_passes": n,
        "answer_review": "ok" if delivered else "wrong",
        "shadow": grade,
        **dict.fromkeys(stats.prior.MISSES, 0),
        "draft_passes": n * int(not critical),
        "draft_critical": n * critical,
        "recovered": n * saved,
        "regressed": n * worse,
        "resolved_critical": n * saved,
        "new_critical": n * worse,
        "native_checks": n * (checked and arm != "L"),
        "inline_checks": n * (arm == "L"),
        "bound": n * saved,
    }


@pytest.fixture
def fixture(monkeypatch):
    items = []
    rows = []
    for g in range(36):
        for side in range(2):
            for render in range(2):
                meta = {
                    "group": f"synthetic-{g:02}",
                    "skill": ("price", "booking", "transfer")[g // 12],
                    "side": side,
                    "render": render,
                }
                cid = f"synthetic-{g:02}-{side}-{render}"
                items.append({**meta, "id": cid, "turns": [{}] * (2 if not g else 1)})
                for arm in stats.ARMS:
                    for repeat in range(3):
                        rows.append(fake_row({**meta, "case_id": cid}, arm, repeat, g))
    monkeypatch.setitem(
        sys.modules, "scripts.luna_recovery_run", SimpleNamespace(fresh=lambda: items)
    )
    monkeypatch.setattr(stats.paired, "DRAWS", 200)
    return items, rows


def test_all_contrasts_and_turn_level_recovery(fixture):
    _, rows = fixture
    Random(84).shuffle(rows)
    data = stats.analyze(rows)
    json.dumps(data, allow_nan=False)
    panel = data["panels"]["P"]
    assert tuple(panel["arms"]) == ("U", "A", "B", "H", "L", "M", "E")
    assert len(panel["comparisons"]) == 21
    for name in ["E_vs_M", "E_vs_L", "E_vs_U", "M_vs_A", "M_vs_B"]:
        assert name in panel["comparisons"]
    assert {k for k, v in panel["comparisons"].items() if v["primary"]} == set(
        stats.PRIMARY
    )
    b = panel["arms"]["B"]
    assert b["n"] == 432 and b["shadow"]["critical"] == 144
    assert b["recovery"]["served_critical"] == 156
    assert b["recovery"]["inline_checks"] == 0
    assert panel["arms"]["L"]["recovery"]["inline_checks"] == 444
    e = panel["arms"]["E"]
    assert e["n"] == 432
    assert e["cost_per_1000_usd"] == 0.35
    assert e["median_elapsed_ms"] == 1901
    assert e["shadow"]["passed"] == 420
    assert e["answer_review"]["ok"] == 420
    assert e["shadow"]["all12"] == 35
    assert e["shadow"]["critical_types"] == {"critical_structure": 12}
    assert e["by_skill"]["price"]["recovery"]["resolved_critical"] == 156
    assert e["by_skill"]["transfer"]["shadow"]["critical"] == 12
    assert e["recovery"] == {
        "turns": 444,
        "draft_passes": 288,
        "draft_critical": 156,
        "native_checks": 444,
        "inline_checks": 0,
        "bound": 156,
        "recovered": 156,
        "regressed": 12,
        "new_critical": 12,
        "resolved_critical": 156,
        "served_passes": 432,
        "served_critical": 12,
    }
    # Grader changes are a distinct metric from a model correcting its draft.
    assert e["recovered"] == 0 and e["lost"] == 12
    c = panel["comparisons"]["E_vs_H"]
    assert c["delta"] == 0
    primary = c["shadow"]
    assert primary["delta"] == 11 / 36
    assert primary["by_skill"]["price"]["gained"] == 144
    assert primary["by_skill"]["transfer"]["lost"] == 12
    assert primary["sign_test"]["positive"] == 12
    assert primary["sign_test"]["negative"] == 1
    assert primary["critical_delta"]["upper95"] < 0
    assert primary["critical_delta"]["delta"] == -11 / 36
    assert primary["p_holm"] == 2 * primary["sign_test"]["p_two_sided"]
    assert panel["comparisons"]["M_vs_H"]["shadow"]["p_holm"] == 2 / 2**7
    assert "p_holm" not in panel["comparisons"]["E_vs_M"]["shadow"]
    assert data["gates"]["E_vs_H"]["all_passed"]
    assert data["gates"]["M_vs_H"]["all_passed"]


@pytest.mark.parametrize(
    ("p", "expected"),
    [
        ((0.4, 0.3), (0.6, 0.6)),
        ((0.05, 0.05), (0.1, 0.1)),
        ((0.7, 0.9), (1, 1)),
        ((0.001, 0.995), (0.002, 0.995)),
    ],
)
def test_holm_is_monotone_and_capped(p, expected):
    table = {
        k: {"shadow": {"sign_test": {"p_two_sided": value}}}
        for k, value in zip(stats.PRIMARY, p, strict=True)
    }
    stats._adjust_primary(table)
    assert tuple(table[k]["shadow"]["p_holm"] for k in stats.PRIMARY) == expected


@pytest.mark.parametrize(
    ("key", "bad"),
    [
        ("repeat", 3),
        ("effort", "off"),
        ("calls", 0),
        ("skill", "other"),
        ("answer_review", "PASS"),
        ("native_checks", 1),
        ("inline_checks", -1),
        ("bound", True),
        ("recovered", 1),
        ("regressed", 1),
        ("draft_passes", 1),
        ("draft_critical", 0),
        ("new_critical", 1),
        ("resolved_critical", 1),
    ],
)
def test_metadata_and_recovery_validation(fixture, key, bad):
    _, rows = fixture
    rows[0][key] = bad
    with pytest.raises(ValueError):
        stats.analyze(rows)


def test_fail_closed_on_incomplete_grid_or_missing_review(fixture):
    items, rows = fixture
    with pytest.raises(ValueError):
        stats.analyze(rows[1:])
    with pytest.raises(ValueError):
        stats.analyze([rows[1], *rows[1:]])
    rows[0]["shadow"]["abstain"] = True
    with pytest.raises(ValueError, match="Unresolved"):
        stats.analyze(rows)
    items[0]["side"] = 1
    with pytest.raises(ValueError, match="panel"):
        stats.analyze(rows)


def test_separate_gepa_does_not_change_primary_and_prose_is_conjunctive(fixture):
    _, rows = fixture
    primary = stats.analyze(rows)
    changed = [
        {**r, "arm": "G", "answer_review": "wrong"} for r in rows if r["arm"] == "L"
    ]
    combined = stats.analyze(rows + changed)
    assert combined["gates"] == primary["gates"]
    pairs = combined["panels"]["P"]["comparisons"]
    for k, v in primary["panels"]["P"]["comparisons"].items():
        assert pairs[k] == v
    assert len(pairs) == 28
    assert not pairs["G_vs_L"]["primary"]
    assert pairs["G_vs_L"]["shadow"]["delta"] == 0
    assert pairs["G_vs_L"]["passed_and_ok"]["lost"] == 288
    with pytest.raises(ValueError):
        stats.analyze(rows + changed[:-1])
