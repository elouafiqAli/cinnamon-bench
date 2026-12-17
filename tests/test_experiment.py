"""Offline checks for the comparative policy and exact transport settings."""

import json
from pathlib import Path

import httpx
import pytest

from cinnamon_bench import agent
from cinnamon_bench import experiment as exp
from cinnamon_bench import providers as api
from scripts.analyze_experiment import paired

DATA = Path(__file__).resolve().parents[1] / "docs/data/experiment"
QUESTION = [{"role": "user", "content": "Check a trip."}]


def test_published_models_and_original_reasoning():
    rows = json.loads((DATA / "models.json").read_bytes())
    supplemental = json.loads((DATA.parent / "luna/models.json").read_bytes())
    assert [m["key"] for m in supplemental] == ["luna-low"]
    assert [m for m in exp.configuration() if m["key"] != "luna-low"] == rows
    assert [m for m in exp.configuration() if m["key"] == "luna-low"] == supplemental
    original = {r["key"]: r for r in rows if r["profile"] == "original"}
    assert original["haiku"]["provider"] == "Anthropic"
    assert original["luna"]["effort"] == "none"
    assert original.keys() == api.MODELS.keys()


@pytest.mark.parametrize("key", exp.ROUTES)
def test_wire_settings(key, monkeypatch):
    r = exp.ROUTES[key]
    body = exp.payload(key, QUESTION, agent._tools({"trip"}))
    if r.adapter == "gemini-35":
        monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "example-cloud-project")
        monkeypatch.setattr(api, "_vertex_token", lambda _: "mock")
        assert "/" + r.rate.model_id + ":generateContent" in exp.endpoint(key)[0]
        config = body["generationConfig"]
        assert config["temperature"] == r.temperature == 0
        assert config["thinkingConfig"]["thinkingLevel"] == r.effort
        assert config["maxOutputTokens"] == r.limit
        assert body["toolConfig"]["functionCallingConfig"]["mode"] == r.choice
        tools = body["tools"][0]["functionDeclarations"]
    else:
        assert r.rate.model_id == body["model"]
        assert "temperature" not in body and r.temperature is None
        if r.adapter == "haiku":
            assert "anthropic_version" not in body
            assert body["tool_choice"]["type"] == r.choice
            assert body["output_config"]["effort"] == r.effort
            assert body["max_tokens"] == r.limit
        else:
            assert body["reasoning"]["effort"] == r.effort
            assert body["tool_choice"] == r.choice
            assert body["max_output_tokens"] == r.limit
            assert body["store"] is False
            if r.adapter == "luna":
                assert body["prompt_cache_options"] == {"mode": "explicit"}
        tools = body["tools"]
    assert {f["name"] for f in tools} == {"read", *exp.ACTIONS}
    assert (exp.FOLLOW_UP in body.get("system", "")) == (
        key in {"haiku-v3", "haiku-high"}
    )


def test_rules_are_host_selected():
    msg = [
        {"role": "system", "content": "host header"},
        {"role": "user", "content": "local services"},
    ]
    system, tools = exp.revised(msg, agent._tools([]))
    assert exp.CITY in system[0]["content"] and exp.LOCAL not in system[0]["content"]
    assert len(tools) == 7
    msg[0]["content"] = "local services"
    assert exp.LOCAL in exp.revised(msg, [])[0][0]["content"]


def test_explicit_actions_do_not_infer_from_prose():
    assert {v[0] for v in exp.ACTIONS.values()} == set(agent.DECISIONS)
    for name, (decision, _) in exp.ACTIONS.items():
        args = {"answer": "No, this cannot work."}
        if decision not in {"clarify", "refuse", "unknown"}:
            args["evidence"] = ["winner", "loser"]
        call = api._call("abc", name, json.dumps(args))
        out = exp.normalize({"tool_calls": [call]})["tool_calls"][0]["function"]
        assert out["name"] == "decide"
        assert json.loads(out["arguments"]) == {
            "decision": decision,
            "evidence": [],
            **args,
        }


