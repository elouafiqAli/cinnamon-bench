"""Reproduce the public report and catch changes to its evidence."""

from copy import deepcopy

import pytest

from calibrate import BASE
from replay import host, lines, money, read, render, verify
from schedule import schedule


def test_published_study():
    rows = lines(BASE / "conversations.jsonl")
    charges = lines(BASE / "usage.jsonl")
    result = verify(rows, charges)
    assert result == read(BASE / "results.json")
    assert (
        render(rows, result) == (BASE.parents[2] / "docs/effort/index.html").read_text()
    )
    charges[0]["output"] += 1
    with pytest.raises(AssertionError):
        money(charges)


def test_wrong_action_fails_replay():
    c, order = schedule()[0]
    first = next(
        d
        for d in lines(BASE / "conversations.jsonl")
        if d["row"]["arm"] == order[0] and d["row"]["id"] == c["id"]
    )
    t = deepcopy(first["trace"][0])
    t["decision"] = "refuse"
    with pytest.raises(AssertionError):
        host(c, t, False)


def test_missing_response_stays_a_disagreement():
    from calibrate import report

    data = read(BASE / "calibration.json")
    (key,) = data["report"]["unreturned"]
    assert data["judgments"][key] is None
    assert key in report(data["controls"], data["judgments"])["errors"]
    assert data["report"]["groups"]["all"]["n"] == 48


def test_blind_opening_audit():
    from challenge import audit

    traces = lines(BASE / "conversations.jsonl")
    counts = audit(traces, BASE / "verification.csv")
    assert counts["all"]["n"] == 96
    assert counts["A"]["n"] == counts["B"]["n"] == 48
    assert counts == read(BASE / "audit.json")
