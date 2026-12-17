"""Offline protocol contracts. All keys, counters and messages here are synthetic."""

import json
from importlib import import_module

import pytest

httpx = pytest.importorskip("httpx")
pytest.importorskip("google.auth.transport.requests")
api = import_module("cinnamon_bench.providers")

MESSAGES = [
    {"role": "system", "content": "Check sources."},
    {"role": "user", "content": "Can I use this stop?"},
]
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read",
            "description": "Look up a view.",
            "parameters": {
                "type": "object",
                "required": ["view"],
                "properties": {"view": {"type": "string"}},
                "additionalProperties": False,
            },
        },
    }
]
ARGS = {"view": "station"}
CALL = {
    "type": "function",
    "id": "c1",
    "function": {"name": "read", "arguments": json.dumps(ARGS)},
}
SECRET = "synthetic-test-value"
SIGNED = "synthetic-opaque-part"


@pytest.fixture(autouse=True)
def wire(monkeypatch):
    requests = []
    responses = []

    def send(request):
        requests.append(request)
        data = responses.pop(0)
        if isinstance(data, Exception):
            raise data
        if isinstance(data, httpx.Response):
            return data
        return httpx.Response(200, json=data)

    monkeypatch.setattr(api, "_VERTEX_TOKEN", {})

    class Credentials:
        def refresh(self, request):
            assert isinstance(request, api.Request)
            self.token = "vertex"

    def default(scopes):
        assert scopes == ["https://www.googleapis.com/auth/cloud-platform"]
        return Credentials(), "ignored-project"

    monkeypatch.setattr(api.google.auth, "default", default)
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "offline-example")
    monkeypatch.setattr(api, "_HAIKU_REGION", "global")
    for name, _ in api._DIRECT.values():
        monkeypatch.setenv(name, name)
    with httpx.Client(
        transport=httpx.MockTransport(send), follow_redirects=True
    ) as client:
        monkeypatch.setattr(api, "_CLIENT", client)
        yield requests, responses


def _native(key):
    model = api.MODELS[key].model_id
    if key.startswith("gemini"):
        return {
            "modelVersion": model,
            "usageMetadata": {
                "promptTokenCount": 100,
                "cachedContentTokenCount": 15,
                "candidatesTokenCount": 7,
                "thoughtsTokenCount": 3,
            },
            "candidates": [
                {
                    "finishReason": "STOP",
                    "content": {
                        "parts": [
                            {"thought": True, "text": SECRET},
                            {
                                "functionCall": {"name": "read", "args": ARGS},
                                "thoughtSignature": SIGNED,
                            },
                        ]
                    },
                }
            ],
        }
    if key == "haiku":
        return {
            "model": model,
            "usage": {
                "input_tokens": 85,
                "cache_read_input_tokens": 15,
                "output_tokens": 10,
            },
            "stop_reason": "tool_use",
            "content": [
                {"type": "thinking", "thinking": SECRET},
                {"type": "tool_use", "id": "c1", "name": "read", "input": ARGS},
            ],
        }
    if key in ("luna", "meta-ember"):
        return {
            "model": model,
            "usage": {
                "input_tokens": 100,
                "output_tokens": 10,
                "input_tokens_details": {"cached_tokens": 15},
            },
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "phase": "commentary",
                    "content": [{"type": "output_text", "text": SECRET}],
                },
                {
                    "type": "function_call",
                    "call_id": "c1",
                    "name": "read",
                    "arguments": json.dumps(ARGS),
                },
            ],
        }
    return {
        "model": model.removesuffix(":coreweave"),
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 10,
            "prompt_tokens_details": {"cached_tokens": 15},
        },
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {
                    "role": "assistant",
                    "content": None,
                    "reasoning_content": SECRET,
                    "tool_calls": [CALL],
                },
            }
        ],
    }


