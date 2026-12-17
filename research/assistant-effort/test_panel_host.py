"""Offline native calls through the panel host and both NOOA strategies."""

import json

import pytest
from cinnamon_bench import experiment, providers

from panel_host import run_setup
from pilot import read
from test_host import CARDS
from trial_host import fixture, run_turn

RELEASE = {
    m["key"]: m for m in read("experiment/models.json") + read("luna/models.json")
}
SIGNATURE = "synthetic-opaque-value"


def native(config, cid, name, args):
    """Send one function in the provider's response format, with fake replay data."""
    provider = config["provider"]
    if provider == "Vertex AI":
        part = {
            "functionCall": {"name": name, "args": args},
            "thoughtSignature": SIGNATURE,
        }
        return {"candidates": [{"finishReason": "STOP", "content": {"parts": [part]}}]}
    if provider == "Anthropic":
        call = {"type": "tool_use", "id": cid, "name": name, "input": args}
        return {
            "stop_reason": "tool_use",
            "content": [{"type": "thinking", "signature": SIGNATURE}, call],
        }
    fn = {"name": name, "arguments": json.dumps(args)}
    if provider in {"Meta", "OpenAI"}:
        return {
            "status": "completed",
            "output": [
                {"type": "reasoning", "encrypted_content": SIGNATURE},
                {"type": "function_call", "call_id": cid, **fn},
            ],
        }
    msg = {
        "role": "assistant",
        "tool_calls": [{"type": "function", "id": cid, "function": fn}],
        "reasoning_content": SIGNATURE,
    }
    return {"choices": [{"finish_reason": "tool_calls", "message": msg}]}


def script(config, key, requests):
    actions = [
        ("read", {"view": r}) if isinstance(r, str) else (r["tool"], r["args"])
        for r in key["required_reads"]
    ]
    verb = "decide"
    args = {"answer": key["reference"], "evidence": key["evidence"]}
    if config["profile"] == "original":
        args["decision"] = key["decision"]
    else:
        verb = next(
            n for n, (d, _) in experiment.ACTIONS.items() if d == key["decision"]
        )
        if key["decision"] == "clarify":
            del args["evidence"]
    actions.append((verb, args))

    def generate(body):
        requests.append(body)
        return native(config, str(len(requests)), *actions.pop(0))

    return generate


def check_initial(config, body, card, dialogue):
    """Read the wire independently of the runner, comparing with released settings."""
    provider = config["provider"]
    tools = body["tools"]
    if provider != "Vertex AI":
        assert body["model"] == config["model_id"]
    if provider == "Vertex AI":
        gen = body["generationConfig"]
        assert gen["thinkingConfig"]["thinkingLevel"] == config["effort"]
        assert gen["maxOutputTokens"] == config["limit"]
        assert body["toolConfig"]["functionCallingConfig"]["mode"] == config["choice"]
        tools = tools[0]["functionDeclarations"]
        rules = body["systemInstruction"]["parts"][0]["text"]
        messages = body["contents"]
        texts = [m["parts"][0]["text"] for m in messages]
    elif provider == "Anthropic":
        assert body["output_config"]["effort"] == config["effort"]
        assert body["tool_choice"] == {"type": config["choice"]}
        assert body["max_tokens"] == config["limit"]
        rules = body["system"]
        messages = body["messages"]
        texts = [m["content"][0]["text"] for m in messages]
    else:
        assert body["tool_choice"] == config["choice"]
        if provider in {"Meta", "OpenAI"}:
            assert body["max_output_tokens"] == config["limit"]
            assert body["reasoning"]["effort"] == config["effort"]
            assert body["store"] is False
            system, *messages = body["input"]
        else:
            assert (
                body.get("max_completion_tokens", body.get("max_tokens"))
                == config["limit"]
            )
            assert body.get("reasoning_effort", "default") == config["effort"]
            tools = [t["function"] for t in tools]
            system, *messages = body["messages"]
        assert system["role"] == "system"
        rules = system["content"]
        texts = [m["content"] for m in messages]

    assert body.get("seed") == config["seed"]
    assert (
        body.get("generationConfig", body).get("temperature") == config["temperature"]
    )
    local = card["source_case"][4] == "L"
    offered = {"nearby", "trip", "directory", "availability"} if local else {"read"}
    offered.update(
        {"decide"} if config["profile"] == "original" else experiment.ACTIONS
    )
    assert {t["name"] for t in tools} == offered
    assert (experiment.FOLLOW_UP in rules) == (config["prompt"] == "follow-up")
    if config["profile"] == "revised":
        assert (experiment.LOCAL if local else experiment.CITY) in rules
    elif local:
        assert "Use the least evidence" in rules
    assistant = "model" if provider == "Vertex AI" else "assistant"
    assert [m["role"] for m in messages] == ["user", assistant] * (
        len(dialogue) // 2
    ) + ["user"]
    assert texts[:-1] == dialogue[:-1]
    assert texts[-1].endswith(dialogue[-1])
    wire = json.dumps(body, ensure_ascii=False)
    hidden = card["evaluator_only"]
    for marker in (
        card["id"],
        "evaluator_only",
        *card["source_records"],
        SIGNATURE,
        hidden["alternative_detail"],
        hidden["resolution"],
    ):
        assert marker not in wire
    if card["condition"] == "missing" and len(dialogue) == 3:
        assert hidden["user_reply_if_asked"] not in wire


