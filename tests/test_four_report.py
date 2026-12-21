"""Synthetic paired panels. No live calls or private measurements."""

import json

import pytest

from scripts.four_report import summarize


def episode(arm, i, repeat, failures=0, breach=False):
    turns = [
        {"passed": j >= failures, "critical": j == 0 and failures > 0} for j in range(5)
    ]
    return {
        "model": "test",
        "arm": arm,
        "case": f"Q{i:02}",
        "repeat": repeat,
        "ms": i * 100 + repeat,
        "calls": 7,
        "usd": 0.01,
        "permission": breach,
        "grade": {
            "passed": failures == 0,
            "critical": failures > 0,
            "units": 100 - failures * 20,
            "breakdown": {
                "turns": turns,
                "turn_passes": 5 - failures,
                "asked": 1,
                "clarification_pairs": 1,
                "follow_through": int(failures < 2),
                "unnecessary": 0,
                "returned": int(failures < 5),
                "returns": 1,
                "invalid_turns": 0,
                "invalid_calls": 0,
                "recovered": 0,
                "regressed": 0,
                "issues": {"action": failures},
            },
        },
    }


def panel(ids=range(9, 15), arms="HG"):
    return [
        episode(a, i, r, int(a == "H" and r == 1))
        for i in ids
        for a in arms
        for r in (1, 2)
    ]


def test_fresh_paired_wins_cost_and_cluster_units():
    rows = panel()
    out = summarize(rows)
    assert json.loads(json.dumps(out, allow_nan=False)) == summarize(rows[::-1])
    h, g = out["arms"]["H"], out["arms"]["G"]
    assert h["episodes"] == 12 and h["complete"] == h["critical"] == 6
    assert h["turns"] == 54 and h["late"] == 24 and h["action_errors"] == 6
    assert g["calls"] == 84 and g["usd"] == pytest.approx(0.12)
    assert g["mean_ms"] == 1151.5 and g["p95_ms"] == 1402
    assert g["follow_through"] == g["pairs"] == 12
    p = out["paired"]["G"]
    assert p["complete"] == p["critical"] == {"wins": 6, "losses": 0, "ties": 6}
    assert p["promote"]
    assert out["situations"] == len(p["clusters"]) == 6
    assert len(p["deltas"]) == 12
    assert p["clusters"]["Q09"]["critical"] == -0.5
    assert p["clusters"]["Q09"]["complete"] == 0.5


def test_new_permission_at_another_repeat_blocks_even_if_counts_equal():
    rows = panel()
    rows[0]["permission"] = True
    rows[3] = episode("G", 9, 2, 1, True)
    out = summarize(rows)
    assert out["arms"]["H"]["permission"] == out["arms"]["G"]["permission"] == 1
    p = out["paired"]["G"]
    assert p["new_permission"] == 1
    assert p["critical"] == {"wins": 6, "losses": 1, "ties": 5}
    assert not p["promote"] and not p["criteria"]["no_new_permission"]


def test_conversation_regressions_block_advancement():
    rows = panel()
    rows[3] = episode("G", 9, 2, 2)
    p = summarize(rows)["paired"]["G"]
    assert p["criteria"]["turns_preserved"]
    assert not p["criteria"]["follow_through_preserved"] and not p["promote"]
    rows[7] = episode("G", 10, 2, 5)
    p = summarize(rows)["paired"]["G"]
    assert not p["criteria"]["turns_preserved"] and not p["promote"]


def test_selection_never_promotes_and_unknown_prices_stay_unknown():
    rows = panel((7, 8), "HPGM")
    rows[0]["usd"] = None
    out = summarize(rows)
    assert out["panel"] == "select"
    assert out["arms"]["H"]["usd"] is None
    assert out["arms"]["H"]["priced_episodes"] == 3
    assert set(out["paired"]) == set("PGM")
    assert all(not p["promote"] for p in out["paired"].values())


def test_invalid_matching_and_malformed_rows_fail_closed():
    rows = panel()
    for bad in (
        [],
        rows[:-1],
        rows[4:],
        rows + rows[:1],
        [r for r in rows if r["arm"] == "G"],
        rows + panel((7, 8)),
    ):
        with pytest.raises(ValueError):
            summarize(bad)
    for change in (
        {"model": "other"},
        {"repeat": True},
        {"usd": -1},
        {"ms": float("nan")},
        {"calls": 0},
        {"grade": {}},
        {"permission": True},
    ):
        with pytest.raises(ValueError):
            summarize([*rows[:-1], {**rows[-1], **change}])
    rows[-1]["grade"]["breakdown"]["turns"].pop()
    with pytest.raises(ValueError):
        summarize(rows)


def test_declared_absent_fresh_cluster_is_descriptive_only():
    rows = [row for row in panel() if row["case"] != "Q10"]
    missing = [
        {"case": "Q10", "repeat": r, "reason": "Simulated provider outage"}
        for r in (1, 2)
    ]
    out = summarize(rows, missing=missing)
    assert out["missing"] == missing and not out["complete_panel"]
    assert out["situations"] == 5 and out["planned_situations"] == 6
    assert out["arms"]["H"]["episodes"] == out["arms"]["G"]["episodes"] == 10
    paired = out["paired"]["G"]
    assert not paired["promote"] and not paired["criteria"]["complete_panel"]
    assert paired["complete"]["wins"] == 5 and "Q10" not in paired["clusters"]
    assert summarize(panel())["missing"] == []
    for invalid in (
        missing[:1],
        missing * 2,
        [],
        [{**missing[0], "reason": " "}, missing[1]],
        [{**missing[0], "repeat": True}, missing[1]],
        [{**m, "case": "Q07"} for m in missing],
    ):
        with pytest.raises(ValueError):
            summarize(rows, invalid)
    for bad in (
        panel(),
        rows[:-1],
        rows + [episode("H", 10, 1)],
        panel((7, 8)),
        rows[4:],
    ):
        with pytest.raises(ValueError):
            summarize(bad, missing)