@pytest.mark.parametrize(
    ("key", "host", "auth"),
    [
        ("tinker-mini", "serving.thinkingmachines.dev", "TINKER_API_KEY"),
        ("tinker-small", "serving.thinkingmachines.dev", "TINKER_API_KEY"),
        ("meta-ember", "api.meta.ai", "MUSE_API_KEY"),
        ("luna", "api.openai.com", "OPENAI_API_KEY"),
        ("lightning", "router.huggingface.co", "HF_TOKEN"),
        ("gemini-31", "aiplatform.googleapis.com", "vertex"),
        ("gemini-35", "aiplatform.googleapis.com", "vertex"),
        ("haiku", "aiplatform.googleapis.com", "vertex"),
    ],
)
def test_roundtrip(key, host, auth, wire):
    requests, responses = wire
    raw = _native(key)
    responses.append(raw)
    expected = api.payload(key, MESSAGES, TOOLS)
    msg, usage = api.generate(key, MESSAGES, TOOLS)
    (request,) = requests
    assert request.url.scheme == "https" and request.url.host == host
    assert request.headers["authorization"] == f"Bearer {auth}"
    if auth == "vertex":
        assert request.url.path.startswith(
            "/v1/projects/offline-example/locations/global/publishers/"
        )
    elif key.startswith("tinker-"):
        assert request.url.path == "/prod/oai/api/v1/chat/completions"
    else:
        assert request.url.path == (
            "/v1/chat/completions" if key == "lightning" else "/v1/responses"
        )
    assert json.loads(request.content) == expected
    assert usage == {
        "input_tokens": 100,
        "output_tokens": 10,
        "cached_tokens": 15,
        "model_id": raw.get("model", raw.get("modelVersion")),
    }
    assert SECRET not in json.dumps(msg) and SIGNED not in json.dumps(msg)
    assert msg["role"] == "assistant" and msg["content"] == ""
    (call,) = msg["tool_calls"]
    assert call["function"]["name"] == "read"
    assert json.loads(call["function"]["arguments"]) == ARGS
    result = {"role": "tool", "tool_call_id": call["id"], "content": '{"open":true}'}
    follow = api.payload(key, [*MESSAGES, msg, result], TOOLS)
    assert "tools" not in api.payload(key, MESSAGES, [])
    if key.startswith("gemini"):
        assert expected["toolConfig"]["functionCallingConfig"]["mode"] == "ANY"
        assert expected["generationConfig"] == {
            "maxOutputTokens": 512,
            "temperature": 0,
            "thinkingConfig": {"thinkingLevel": "MINIMAL"},
        }
        assert request.url.path.endswith(
            f"/google/models/{raw['modelVersion']}:generateContent"
        )
        assert (
            follow["contents"][-2]["parts"] == raw["candidates"][0]["content"]["parts"]
        )
        assert follow["contents"][-1]["parts"] == [
            {"functionResponse": {"name": "read", "response": {"open": True}}}
        ]
    elif key == "haiku":
        assert expected["tool_choice"] == {"type": "any"}
        assert expected["anthropic_version"] == "vertex-2023-10-16"
        assert expected["output_config"] == {"effort": "low"}
        assert expected["max_tokens"] == 512
        assert "model" not in expected and request.url.path.endswith(
            "claude-haiku-5-5:rawPredict"
        )
        assert follow["messages"][-1]["content"] == [
            {"type": "tool_result", "tool_use_id": "c1", "content": result["content"]}
        ]
    elif key in ("luna", "meta-ember"):
        assert expected["store"] is False
        assert expected["stream"] is False and expected["max_output_tokens"] == 512
        if key == "luna":
            assert expected["prompt_cache_options"] == {"mode": "explicit"}
        assert expected["reasoning"] == {
            "effort": "none" if key == "luna" else "minimal"
        }
        assert expected["tool_choice"] == ("required" if key == "luna" else "auto")
        assert follow["input"][-2:] == [
            raw["output"][-1],
            {
                "type": "function_call_output",
                "call_id": "c1",
                "output": result["content"],
            },
        ]
    elif key.startswith("tinker-"):
        name = "Mini" if key == "tinker-mini" else "Small"
        assert (
            expected["model"]
            == f"thinkingmachines/Inkling-2-{name}:peft:262144:serving"
        )
        assert (
            expected["temperature"] == 0 and expected["reasoning_effort"] == "minimal"
        )
        assert (
            expected["max_completion_tokens"] == 512
            and expected["tool_choice"] == "auto"
        )
        assert "tool_choice" not in api.payload(key, MESSAGES, [])
        assert follow["messages"][-2:] == [msg, result]
    else:
        assert expected["model"] == api.MODELS[key].model_id
        assert expected["model"].endswith("-BF16:coreweave")
        assert expected["seed"] == 42 and expected["temperature"] == 0.01
        assert expected["max_tokens"] == 512 and expected["tool_choice"] == "auto"
        assert follow["messages"][-2:] == [msg, result]


@pytest.mark.parametrize("key", ["gemini-35", "haiku"])
def test_group_parallel_results(key, wire):
    _, responses = wire
    raw = _native(key)
    if key == "gemini-35":
        parts = raw["candidates"][0]["content"]["parts"]
        parts.append({"functionCall": {"name": "read", "id": "c2", "args": ARGS}})
    else:
        raw["content"].append(
            {"type": "tool_use", "id": "c2", "name": "read", "input": ARGS}
        )
    responses.append(raw)
    msg, _ = api.generate(key, MESSAGES, TOOLS)
    history = [
        *MESSAGES,
        msg,
        *[
            {"role": "tool", "tool_call_id": c["id"], "content": "List unavailable"}
            for c in reversed(msg["tool_calls"])
        ],
    ]
    with pytest.raises(api.APIError):
        api.payload(key, history[:-1], TOOLS)
    body = api.payload(key, history, TOOLS)
    if key == "gemini-35":
        results = body["contents"][-1]["parts"]
        assert results[1]["functionResponse"]["id"] == "c2"
    else:
        results = body["messages"][-1]["content"]
        assert results[1]["tool_use_id"] == "c2"
    assert len(results) == 2