@pytest.mark.parametrize(
    "args",
    ['{"answer":"a","answer":"b"}', '{"answer":"a","evidence":["row"]}', "[]", "{"],
)
def test_bad_shape_is_not_repaired(args):
    call = api._call("abc", "cannot_verify", args)
    out = exp.normalize({"tool_calls": [call]})["tool_calls"][0]["function"]
    assert out["name"] == "cannot_verify"
    call = api._call("abc", "decide", args)
    assert (
        exp.normalize({"tool_calls": [call]})["tool_calls"][0]["function"]["name"]
        == "invalid_action"
    )


@pytest.mark.parametrize("key", ["sonnet", "terra-low", "luna-low", "gemini-pro"])
def test_replay_stays_in_memory(key, monkeypatch):
    r = exp.ROUTES[key]
    data = {
        "model": r.rate.model_id,
        "usage": {"input_tokens": 40, "output_tokens": 20},
    }
    args = {"view": "trip"}
    if key == "sonnet":
        data.update(
            stop_reason="tool_use",
            content=[
                {"type": "thinking", "signature": "private-marker"},
                {"type": "tool_use", "id": "a", "name": "read", "input": args},
            ],
        )
    elif key in ("luna-low", "terra-low"):
        data.update(
            status="completed",
            output=[
                {"type": "reasoning", "encrypted_content": "private-marker"},
                {
                    "type": "function_call",
                    "call_id": "a",
                    "name": "read",
                    "arguments": json.dumps(args),
                },
            ],
        )
    else:
        data = {
            "modelVersion": r.rate.model_id,
            "usageMetadata": {
                "promptTokenCount": 40,
                "candidatesTokenCount": 10,
                "thoughtsTokenCount": 10,
            },
            "candidates": [
                {
                    "finishReason": "STOP",
                    "content": {
                        "parts": [
                            {
                                "functionCall": {"name": "read", "args": args},
                                "thoughtSignature": "private-marker",
                            }
                        ]
                    },
                }
            ],
        }
    monkeypatch.setattr(exp, "endpoint", lambda _: ("https://provider.invalid", {}))
    with httpx.Client(
        transport=httpx.MockTransport(lambda req: httpx.Response(200, json=data))
    ) as client:
        monkeypatch.setattr(api, "_CLIENT", client)
        msg, usage = exp.generate(key, QUESTION, agent._tools({"trip"}))
        assert "private-marker" not in json.dumps([msg, usage])
        assert usage["output_tokens"] == 20
        output = {
            "role": "tool",
            "tool_call_id": msg["tool_calls"][0]["id"],
            "content": "{}",
        }
        second = exp.payload(key, [*QUESTION, msg, output], agent._tools([]))
        assert ("private-marker" in json.dumps(second)) == (key != "sonnet")
        assert "trip" in json.dumps(second)
        data["modelVersion" if key == "gemini-pro" else "model"] = "wrong-model"
        with pytest.raises(api.APIError, match="mismatch"):
            exp.generate(key, QUESTION, agent._tools({"trip"}))


def test_compare_never_hides_a_loss_or_changes_denominator():
    win = {"passed": True, "turns": [{"passed": True, "critical": False}]}
    loss = {"passed": False}
    a = {"A": win, "B": loss, "C": win}
    b = {"A": loss, "B": win, "C": win}
    assert paired(a, b) == {"gained": ["B"], "lost": ["A"], "unchanged": 1, "net": 0}
    with pytest.raises(ValueError):
        paired(a, {"A": loss})


def test_luna_reasoning_comparison_holds_policy_and_budget_fixed():
    off = exp.payload("luna-off", QUESTION, agent._tools({"trip"}))
    low = exp.payload("luna-low", QUESTION, agent._tools({"trip"}))
    assert off.pop("reasoning") == {"effort": "none"}
    assert low.pop("reasoning") == {"effort": "low"}
    assert low.pop("include") == ["reasoning.encrypted_content"]
    assert off == low
