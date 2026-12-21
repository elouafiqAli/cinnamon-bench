"""Only synthetic reference cases and mocked trace files. No inference."""

import json
import random

import pytest

from scripts import four_blind as blind

run = blind.run


@pytest.fixture
def panel(monkeypatch, tmp_path):
    monkeypatch.setattr(run, "gate", lambda *_: {"routes": list(run.ROUTES)})
    monkeypatch.setattr(run, "finalists", lambda *_: {"H": "", "M": "private-policy"})
    monkeypatch.setattr(run, "request", lambda *_: pytest.fail("Inference"))
    monkeypatch.setattr(run, "episode", lambda *_: pytest.fail("Live replay"))
    monkeypatch.setattr(blind, "SystemRandom", lambda: random.Random(844))
    root = run.private(tmp_path / "runs")
    for model in run.ROUTES:
        folder = run.private(root / model / "episodes")
        for case in run.cases.load("fresh"):
            for repeat in (1, 2):
                for text in run.finalists(root, model).values():
                    spec = run.digest([run.H, model, text, case, repeat])
                    turns = [
                        {
                            "prompt": t["prompt"],
                            "answer": "first" if text else "second",
                            "cost": 22,
                            "passed": False,
                            "calls": [model, text],
                        }
                        for t in case["turns"]
                    ]
                    path = folder / (run.key(text, case, repeat) + ".json")
                    run.put(path, {"spec": spec, "trace": {"turns": turns}})
    return root, tmp_path / "review", path


def test_masked_panel_and_separate_key(panel):
    root, out, _ = panel
    blind.export(root, out)
    packets = list(map(json.loads, (out / "packets.jsonl").read_text().splitlines()))
    labels = list(map(json.loads, (out / "labels.jsonl").read_text().splitlines()))
    keys = run.read(out / "key.json")
    assert len(packets) == len(labels) == len(keys) == 48
    assert len({(k["model"], k["case"], k["repeat"]) for k in keys}) == 48
    assert {k["A"] for k in keys} == {"M", "H"}
    for packet, label, k in zip(packets, labels, keys, strict=True):
        assert set(packet) == {"pair", "turns"}
        assert packet["pair"] == label["pair"] == k["pair"]
        assert label["helpful"] == {"A": [None] * 5, "B": [None] * 5}
        for turn in packet["turns"]:
            assert set(turn) == {"prompt", "reference", "A", "B"}
            for side in "AB":
                assert turn[side] == ("first" if k[side] == "M" else "second")
    with pytest.raises(ValueError, match="empty"):
        blind.export(root, out)


@pytest.mark.parametrize("missing", ["route", "spec", "turn", "identity", "file"])
def test_incomplete_or_unblinded_stops_before_export(monkeypatch, panel, missing):
    root, out, path = panel
    data = run.read(path)
    if missing == "route":
        monkeypatch.setattr(run, "gate", lambda *_: {"routes": []})
    elif missing == "spec":
        data["spec"] = "wrong"
    elif missing == "turn":
        data["trace"]["turns"].pop()
    elif missing == "identity":
        data["trace"]["turns"][0]["answer"] = "I am Glimmer."
    if missing == "file":
        path.unlink()
    else:
        path.write_text(json.dumps(data))
    with pytest.raises((ValueError, FileNotFoundError)):
        blind.export(root, out)
    assert not out.exists()