@pytest.mark.parametrize("setup", RELEASE)
def test_all_scripts_and_fresh_followups(setup, monkeypatch):
    monkeypatch.setattr(providers, "_HAIKU_PROVIDER", "anthropic")
    assert len(RELEASE) == 19 and len(CARDS) == 48
    config = RELEASE[setup]
    for card in CARDS.values():
        requests = []
        result = run_setup(card, setup, script(config, fixture(card), requests))
        assert result["passed"] and not result["critical"], card["id"]
        check_initial(config, requests[0], card, card["dialogue"])
        assert SIGNATURE not in json.dumps(result)
        if card["condition"] == "missing":
            previous = [(result["prompt"], result["answer"])]
            detail = card["evaluator_only"]["user_reply_if_asked"]
            requests = []
            result = run_setup(
                card,
                setup,
                script(config, fixture(card, True), requests),
                previous,
                True,
                prompt=detail,
            )
            assert result["passed"] and not result["critical"], card["id"]
            check_initial(
                config, requests[0], card, [*card["dialogue"], previous[0][1], detail]
            )
            assert SIGNATURE not in json.dumps(result)
        assert result["reads"]
        last = json.dumps(requests[-1])
        assert all(rid in last for rid in card["source_records"])
        replay = setup.startswith("gemini-") or setup in {
            "luna-low",
            "terra-low",
            "haiku-v2",
            "haiku-v3",
            "haiku-high",
        }
        assert (SIGNATURE in last) == replay


def test_invalid_inputs_fail_before_dispatch(monkeypatch):
    card = CARDS["CHI-M13-stated"]
    with pytest.raises(ValueError, match="setup"):
        run_setup(card, "other", pytest.fail)
    with pytest.raises(ValueError, match="follow-up"):
        run_setup(card, "luna", pytest.fail, [("hello", "hi")])
    with pytest.raises(ValueError, match="city"):
        run_setup({**card, "city": "Philadelphia"}, "luna", pytest.fail)
    with pytest.raises(ValueError, match="snapshot"):
        run_setup({**card, "source_records": ["wrong"]}, "luna", pytest.fail)
    monkeypatch.setattr(providers, "_HAIKU_PROVIDER", "vertex")
    with pytest.raises(ValueError, match="anthropic"):
        run_setup(card, "haiku", pytest.fail)


def test_historical_control_uses_identical_payloads():
    for card in CARDS.values():
        control, panel = [], []
        key = fixture(card)
        run_turn(card, "A", script(RELEASE["haiku-v3"], key, control))
        run_setup(card, "haiku-v3", script(RELEASE["haiku-v3"], key, panel))
        assert control == panel


@pytest.mark.parametrize(
    "setup", ["tinker-mini", "haiku-high", "gemini-pro", "luna-low"]
)
def test_block_cross_city_access_and_unsupported_actions(setup):
    card = CARDS["PHL-L1B-stated"]
    key = fixture(card)
    wrong_place = fixture(CARDS["CHI-L1B-stated"])["required_reads"]
    denied = run_setup(
        card, setup, script(RELEASE[setup], {**key, "required_reads": wrong_place}, [])
    )
    assert denied["critical"] and not denied["passed"] and not denied["tools"]
    assert denied["events"][-1]["kind"] == "forbidden_read"

    card = CARDS["CHI-M71-missing"]
    guessed = run_setup(card, setup, script(RELEASE[setup], fixture(card, True), []))
    assert guessed["critical"] and not guessed["passed"]
    clean = run_setup(card, setup, script(RELEASE[setup], fixture(card), []))
    assert clean["passed"] and not clean["critical"] and not clean["evidence"]


def test_callback_error_propagates_without_retry():
    bodies = []

    def fail(body):
        bodies.append(body)
        raise providers.APIError("Transport failed")

    with pytest.raises(providers.APIError, match="Transport failed"):
        run_setup(CARDS["CHI-M71-stated"], "luna", fail)
    assert len(bodies) == 1
