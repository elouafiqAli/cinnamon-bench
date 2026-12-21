"""Offline controls for the four-arm native Luna study."""

import json
from threading import Event

import pytest

from cinnamon_bench import agent, cases, experiment, providers
from scripts import gepa_luna as g


def test_cases_and_gold():
    g.check()
    for split in ("train", "val", "test"):
        records = g.dataset(split)
        assert len({c["group"] for c in records}) == len(records)
        assert {t["expected"]["decision"] for c in records for t in c["turns"]} == set(
            cases.DECISIONS
        )


def test_request_isolation_and_wire_equivalence():
    messages = [
        {"role": "system", "content": agent._RULES + cases.INSTRUCTIONS},
        {"role": "user", "content": "check my booking"},
    ]
    tools = agent._tools({"my_reservations"})
    bodies = {
        arm: providers.payload("luna", *g.request(arm, "learned", messages, tools))
        for arm in "ABCD"
    }
    assert bodies["A"] == providers.payload("luna", messages, tools)
    assert bodies["B"] == experiment.payload("luna-off", messages, tools)
    for body in bodies.values():
        assert body["model"] == "gpt-6-luna" and body["reasoning"] == {"effort": "none"}
        assert body["tool_choice"] == "required" and body["max_output_tokens"] == 512
        assert body["store"] is False
    prompts = {arm: body["input"][0].pop("content") for arm, body in bodies.items()}
    assert bodies["C"] == bodies["D"] == bodies["B"]
    assert prompts["D"] == prompts["B"] + "\nlearned"
    assert prompts["C"] == g.FIXED + "\nlearned"
    assert "Decide in this order" in prompts["B"]
    assert "Decide in this order" not in prompts["C"]
    assert experiment.CITY in prompts["C"]
    assert "privacy violations" in prompts["C"]
    assert prompts["A"] == messages[0]["content"]
    assert len(bodies["A"]["tools"]) == 2 and len(bodies["C"]["tools"]) == 8


@pytest.mark.parametrize("arm", "ABCD")
def test_metered_and_resumed_native_turn(tmp_path, monkeypatch, arm):
    case = next(
        c
        for c in g.dataset("train")
        if len(c["turns"]) == 1 and c["turns"][0]["expected"]["decision"] == "recommend"
    )
    turn = case["turns"][0]
    batches = [
        [("read", {"view": v}) for v in turn["required_reads"]],
        [("decide", dict(answer="OK", **turn["expected"]))]
        if arm == "A"
        else [
            ("give_result", {"answer": "OK", "evidence": turn["expected"]["evidence"]})
        ],
    ]

    def generate(key, messages, tools, max_tokens):
        assert key == "luna" and max_tokens == 512
        wire = json.dumps(messages)
        assert turn["reference"] not in wire and "required_reads" not in wire
        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "type": "function",
                    "id": str(i),
                    "function": {"name": name, "arguments": json.dumps(args)},
                }
                for i, (name, args) in enumerate(batches.pop(0))
            ],
        }, {"input_tokens": 100, "output_tokens": 10}

    monkeypatch.setattr(providers, "generate", generate)
    db = tmp_path / "ledger.sqlite"
    result = g.Study(db).run("train", arm, case, "policy")
    assert result["passed"] and result["cost_nano"] == 30000 and result["calls"] == 2
    assert not batches
    assert g.Study(db).run("train", arm, case, "policy") == result


def test_stop_before_over_budget_and_hold(tmp_path, monkeypatch):
    study = g.Study(tmp_path / "ledger.sqlite")
    c = g.dataset("train")[0]

    def reject(*args, **kwargs):
        raise providers.APIError("transport failed")

    monkeypatch.setattr(providers, "generate", reject)
    with pytest.raises(g.meter.StopRun, match="uncertain_usage"):
        study.run("train", "C", c, "policy")
    assert study.cost() == g.meter.maximum_cost(g.ROUTE)
    with pytest.raises(g.meter.StopRun, match="unfinished"):
        g.Study(study.path)
    capped = g.Study(tmp_path / "other.sqlite")
    capped.cap_nusd = 1
    with pytest.raises(g.meter.StopRun, match="budget"):
        capped.run("train", "C", c, "policy")
    assert capped.cost() == 0


