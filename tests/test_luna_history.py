"""Historical comparisons only use cases present in both published studies."""

import json

import pytest

from scripts import luna_history as history


def test_recompute_history():
    rows = history.published()
    assert len(rows) == 2016
    assert not any(r["case_id"].startswith("F") for r in rows)
    assert sum(r["turns"] for r in rows) == 2520
    summary = history.analyze(rows)
    assert summary == json.loads(
        (history.current.DATA / "history/comparison.json").read_bytes()
    )
    assert len(summary["arms"]) == 14
    for name, a in summary["arms"].items():
        for k in (
            "passed",
            "critical",
            "turns",
            "calls",
            "cost_nano",
            "cases_passed_all_repeats",
        ):
            assert a[k] == sum(s["arms"][name][k] for s in summary["panels"].values())
    diff = summary["comparisons"]["M_low_recent_vs_B_off_prior"]
    assert diff["net"] == 16
    assert diff["sign_test"]["positive"] == 13
    assert summary["panels"]["other"]["arms"]["M_low_recent"]["passed"] == 102


@pytest.mark.parametrize("change", ["duplicate", "missing", "group", "turns", "arm"])
def test_reject_unmatched_data(change):
    rows = history.published()
    if change == "duplicate":
        rows.append(rows[0])
    elif change == "missing":
        rows.pop()
    else:
        rows[0][change] = 2 if change == "turns" and rows[0]["turns"] == 1 else "bad"
    with pytest.raises(ValueError):
        history.analyze(rows)