@pytest.mark.parametrize("key", list(api.MODELS))
def test_only_complete_tool_calls_are_usable(key, wire):
    _, responses = wire
    data = _native(key)
    if key.startswith("gemini"):
        data["candidates"][0]["finishReason"] = "MAX_TOKENS"
    elif key == "haiku":
        data["stop_reason"] = "max_tokens"
    elif key in ("luna", "meta-ember"):
        data.update(
            status="incomplete", incomplete_details={"reason": "max_output_tokens"}
        )
    else:
        data["choices"][0]["finish_reason"] = "length"
    responses.append(data)
    message, usage = api.generate(key, MESSAGES, TOOLS)
    assert (
        message == {"role": "assistant", "content": ""} and usage["output_tokens"] == 10
    )


@pytest.mark.parametrize(
    "patch",
    [
        {"model": SECRET},
        {"usage": {"prompt_tokens": True, "completion_tokens": 1}},
        {"usage": {"prompt_tokens": 1, "completion_tokens": 513}},
        {
            "usage": {
                "prompt_tokens": 1,
                "completion_tokens": 1,
                "prompt_tokens_details": {"cached_tokens": 2},
            }
        },
        {"usage": None},
    ],
)
def test_identity_and_accounting_fail_closed(patch, wire):
    requests, responses = wire
    responses.append({**_native("lightning"), **patch})
    with pytest.raises(api.APIError) as exc:
        api.generate("lightning", MESSAGES, TOOLS)
    assert len(requests) == 1 and exc.value.status is None
    assert SECRET not in str(exc.value)


def test_no_echo_redirect_or_retry(wire):
    requests, responses = wire
    data = {
        "error": {
            "message": SECRET,
            "code": SECRET,
            "param": SECRET,
            "type": "invalid_request_error",
        }
    }
    responses.extend(
        [
            httpx.Response(
                307, headers={"Location": "https://example.invalid"}, json=data
            ),
            httpx.ReadTimeout(SECRET),
            httpx.Response(200, text=SECRET),
        ]
    )
    for status in (307, None, None):
        with pytest.raises(api.APIError) as exc:
            api.generate("luna", MESSAGES, TOOLS)
        assert exc.value.status == status and SECRET not in str(exc.value)
        if status:
            assert str(exc.value) == "Provider HTTP 307 invalid_request_error"
    assert len(requests) == 3


def test_fail_before_sending(monkeypatch, wire):
    requests, _ = wire
    monkeypatch.delenv("HF_TOKEN")
    for key, msgs, limit in [
        ("other", MESSAGES, 512),
        ("lightning", MESSAGES, 512),
        ("luna", MESSAGES, 2049),
        ("gemini-31", [{"role": "user", "content": "x" * 90000}], 512),
    ]:
        with pytest.raises(api.APIError):
            api.generate(key, msgs, TOOLS, limit)
    assert not requests


def test_reuse_credentials_and_expire(monkeypatch, wire):
    _, responses = wire
    times = iter([0, 2399, 2400])
    calls = []

    def credential():
        calls.append(1)
        return "vertex"

    monkeypatch.setattr(api, "monotonic", lambda: next(times))
    monkeypatch.setattr(api, "_access_token", credential)
    for key in ("haiku", "gemini-35", "gemini-31"):
        responses.append(_native(key))
        api.generate(key, MESSAGES, TOOLS)
    assert len(calls) == 2


@pytest.mark.parametrize("key", list(api.MODELS))
def test_text_only_writer_omits_tools_and_hidden_thoughts(key, wire):
    requests, responses = wire
    data = _native(key)
    if key.startswith("gemini"):
        data["candidates"][0]["content"]["parts"] = [
            {"thought": True, "text": SECRET},
            {"text": "Open."},
        ]
    elif key == "haiku":
        data["stop_reason"] = "end_turn"
        data["content"] = [
            {"type": "thinking", "thinking": SECRET},
            {"type": "text", "text": "Open."},
        ]
    elif key in ("luna", "meta-ember"):
        data["output"][-1] = {
            "type": "message",
            "phase": "final_answer",
            "content": [{"type": "output_text", "text": "Open."}],
        }
    else:
        data["choices"] = [
            {
                "finish_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": "Open.",
                    "reasoning_content": SECRET,
                },
            }
        ]
    responses.append(data)
    msg, _ = api.generate(key, MESSAGES, [])
    assert msg == {"role": "assistant", "content": "Open."}
    assert {"tools", "tool_choice", "toolConfig"}.isdisjoint(
        json.loads(requests[0].content)
    )


