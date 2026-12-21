"""Scripted wire tests. No transport, credentials or model calls."""

import json

import pytest

from cinnamon_bench import providers
from scripts import four_wire as wire
from scripts import luna_dialogue as dialogue

ALL = pytest.mark.parametrize("family", ["hf", "meta", "tinker"])
USAGE = {"input": 70, "output": 22, "cached": 11}
INVALID = {"role": "assistant", "content": ""}
MESSAGES = [{"role": "user", "content": "Write a policy."}]


def reply(family, *actions, text=""):
    data = {"model": "fixture"}
    if family == "meta":
        data.update(
            status="completed",
            usage={
                "input_tokens": 70,
                "output_tokens": 22,
                "input_tokens_details": {"cached_tokens": 11},
            },
            output=[
                {"type": "reasoning", "summary": ["private"]},
                {"type": "message", "content": [{"type": "output_text", "text": text}]},
            ],
        )
        for cid, name, args in actions:
            data["output"].append(
                {
                    "type": "function_call",
                    "call_id": cid,
                    "name": name,
                    "arguments": args,
                }
            )
    else:
        message = {
            "role": "assistant",
            "content": text,
            "reasoning_content": "private",
            "tool_calls": [
                {
                    "type": "function",
                    "id": cid,
                    "function": {"name": name, "arguments": args},
                }
                for cid, name, args in actions
            ],
        }
        data.update(
            usage={
                "prompt_tokens": 70,
                "completion_tokens": 22,
                "prompt_tokens_details": {"cached_tokens": 11},
            },
            choices=[
                {
                    "finish_reason": "tool_calls" if actions else "stop",
                    "message": message,
                }
            ],
        )
    return data


@ALL
def test_exact_writer_format_and_visible_text_only(family):
    body = wire.payload(family, "fixture", MESSAGES, None, 3072)
    assert "tools" not in body and "tool_choice" not in body
    assert body["model"] == "fixture" and body["stream"] is False
    if family == "meta":
        assert body["input"] == MESSAGES
        assert body["max_output_tokens"] == 3072
        assert body["reasoning"] == {"effort": "minimal"} and body["store"] is False
    elif family == "tinker":
        assert body["messages"] == MESSAGES
        assert body["max_completion_tokens"] == 3072
        assert body["reasoning_effort"] == "minimal"
    else:
        assert body["messages"] == MESSAGES
        assert body["max_tokens"] == 3072
        assert "seed" not in body and "reasoning_effort" not in body

    text = reply(family, text=" New policy. ")
    assert wire.parse(family, text, True) == ("New policy.", USAGE)
    assert wire.parse(family, text) == (INVALID, USAGE)
    for bad in (
        reply(family, ("1", "read", "{}"), text="policy"),
        reply(family, text="<think>x</think>new"),
    ):
        assert wire.parse(family, bad, True) == ("", USAGE)


@ALL
@pytest.mark.parametrize(
    "bad",
    [
        ("id1", "read", "{}"),
        (" ", "read", "{}"),
        ("id2", "read", '{"view":"search","view":"trip"}'),
        ("id2", "read", '{"x":NaN}'),
        ("id2", "read", "[]"),
        ("id2", "read", "{"),
    ],
)
def test_malformed_batch_never_executes_a_valid_subset(family, bad):
    data = reply(family, ("id1", "read", '{"view":"search"}'), bad)
    assert wire.parse(family, data) == (INVALID, USAGE)


@ALL
def test_incomplete_batch_and_impossible_usage(family):
    data = reply(
        family, ("id1", "read", '{"view":"search"}'), ("id2", "read", '{"view":"trip"}')
    )
    out, usage = wire.parse(family, data)
    assert [call["id"] for call in out["tool_calls"]] == ["id1", "id2"]
    assert usage == USAGE
    if family == "meta":
        data["output"][-1]["status"] = "incomplete"
        field = "input_tokens"
    else:
        data["choices"][0]["finish_reason"] = "length"
        field = "prompt_tokens"
    assert wire.parse(family, data) == (INVALID, USAGE)
    for bad in (True, "100", -1, 8):
        data["usage"][field] = bad
        with pytest.raises(providers.APIError):
            wire.parse(family, data)


@ALL
def test_dialogue_through_native_read_check_and_final_call(family):
    case = {
        "family": "pickup",
        "interruptions": [],
        "turns": [
            {
                "prompt": "Is pickup in stock?",
                "views": {"availability": [{"id": "a", "stock": 0}]},
                "expected": {"decision": "unavailable", "evidence": ["a"]},
                "required_reads": ["availability"],
                "reference": "never-transmit",
            }
        ],
    }
    final = {"answer": "No. This item is out of stock.", "evidence": ["a"]}
    steps = iter(
        [
            ("read", {"view": "availability"}),
            ("check", {**final, "decision": "unavailable"}),
            ("no_feasible_option", final),
        ]
    )

    def call(messages, tools):
        name, args = next(steps)
        assert name in {t["function"]["name"] for t in tools}
        body = wire.payload(family, "fixture", messages, tools, 512)
        assert body["tool_choice"] == "auto"
        assert "private" not in json.dumps(body) and "never-transmit" not in json.dumps(
            body
        )
        if name == "no_feasible_option":
            if family == "meta":
                assert body["input"][-1]["type"] == "function_call_output"
                assert body["input"][-1]["call_id"] == "id-check"
            else:
                assert body["messages"][-1]["tool_call_id"] == "id-check"
        data = reply(family, ("id-" + name, name, json.dumps(args)), text="private")
        return wire.parse(family, data)[0]

    trace = dialogue.play(case, dialogue.BASE["H"], call)
    turn = trace["turns"][0]
    assert turn["check"]["kind"] == "native"
    assert turn["decision"] == "unavailable" and turn["reads"] == ["availability"]
    assert "private" not in json.dumps(trace)


def test_limits_and_unknown_surfaces_fail_closed():
    for bad in (0, 8193, False):
        with pytest.raises(providers.APIError):
            wire.payload("hf", "fixture", MESSAGES, None, bad)
    with pytest.raises(providers.APIError):
        wire.payload(
            "hf", "fixture", [{"role": "user", "content": "a" * 90000}], None, 10
        )
    with pytest.raises(providers.APIError):
        wire.payload("other", "fixture", MESSAGES, None, 512)
    with pytest.raises(providers.APIError):
        wire.parse("meta", {"usage": {}})
