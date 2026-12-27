"""No paid calls. Compare both adapters through real city and SQLite hosts."""

import json
from types import SimpleNamespace

import pytest

from cinnamon_bench import agent, experiment, local_agent, providers
from scripts import ink_mini_v2 as mini
from scripts import run_experiment as runner


def response(*actions):
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "type": "function",
                "id": str(i),
                "function": {"name": name, "arguments": json.dumps(args)},
            }
            for i, (name, args) in enumerate(actions)
        ],
    }


def test_keeps_original_wire_and_frozen_roster():
    messages = [
        {"role": "system", "content": agent._RULES},
        {"role": "user", "content": "Trip?"},
    ]
    tools = agent._tools({"trip"})

    def body(key):
        return providers.payload(mini.BASE, *mini.prepare(key, messages, tools))

    baseline, candidate = body(mini.BASE), body(mini.V2)
    assert baseline == providers.payload(mini.BASE, messages, tools)
    assert (
        candidate["messages"][0]["content"] == experiment.RULES + "\n" + experiment.CITY
    )
    assert candidate["tools"] == [tools[0], *experiment.TERMINALS]
    for doc in baseline, candidate:
        del doc["messages"], doc["tools"]
    assert baseline == candidate
    assert candidate["reasoning_effort"] == "minimal" and candidate["temperature"] == 0
    assert (
        candidate["tool_choice"] == "auto" and candidate["max_completion_tokens"] == 512
    )
    assert mini.V2 not in providers.MODELS and mini.V2 not in experiment.ROUTES
    assert len(experiment.configuration()) == 19
    assert len({runner.fingerprint(r) for r in mini.ROUTES.values()}) == 2


@pytest.mark.parametrize("name", experiment.ACTIONS)
def test_all_final_actions(monkeypatch, name):
    decision = experiment.ACTIONS[name][0]
    args = {"answer": "Reply"}
    if decision not in ("unknown", "clarify", "refuse"):
        args["evidence"] = ["row"]

    def send(model, inputs, offered, max_tokens):
        assert (
            model == mini.BASE and max_tokens == 512 and offered == experiment.TERMINALS
        )
        return response((name, args)), {"input_tokens": 9}

    monkeypatch.setattr(providers, "generate", send)
    msg, usage = mini.generate(mini.V2, [], agent._tools([]))
    (call,) = agent._calls(msg)
    assert call.name == "decide" and agent._arguments(call) == {
        "decision": decision,
        "evidence": [],
        **args,
    }
    assert usage == {"input_tokens": 9}


@pytest.mark.parametrize(
    "bad",
    [
        response(),
        {"role": "assistant", "content": "Let me check."},
        response(("decide", {"answer": "no", "decision": "unknown", "evidence": []})),
        response(("read", {"view": "search"}), ("give_result", {})),
    ],
)
def test_bad_batch_repairs_without_suggesting_hidden_function(monkeypatch, bad):
    seen = []

    def send(model, messages, tools, max_tokens):
        seen.append(messages)
        if len(seen) == 1:
            return bad, {}
        return response(("cannot_verify", {"answer": "No data."})), {}

    monkeypatch.setattr(providers, "generate", send)
    turn = agent.play(
        runner.stages()[0][0][1], lambda m, t: mini.generate(mini.V2, m, t)[0]
    )["turns"][0]
    assert turn["decision"] == "unknown" and not turn["reads"]
    assert mini.REPAIR in seen[1][-1]["content"]
    for hint in mini.HINTS:
        user = {"role": "user", "content": hint}
        assert mini.prepare(mini.V2, [user], agent._tools([]))[0][-1] == user


def test_private_paired_stages_and_offline_report(tmp_path, monkeypatch):
    queue = []

    def send(model, inputs, tools, max_tokens):
        batch = queue.pop(0)
        names = {t["function"]["name"] for t in tools}
        assert all(name in names for name, _ in batch)
        return response(*batch), {"input_tokens": 100, "output_tokens": 20}

    monkeypatch.setattr(providers, "generate", send)

    def play(case, generate, snapshot=None):
        for t in case["turns"]:
            reads = t["required_reads"]
            if snapshot:
                # Detail calls may depend on the place IDs found by nearby.
                for discovery in (True, False):
                    batch = [
                        (r["tool"], r["args"])
                        for r in reads
                        if (r["tool"] == "nearby") == discovery
                    ]
                    if batch:
                        queue.append(batch)
            elif reads:
                queue.append([("read", {"view": view}) for view in reads])
            args = {**t["expected"], "answer": t["reference"]}
            if key == mini.BASE:
                queue.append([("decide", args)])
            else:
                decision = args.pop("decision")
                if decision in ("unknown", "clarify", "refuse"):
                    assert args.pop("evidence") == []
                name = next(
                    k for k, v in experiment.ACTIONS.items() if v[0] == decision
                )
                queue.append([(name, args)])
        return (
            local_agent.play(case, generate, snapshot)
            if snapshot
            else agent.play(case, generate)
        )

    root = tmp_path / "private"
    for stage, city, guided in [("probe", 1, 1), ("pilot", 10, 4), ("full", 160, 24)]:
        for key in mini.ROUTES:
            job = SimpleNamespace(root=root, stage=stage, model=key, jobs=1)
            runner.run(job, mini, play, play)
            assert not queue
        result = mini.compare(root, stage)
        for phase, expected in (("city", city), ("guided", guided)):
            pair = result[phase]
            assert pair["net"] == 0
            assert pair["proposal"]["surplus_only"] == 0
            assert pair["baseline"]["passed"] == pair["proposal"]["passed"] == expected
        if stage == "probe":
            with pytest.raises(runner.StopRun, match="incomplete_stage"):
                mini.compare(root, "pilot")
