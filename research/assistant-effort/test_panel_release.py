"""Exercise the handoff between private staging, release checks and readers."""

import json
from copy import deepcopy
from types import SimpleNamespace

import pytest

import panel_run
from panel_audit import historical
from panel_export import check_label
from panel_meter import Stop
from panel_public import project
from panel_run import CARDS, SETUPS, interrupted, schedule


def test_masking_and_public_fields():
    sample = next(historical())
    card = CARDS[sample["row"]["id"]]
    t = sample["trace"][0]
    assert project(card, t) == t
    altered = dict(t, evidence=["not in the snapshot"])
    assert project(card, altered, redact=True)["evidence"] == ["unverified-1"]
    for bad in (
        dict(t, private_data="x"),
        dict(t, answer="https://example.com"),
        altered,
    ):
        with pytest.raises(ValueError):
            project(card, bad)
    native = deepcopy(t)
    native["events"][0]["commentary"] = "internal text"
    with pytest.raises(ValueError):
        project(card, native)


def test_no_label_substitution():
    entry = next(historical())
    t = entry["trace"][0]
    p = {"turn": 1, "reply": t["answer"]}
    raw = {
        "candidates": [
            {
                "finishReason": "STOP",
                "content": {"parts": [{"text": json.dumps(t["judge"])}]},
            }
        ]
    }
    cached = SimpleNamespace(call=lambda *args: raw)
    check_label(cached, "masked", p, t["judge"])
    with pytest.raises(ValueError):
        check_label(cached, "masked", p, None)


def test_schedule_and_terminal_rejections():
    pairs = schedule()
    assert len(pairs) == len(set(pairs)) == 864
    assert set(pairs) == {(s, cid) for s in SETUPS for cid in CARDS}
    assert pairs == schedule()

    def entry(slot, status):
        return {"name": "agent.haiku.CHI-L1B-missing." + slot, "status": status}

    rows = [entry("1.1", "http429"), entry("1.1.attempt2", "settled")]
    m = SimpleNamespace(entries=lambda prefix: rows)
    assert not interrupted(m)
    rows.append(entry("1.2", "http403"))
    assert interrupted(m) == {("haiku", "CHI-L1B-missing", 1)}


def test_pause_fails_batch_and_preserves_other_routes(monkeypatch):
    seen = []

    def fake(m, k, cid):
        seen.append(k)
        if k == "luna":
            raise Stop("transport")
        return {"decision": "clarify"}

    m = SimpleNamespace(entries=lambda prefix: [], stats=lambda: 0)
    monkeypatch.setattr(panel_run, "opening", fake)
    with pytest.raises(Stop, match="inspect"):
        panel_run.collect(m, [("luna", "a"), ("luna", "b"), ("haiku", "c")], 1)
    assert seen == ["luna", "haiku"]
