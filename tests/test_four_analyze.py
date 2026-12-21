import json

import pytest

from scripts import four_analyze as a
from scripts import four_replay as replay
from scripts import four_run as r
from scripts.four_routes import ROUTES, build, digest, estimate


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
    y = dict(
        x, event="end", usage=tokens, usd=estimate(route, tokens), resolved=route.model
    )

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


@pytest.mark.parametrize("name", ROUTES)
def test_meter_requires_an_allowed_resolved_model(tmp_path, name):
    path = tmp_path / name / "usage.jsonl"
    path.parent.mkdir()
    route = ROUTES[name]
    start = {
        "event": "start",
        "model": route.model,
        "digest": "request",
        "attempt": 0,
        "time_ns": 1,
        "run": "probe",
    }
    tokens = {"input": 3, "output": 2, "cached": 1}
    end = dict(start, event="end", usage=tokens, usd=estimate(route, tokens))

    def meter(**fields):
        path.write_text(json.dumps(start) + "\n" + json.dumps({**end, **fields}))
        return a.usage(tmp_path, name)[0]

    allowed = [route.model, *route.aliases]
    if route.family == "hf":
        allowed.append(route.model.rsplit(":", 1)[0])
    for resolved in allowed:
        assert meter(resolved=resolved)["probe"][0]["resolved"] == resolved
    for fields in ({}, {"resolved": "other-model"}):
        with pytest.raises(ValueError, match="resolved"):
            meter(**fields)


@pytest.mark.parametrize("split", ["select", "fresh"])
def test_analyzer_rejects_changed_answer_with_intact_receipts(
    tmp_path, monkeypatch, split
):
    model = "ember"
    case = r.cases.load(split)[0]
    label = r.key("", case, 1)
    entries = []

    def fake(name, root, key, messages, tools):
        body, _ = build(ROUTES[name], messages, tools)
        entries.append({"run": key, "writer": False, "digest": digest(body), "usd": 0})
        return {"role": "assistant", "content": ""}

    monkeypatch.setattr(r, "request", fake)
    original = r.episode(tmp_path, model, "", case)
    monkeypatch.setattr(r, "request", lambda *_: pytest.fail("Live inference"))
    assert replay.verified(tmp_path, model, "", case, 1, entries)[1] == original
    path = tmp_path / model / "episodes" / (label + ".json")
    record = r.read(path)
    record["trace"]["turns"][0]["answer"] = "Edited after scoring."
    path.write_text(json.dumps(record))
    monkeypatch.setattr(
        r, "eligible" if split == "select" else "finalists", lambda *_: {"H": ""}
    )
    monkeypatch.setattr(a, "usage", lambda *_: ({label: entries}, {}))
    with pytest.raises(ValueError, match="Reconstructed"):
        a.panel(tmp_path, model, split)


def test_audit_requires_every_planned_label_and_both_repeats(tmp_path, monkeypatch):
    model = "ember"
    guide = "Check the active request before giving an answer."
    r.freeze(tmp_path, "pilot", r.protocol())
    r.freeze(tmp_path, "parents", {k: guide for k in ROUTES})
    roster = {"H": digest(""), "P": digest(guide)}
    r.freeze(tmp_path, "candidates", {model: roster})
    r.freeze(tmp_path, "selection", {model: {"arm": "P", "digest": digest(guide)}})
    folder = r.private(tmp_path / model)
    for method in ("gepa", "mipro"):
        r.put(
            folder / f"{method}.json",
            {"behavior": guide, "candidates": [{"behavior": guide}]},
        )
    labels = {
        r.key(text, case, rep): ["receipt"]
        for split in r.cases.SPLITS
        for case in r.cases.load(split)
        for text in ([guide] if split == "tune" else ["", guide])
        for rep in ([1] if split in ("train", "tune") else [1, 2])
    }
    monkeypatch.setattr(replay, "usage", lambda *_: (labels, {}))
    monkeypatch.setattr(replay, "replay", lambda *args: len(args[-1]))
    assert replay.audit(tmp_path, model, fresh=True)["episodes"] == len(labels)
    for key in tuple(labels):
        saved = labels.pop(key)
        with pytest.raises(ValueError, match="episode receipts"):
            replay.audit(tmp_path, model, fresh=True)
        labels[key] = saved

    # A reviewed exclusion needs matching errors for both policies and both repeats.
    case = r.cases.load("fresh")[0]
    r.freeze(
        tmp_path,
        "missing",
        {
            model: [
                {"case": case["id"], "repeat": n, "reason": "Mock outage"}
                for n in (1, 2)
            ]
        },
    )
    failures = []
    for text in ("", guide):
        for rep in (1, 2):
            key = r.key(text, case, rep)
            labels.pop(key)
            row = {"run": key, "model": ROUTES[model].model, "digest": "request"}
            failures.extend(
                [dict(row, event="start"), dict(row, event="error", status=503)]
            )
    log = folder / "usage.jsonl"
    log.write_text("\n".join(map(json.dumps, failures[:-1])))
    with pytest.raises(ValueError, match="missing pair"):
        replay.audit(tmp_path, model, fresh=True)
    log.write_text("\n".join(map(json.dumps, failures)))
    assert replay.audit(tmp_path, model, fresh=True)["episodes"] == len(labels)
