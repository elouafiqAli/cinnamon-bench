import json

import pytest

from scripts import four_analyze as a
from scripts import four_run as r
from scripts.four_routes import ROUTES, digest, estimate


def test_choice_ranks_safety_before_complete_and_dense():
    tied = {"critical": 0, "complete": 1, "units": 201}
    table = {"H": dict(tied, complete=4), "P": tied, "G": tied, "M": tied}
    assert a.choose(table) == "P"
    table["P"] = dict(tied, critical=1, complete=3, units=399)
    assert a.choose(table) == "G"
    table["M"] = dict(tied, complete=2, units=200)
    assert a.choose(table) == "M"


def test_changed_or_duplicate_candidate_never_served(monkeypatch, tmp_path):
    app = {"H": digest(""), "P": digest("p"), "G": digest("g")}
    gates = {
        "candidates": {"nemo": app},
        "selection": {"nemo": {"arm": "G", "digest": digest("g")}},
    }
    monkeypatch.setattr(r, "gate", lambda _, name: gates[name])
    arms = {"H": "", "P": "p", "G": "g"}
    monkeypatch.setattr(r, "methods", lambda *_: arms)
    assert r.finalists(tmp_path, "nemo") == {"H": "", "G": "g"}
    arms["G"] = "p"
    with pytest.raises(ValueError, match="Candidates"):
        r.finalists(tmp_path, "nemo")
    app["G"] = digest("p")
    with pytest.raises(ValueError, match="Candidates"):
        r.finalists(tmp_path, "nemo")
    del app["G"]
    gates["selection"]["nemo"]["arm"] = "P"
    with pytest.raises(ValueError, match="Finalist"):
        r.finalists(tmp_path, "nemo")


def test_meter_detects_orphan_unfinished_and_price_drift(tmp_path):
    path = tmp_path / "ember" / "usage.jsonl"
    path.parent.mkdir()
    route = ROUTES["ember"]
    x = {
        "event": "start",
        "model": route.model,
        "digest": "abc",
        "attempt": 0,
        "time_ns": 1,
        "run": "tune-Q04",
    }
    tokens = {"input": 20, "output": 8, "cached": 4}
    y = dict(x, event="end", usage=tokens, usd=estimate(route, tokens))

    def measure(*entries):
        path.write_text("".join(json.dumps(t) + "\n" for t in entries))
        return a.usage(tmp_path, "ember")[1]

    assert measure(x, y)["calls"] == {"tune": 1}
    assert measure(x, dict(x, event="error"))["unpriced_attempts"] == {"tune": 1}
    for bad in [(x,), (y,), (x, x), (x, dict(y, usd=0)), (x, y, y)]:
        with pytest.raises(ValueError):
            measure(*bad)


def test_protocol_and_decisions_live_in_an_external_directory(tmp_path, monkeypatch):
    root = tmp_path / "private"
    with pytest.raises(ValueError):
        r.freeze(r.DATA, "pilot", r.protocol())
    with pytest.raises(ValueError):
        r.freeze(root, "../../elsewhere", {})
    r.freeze(root, "pilot", r.protocol())
    data = r.gate(root, "pilot")
    assert data["system"] == digest(r.H)
    assert data["data"] == digest(r.read_cases())
    assert set(data["routes"]) == set(ROUTES)
    assert r.gate(root, "missing") == {}
    r.freeze(root, "missing", {})
    with pytest.raises(ValueError, match="Conflicting"):
        r.freeze(root, "missing", {"sample": []})
    monkeypatch.setattr(r, "H", "changed")
    with pytest.raises(ValueError, match="Study changed"):
        r.gate(root, "pilot")
    path = r.gate_path(root, "missing")
    path.write_text(json.dumps({"payload": {"changed": []}, "digest": "wrong"}))
    with pytest.raises(ValueError, match="Gate changed"):
        r.gate(root, "missing")


def test_gate_cli_uses_private_review_files(tmp_path, monkeypatch):
    import sys

    from scripts import four_gate

    def execute(name, *paths):
        monkeypatch.setattr(
            sys, "argv", ["four_gate", str(tmp_path), name, *map(str, paths)]
        )
        four_gate.main()

    execute("pilot")
    assert r.gate(tmp_path, "pilot") == r.protocol()
    with pytest.raises(SystemExit):
        execute("parents", r.DATA / "cases.jsonl")
    draft = tmp_path / "guides.json"
    guides = {k: "A synthetic local instruction for method tests." for k in ROUTES}
    draft.write_text(json.dumps(guides))
    execute("parents", draft)
    assert r.gate(tmp_path, "parents") == guides
    review = tmp_path / "decision.json"
    proposal = {k: digest(k) for k in ROUTES}
    review.write_text(json.dumps({"proposed_gate": proposal}))
    execute("search", review)
    assert r.gate(tmp_path, "search") == proposal
