"""Offline DSPy optimization and split tests. No hosted models."""

import json
from collections import Counter
from threading import Event

import pytest

from scripts import beyond_search as s
from scripts import beyond_trial as trial


def test_fresh_panel_and_assignment():
    trial.check()
    a, b, c = s.panels()
    assert [len(rows) for rows in (a, b, c)] == [24] * 3
    for cases in [a, b, c]:
        assert len({row["group"] for row in cases}) == 24
    items = trial.schedule()
    assert items == trial.schedule()
    assert len(items) == 720
    assert set(Counter((arm, case["id"]) for _, case, arm in items).values()) == {3}
    assert len({(arm, case["id"], r) for r, case, arm in items}) == 720
    for i in range(0, len(items), 5):
        cluster = items[i : i + 5]
        assert len({case["id"] for _, case, _ in cluster}) == 1
        assert {arm for _, _, arm in cluster} == set("BGMSV")


def test_closed_loop_training_examples():
    for c in s.panels()[0]:
        text = s.demo(c)
        assert all(t["prompt"] in text and t["reference"] in text for t in c["turns"])
        for t in c["turns"]:
            assert not any(rid in text for rid in t["expected"]["evidence"])
    assert s.reward({"passed": True, "critical": True}) == 0
    assert s.reward({"passed": False, "critical": False}) == 0.5
    assert s.reward({"passed": True, "critical": False}) == 1


class Fake:
    def __init__(self):
        self.stop = Event()
        self.proposals = []
        self.cases = []

    def run(self, phase, arm, case, text="", repeat=0, prompt=None):
        if prompt:
            self.proposals.append(json.loads(prompt[1]["content"]))
            return f"Rule {len(self.proposals)}"
        self.cases.append(case["id"])
        return {
            "critical": False,
            "passed": "Rule" in text,
            "feedback": [{"wrong_action": True}],
        }


@pytest.mark.parametrize("method", ["S", "M"])
def test_real_optimizer_on_simulated_native_host(method):
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    study = Fake()
    result = s.search(study, method, 8)
    assert result["visits"] == len(study.cases) == 432
    assert result["proposals"] == len(study.proposals) == (24 if method == "S" else 8)
    assert len(result["shortlist"]) == 2
    assert not result["optimizer_kept_seed"]
    assert set(study.cases) == {c["id"] for c in s.panels()[0 if method == "S" else 1]}
    assert all("Rule" in entry["text"] for entry in result["shortlist"])
    for proposal in study.proposals:
        assert "expected" not in proposal and "case_id" not in proposal
        assert "program_code" not in proposal
        if method == "S":
            assert len(proposal["attempts"]) == 2


def test_shared_selection_uses_only_validation():
    study = Fake()
    candidates = {
        a: {"shortlist": [{"text": t, "examples": 0} for t in ("Miss", "Rule")]}
        for a in "SM"
    }
    policies = s.select(study, candidates, 2)
    assert set(study.cases) == {c["id"] for c in s.panels()[2]}
    assert len(study.cases) == 240
    assert policies["G"]["text"] == s.instruction("C")
    for arm in "SM":
        assert policies[arm]["selected"] == 1
        assert policies[arm]["selection"][1]["passed"] == 48


def test_trial_round_trip(tmp_path, monkeypatch):
    from contextlib import closing

    from scripts import gepa_luna as g

    # Real meter, no HTTP. A tiny stand-in session returns the reference action.
    # Audit dispatches and failures on native traces have separate coverage.
    fake = {
        "search": s.protocol(),
        "policies": {
            a: {"text": s.instruction("C") + ("" if a == "G" else a)} for a in "GSM"
        },
    }
    g.write_once(tmp_path / "beyond-frozen.json", fake)
    g.write_once(tmp_path / "beyond-trial.json", trial.protocol(tmp_path))

    def fake_generate(model, messages, tools, max_tokens):
        return {"role": "assistant", "content": "audit"}, {
            "input_tokens": 70,
            "output_tokens": 11,
        }

    def play(case, generate):
        turns = []
        for t in case["turns"]:
            generate(
                [{"role": "user", "content": t["prompt"]}], g.agent._tools(t["views"])
            )
            turns.append(
                dict(
                    **t["expected"],
                    reads=[],
                    answer=t["reference"],
                    events=[{"kind": "decide"}],
                )
            )
        return {"turns": turns}

    monkeypatch.setattr(g.agent, "play", play)
    monkeypatch.setattr(g.providers, "generate", fake_generate)
    study = g.Study(tmp_path / "ledger.sqlite")
    study.cap_nusd = s.CAP
    trial.evaluate(study, trial.policies(tmp_path), 1)
    with closing(study.connect()) as db:
        rows, result = trial.verify(tmp_path, db)
        assert len(rows) == 720
        assert result["report"]["cases"] == 48
        assert sum(t["calls"] for t in result["cost"].values()) == 900
        db.execute("update receipts set cost_nusd=1 where rowid=1")
        with pytest.raises(ValueError, match="Fee mismatch"):
            trial.verify(tmp_path, db)


@pytest.mark.parametrize("arm", ["B", "G", "S", "M", "V", "H"])
def test_reviewed_port(arm):
    from scripts import beyond_port as port
    from scripts import gepa_luna as g

    task = next(
        c
        for c in s.panels()[0]
        if len(c["turns"]) == 1 and c["turns"][0]["expected"]["decision"] == "refuse"
    )
    assert port.instruction("G") == port.instruction("V") == s.instruction("C")
    assert port.instruction("S").startswith(port.instruction("G"))
    assert "Training examples only." in port.instruction("M")
    calls = []

    def raw(messages, tools):
        calls.append(messages)
        if arm != "B":
            assert messages[0]["content"].endswith(port.instruction(arm))
        else:
            assert (
                messages[0]["content"] == g.experiment.RULES + "\n" + g.experiment.CITY
            )
        assert "decline_prohibited" in [t["function"]["name"] for t in tools]
        return {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "1",
                    "type": "function",
                    "function": {
                        "name": "decline_prohibited",
                        "arguments": json.dumps({"answer": "I can't do that."}),
                    },
                }
            ],
        }

    assert port.play(task, arm, raw)["passed"]
    assert len(calls) == 1


def test_reproduce_both_studies():
    from scripts import beyond_combo as combo
    from scripts import beyond_port as port

    rows = json.loads((s.DATA / "runs.json").read_bytes())
    followup = json.loads((s.DATA / "combo-runs.json").read_bytes())
    assert (
        trial.stats.analyze(rows)
        == json.loads((s.DATA / "results.json").read_bytes())["report"]
    )
    assert combo.compare(rows, followup) == json.loads(
        (s.DATA / "combo.json").read_bytes()
    )
    assert port.instruction("H") == port.instruction("M")
    with pytest.raises(ValueError, match="Missing"):
        combo.compare(rows, followup[:-1])