def test_reject_ambiguous_usage(wire):
    _, responses = wire
    data = _native("lightning")
    raw = json.dumps(data).replace(
        '"prompt_tokens": 100', '"prompt_tokens": 1, "prompt_tokens": 100'
    )
    responses.append(httpx.Response(200, text=raw))
    data["usage"]["prompt_tokens_details"] = []
    responses.append(data)
    for _ in range(2):
        with pytest.raises(api.APIError):
            api.generate("lightning", MESSAGES, TOOLS)


def test_coreweave_exact_provider_id_only_on_pinned_route(wire):
    _, responses = wire
    alias = "nvidia/nemotron-3.5-lightning"
    responses.append({**_native("lightning"), "model": alias})
    _, usage = api.generate("lightning", MESSAGES, TOOLS)
    assert usage["model_id"] == alias
    responses.append({**_native("luna"), "model": alias})
    with pytest.raises(api.APIError, match="mismatch"):
        api.generate("luna", MESSAGES, TOOLS)


@pytest.mark.parametrize(
    "project", ["", "invalid/project", "https://example.invalid", "x@host", "?query"]
)
def test_project_required_before_adc(monkeypatch, wire, project):
    requests, _ = wire
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", project)

    def unexpected_credentials():
        pytest.fail("Accessed ADC before validating the project")

    monkeypatch.setattr(api, "_access_token", unexpected_credentials)
    assert "contents" in api.payload("gemini-31", MESSAGES, TOOLS)
    with pytest.raises(api.APIError, match="GOOGLE_CLOUD_PROJECT"):
        api.generate("gemini-31", MESSAGES, TOOLS)
    assert not requests


@pytest.mark.parametrize("region", ["us", "eu"])
def test_haiku_multiregion_never_changes_gemini(monkeypatch, wire, region):
    requests, responses = wire
    monkeypatch.setattr(api, "_HAIKU_REGION", region)
    responses.append(
        httpx.Response(
            429, json={"error": {"status": "RESOURCE_EXHAUSTED", "message": SECRET}}
        )
    )
    with pytest.raises(api.APIError, match="RESOURCE_EXHAUSTED") as exc:
        api.generate("haiku", MESSAGES, TOOLS)
    assert exc.value.status == 429 and SECRET not in str(exc.value)
    (request,) = requests
    assert request.url.host == f"aiplatform.{region}.rep.googleapis.com"
    assert f"/locations/{region}/publishers/anthropic/" in request.url.path
    responses.append(_native("gemini-35"))
    api.generate("gemini-35", MESSAGES, TOOLS)
    assert requests[1].url.host == "aiplatform.googleapis.com"
    assert "/locations/global/publishers/google/" in requests[1].url.path


def test_credential_failure_sanitized(monkeypatch, wire):
    requests, _ = wire

    def fail(scopes):
        raise api.GoogleAuthError(SECRET)

    monkeypatch.setattr(api.google.auth, "default", fail)
    with pytest.raises(api.APIError, match="authentication failed") as exc:
        api.generate("haiku", MESSAGES, TOOLS)
    assert SECRET not in str(exc.value)
    assert not requests


def test_direct_haiku_pins_host_and_never_falls_back(monkeypatch, wire):
    requests, responses = wire
    monkeypatch.setattr(api, "_HAIKU_PROVIDER", "anthropic")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(api.APIError, match="Missing credential"):
        api.generate("haiku", MESSAGES, TOOLS)
    assert not requests
    monkeypatch.setenv("ANTHROPIC_API_KEY", "mock-key")
    responses.append(_native("haiku"))
    msg, usage = api.generate("haiku", MESSAGES, TOOLS)
    assert msg["tool_calls"][0]["function"]["name"] == "read"
    assert usage["input_tokens"] == 100
    (req,) = requests
    assert str(req.url) == "https://api.anthropic.com/v1/messages"
    assert req.headers["anthropic-version"] == "2023-06-01"
    assert req.headers["x-api-key"] == "mock-key"
    assert "authorization" not in req.headers
    body = json.loads(req.content)
    assert body["model"] == "claude-haiku-5-5"
    assert "anthropic_version" not in body
    assert body["tool_choice"] == {"type": "any"}
    responses.append(httpx.Response(429))
    with pytest.raises(api.APIError, match="429"):
        api.generate("haiku", MESSAGES, TOOLS)
    assert len(requests) == 2
