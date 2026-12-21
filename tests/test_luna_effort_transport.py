"""Offline Luna wire contracts, including the independent verifier."""

import json

import httpx
import pytest

from cinnamon_bench import agent
from cinnamon_bench import providers as api
from scripts import beyond_port as port
from scripts import luna_effort_transport as transport


@pytest.fixture
def wire(monkeypatch):
    requests, responses = [], []

    def send(request):
        assert str(request.url) == "https://api.openai.com/v1/responses"
        assert request.headers["Authorization"] == "Bearer mock"
        requests.append(json.loads(request.content))
        return responses.pop(0)

    monkeypatch.setenv("OPENAI_API_KEY", "mock")
    with httpx.Client(
        transport=httpx.MockTransport(send), follow_redirects=True
    ) as client:
        monkeypatch.setattr(api, "_CLIENT", client)
        yield requests, responses


def response(*output):
    return httpx.Response(
        200,
        json={
            "model": "gpt-6-luna",
            "usage": {"input_tokens": 100, "output_tokens": 512},
            "status": "completed",
            "output": output,
        },
    )


def action(name, **args):
    return {
        "type": "function_call",
        "call_id": name,
        "name": name,
        "arguments": json.dumps(args),
    }


@pytest.mark.parametrize("effort", ["low", "off"])
def test_policy_loop_and_independent_verifier(wire, effort):
    requests, responses = wire
    turn = {
        "prompt": "How far is the library?",
        "views": {"trip": [{"id": "distance", "meters": 200}]},
        "required_reads": ["trip"],
        "expected": {"decision": "recommend", "evidence": ["distance"]},
    }
    case = {"family": "lookup", "interruptions": [], "turns": [turn, turn]}
    secret = {"type": "reasoning", "encrypted_content": "opaque-marker"}
    read = action("read", view="trip")
    for _ in case["turns"]:
        responses.extend(
            [
                response(secret, read),
                response(
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": "200 m"}],
                    }
                ),
                response(action("give_result", answer="200 m.", evidence=["distance"])),
            ]
        )

    def call(messages, tools):
        msg, usage = transport.generate(effort, messages, tools)
        body = requests[-1]
        if effort == "off":
            assert body == api.payload("luna", messages, tools)
        else:
            assert body["include"] == ["reasoning.encrypted_content"]
            assert body["reasoning"] == {"effort": "low"}
        assert body["max_output_tokens"] == usage["output_tokens"] == 512
        assert "opaque-marker" not in json.dumps([msg, usage])
        if tools:
            assert msg["tool_calls"][0]["function"]["name"] in ("read", "give_result")
        return msg

    trace = port.play(case, "H", call)
    assert trace["passed"] and trace["audit_count"] == 2
    assert "opaque-marker" not in json.dumps(trace)
    assert len(requests) == 6
    for i in (0, 3):
        first, audit, final = requests[i : i + 3]
        assert first["input"][0]["content"].endswith(port.instruction("H"))
        assert "tools" not in audit and "tool_choice" not in audit
        assert "opaque-marker" not in json.dumps([first, audit])
        assert final["input"].count(read) == 1
        index = final["input"].index(read)
        assert final["input"][index + 1]["type"] == "function_call_output"
        assert (final["input"][index - 1] == secret) == (effort == "low")


def test_limits_include_native_output(wire):
    requests, responses = wire
    responses.append(
        response(
            {"type": "reasoning", "encrypted_content": "é" * 45_000},
            action("read", view="trip"),
        )
    )
    msg, _ = transport.generate("low", [], agent._tools({"trip"}))
    with pytest.raises(api.APIError, match="short-context"):
        transport.generate("low", [msg], agent._tools({"trip"}))
    with pytest.raises(ValueError):
        transport.generate("high", [], [])
    assert len(requests) == 1


@pytest.mark.parametrize(
    "usage",
    [
        "{}",
        '{"input_tokens":1,"output_tokens":true}',
        '{"input_tokens":1,"output_tokens":513}',
        '{"input_tokens":1,"output_tokens":1,"output_tokens":2}',
        '{"input_tokens":1,"output_tokens":1,"input_tokens_details":{"cached_tokens":2}}',
    ],
)
def test_invalid_usage(wire, usage):
    _, responses = wire
    data = (
        '{"model":"gpt-6-luna","status":"completed","output":[],"usage":' + usage + "}"
    )
    responses.append(httpx.Response(200, text=data))
    with pytest.raises(api.APIError, match="usage"):
        transport.generate("low", [], [])


@pytest.mark.parametrize("status", [307, 429, 503])
def test_single_attempt_preserves_status(wire, status):
    requests, responses = wire
    responses.append(
        httpx.Response(
            status, headers={"Location": "https://other.invalid"}, text="secret"
        )
    )
    with pytest.raises(api.APIError) as exc:
        transport.generate("off", [], [])
    assert exc.value.status == status and "secret" not in str(exc.value)
    assert len(requests) == 1