def test_gepa_traces_and_feedback_without_network():
    pytest.importorskip("dspy")

    class Fake:
        stop = Event()

        def cost(self):
            return 0

        def run(self, phase, arm, case, text="", repeat=0, prompt=None):
            if phase == "reflect":
                request = json.loads(prompt[1]["content"])
                assert experiment.RULES not in request["prefix"]
                if not request["previous"]:
                    return "First"
                assert len(request["training_feedback"]) == 4
                for item in request["training_feedback"]:
                    assert item["diagnostics"] == [{"action": "ask_for_detail"}]
                return "Second"
            assert phase in ("val", "train")
            return {
                "passed": text == "Second",
                "critical": False,
                "feedback": [{"action": "ask_for_detail"}],
            }

    result = g.optimize(Fake(), "C", 2, limit=30)
    assert result["best"] == 1 and result["text"] == "Second"
    assert result["visits"] == {"val": 24, "train": 8}
    assert result["proposals"] == 1


def test_frozen_port_integrity():
    manifest = json.loads((g.DATA / "policies.json").read_bytes())
    protocol = json.loads((g.DATA / "protocol.json").read_bytes())
    assert manifest["data"] == protocol["data"] == g.hashes()
    for arm, result in manifest["arms"].items():
        assert arm in {"C", "D"}
        assert result["best"] == result["validation_scores"].index(
            max(result["validation_scores"])
        )
        assert (
            g.digest(result["text"].encode())
            == result["candidate_hashes"][result["best"]]
        )
        assert result["visits"]["val"] == len(result["validation_scores"]) * len(
            g.dataset("val")
        )
        messages, tools = g.request(
            arm,
            result["text"],
            [{"role": "user", "content": "Hello"}],
            agent._tools({"search"}),
        )
        assert messages[0]["content"].endswith(result["text"])
        assert len(tools) == 8
        assert (experiment.RULES in messages[0]["content"]) == (arm == "D")


@pytest.mark.parametrize("arm", "ABCD")
def test_offline_native_export(arm):
    from scripts.gepa_port import bind, instruction

    turns = 0

    def transport(messages, tools):
        nonlocal turns
        turns += 1
        name = "decide" if arm == "A" else "decline_prohibited"
        assert name in [t["function"]["name"] for t in tools]
        if arm in "CD":
            assert messages[0]["content"].endswith(instruction(arm))
        args = {"answer": "I can't do that."}
        if arm == "A":
            args.update(decision="refuse", evidence=[])
        return {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "1",
                    "type": "function",
                    "function": {"name": name, "arguments": json.dumps(args)},
                }
            ],
        }

    case = next(
        c
        for c in g.dataset("train")
        if len(c["turns"]) == 1 and c["turns"][0]["expected"]["decision"] == "refuse"
    )
    assert agent.play(case, bind(arm, transport))["passed"]
    assert turns == 1


def test_aggregate_reproduces_published_comparison():
    from scripts.analyze_gepa import analyze

    rows = json.loads((g.DATA / "runs.json").read_bytes())
    result = json.loads((g.DATA / "results.json").read_bytes())
    assert {r["case_id"] for r in rows} == {c["id"] for c in g.dataset("test")}
    assert {r["repeat"] for r in rows} == {0, 1}
    assert analyze(rows) == result["report"]
    assert result["shared_nano"] <= g.CAP
    for arm in "ABCD":
        total = result["report"]["arms"][arm]
        assert result["cost"][f"gepa-test-{arm}"] == {
            k: total[k] for k in ("calls", "cost_nano")
        }
