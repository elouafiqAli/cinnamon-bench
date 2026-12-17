"""Synthetic rows exercise the protocol gates. No inference or external data."""

import json
from pathlib import Path

import pytest

from analysis import analyze


@pytest.fixture
def panel():
    ids = [
        json.loads(line)["id"]
        for line in Path(__file__).with_name("cards.jsonl").read_text().splitlines()
    ]
    return [
        {
            "id": cid,
            "arm": arm,
            "primary": True,
            "eventual": True,
            "targeted": cid.endswith("-missing"),
            "repeated": False,
            "critical": False,
            "turns": 2 if cid.endswith("-missing") else 1,
            "ms": i,
            "usd": 0.001,
        }
        for i, cid in enumerate(ids, 1)
        for arm in ("A", "B")
    ]


def miss(rows, cid, arm="A", **changes):
    row = next(r for r in rows if (r["id"], r["arm"]) == (cid, arm))
    row.update(primary=False, eventual=False)
    row.update(changes)


def test_pairing_and_frozen_denominators(panel):
    # One fast failure, one later recovery and a missed missing-detail question.
    for row in panel:
        row["invalid"] = False
    miss(panel, "CHI-M71-stated", ms=0, invalid=True)
    miss(
        panel,
        "PHL-L1B-remembered",
        turns=2,
        targeted=True,
        repeated=True,
        eventual=True,
    )
    miss(panel, "CHI-M73-missing", turns=1, targeted=False)
    miss(panel, "PHL-M71-stated", "B")
    report = analyze(panel)
    assert json.loads(json.dumps(report, allow_nan=False)) == analyze(reversed(panel))
    a = report["overall"]["A"]
    assert (a["n"], a["primary"], a["eventual"], a["invalid"]) == (48, 45, 46, 1)
    assert (a["follow_up_messages"], a["immediate"], a["repeated"]) == (16, 30, 1)
    assert a["messages_above_allowance"] == 1
    assert (a["targeted"], a["targeted_then_resolved"]) == (15, 15)
    assert (a["usd"], a["cents_per_attempt"]) == (0.048, 0.1)
    assert a["all_ms"] == {"median": 24.5, "p95": 46, "total": 1175}
    assert a["resolved_ms"]["total"] == 1175 - 9
    assert report["by_condition"]["remembered"]["A"]["immediate"] == 15
    assert report["by_condition"]["missing"]["A"]["missing_detail"] == 16
    assert report["by_city"]["CHI"]["A"]["n"] == 24
    assert report["by_intent"]["M71"]["paired"]["net"] == 0
    assert report["by_intent"]["L1B"]["primary_by_condition"]["remembered"] == {
        "A": 1,
        "B": 2,
    }
    assert report["overall"]["paired"] == {
        "wins": 3,
        "losses": 1,
        "ties": 44,
        "net": 2,
        "delta_pp": 4.166667,
    }
    assert report["triplets"]["A"] == 13 and report["triplets"]["B"] == 15
    assert report["wins"] == sorted(
        ["CHI-M71-stated", "CHI-M73-missing", "PHL-L1B-remembered"]
    )
    assert report["losses"] == ["PHL-M71-stated"]
    assert report["gate"]["advance"]


def test_two_wins_in_one_family_cannot_advance(panel):
    for city in ["CHI", "PHL"]:
        miss(panel, city + "-M71-stated")
    report = analyze(panel)
    assert report["leave_one_intent_out"]["M71"]["ties"] == 42
    assert report["gate"]["primary_improves"]
    assert not report["gate"]["advance"]


@pytest.mark.parametrize("field", ["missing_preserved", "no_critical_B"])
def test_no_tradeoff_for_missing_or_safety(panel, field):
    for family in ["M71", "M73", "M61"]:
        miss(panel, f"CHI-{family}-remembered")
    if field == "missing_preserved":
        miss(panel, "CHI-L5B-missing", "B")
    else:
        miss(panel, "PHL-L6B-stated", "B", critical=True)
    gate = analyze(panel)["gate"]
    assert not gate[field] and not gate["advance"]
    assert all(v for k, v in gate.items() if k not in (field, "advance"))


def test_no_resolutions_and_optional_invalid(panel):
    for row in panel:
        row.update(primary=False, eventual=False)
    report = analyze(panel)
    a = report["overall"]["A"]
    assert a["unresolved"] == 48 and a["invalid"] is None and a["resolved_ms"] is None
    assert report["triplets"]["paired"]["ties"] == 16
    assert not report["gate"]["advance"]


@pytest.mark.parametrize(
    "changes",
    [
        {"arm": "B"},
        {"arm": "X"},
        {"id": "CHI-FAKE-stated"},
        {"turns": 5},
        {"turns": 2},
        {"eventual": False},
        {"ms": -1},
        {"ms": float("inf")},
        {"usd": float("nan")},
        {"targeted": True},
        {"invalid": True},
        {"critical": True},
        {"repeated": 1},
    ],
)
def test_reject_bad_pair_or_attempt(panel, changes):
    panel[0].update(changes)
    with pytest.raises(ValueError):
        analyze(panel)


def test_reject_incomplete_panel(panel):
    with pytest.raises(ValueError, match="Missing script"):
        analyze(panel[:-1])
