"""Synchronous, one-attempt native function calling for the Cinnamon Bench panel.

The agent owns all scheduling and recovery. Opaque Gemini signatures stay on the
in-memory assistant object, outside its serializable mapping.
"""

import json
import os
import re
from dataclasses import dataclass
from threading import Lock
from time import monotonic

import google.auth
import httpx
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request


@dataclass(frozen=True)
class Model:
    name: str
    provider: str
    model_id: str
    input_rate: float
    output_rate: float
    cached_rate: float


# Standard on-demand USD per million tokens, short context only.
MODELS = {
    "tinker-mini": Model(
        "Inkling 2 Mini",
        "Tinker",
        "thinkingmachines/Inkling-2-Mini:peft:262144:serving",
        0.15,
        0.50,
        0.015,
    ),
    "tinker-small": Model(
        "Inkling 2 Small",
        "Tinker",
        "thinkingmachines/Inkling-2-Small:peft:262144:serving",
        0.30,
        1.00,
        0.03,
    ),
    "meta-ember": Model("Muse Ember 1.1", "Meta", "muse-ember-1.1", 0.07, 0.35, 0.002),
    "gemini-31": Model(
        "Gemini 3.1 Flash-Lite", "Vertex AI", "gemini-3.1-flash-lite", 0.25, 1.50, 0.025
    ),
    "gemini-35": Model(
        "Gemini 3.5 Flash-Lite", "Vertex AI", "gemini-3.5-flash-lite", 0.30, 2.50, 0.03
    ),
    "haiku": Model(
        "Claude Haiku 5.5", "Vertex AI", "claude-haiku-5-5", 0.10, 0.50, 0.01
    ),
    "luna": Model("GPT-6 Luna", "OpenAI", "gpt-6-luna", 0.10, 0.50, 0.01),
    "lightning": Model(
        "Nemotron 3.5 Lightning 30B A3B",
        "HF / CoreWeave",
        "nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16:coreweave",
        0.05,
        0.16,
        0.01,
    ),
}

# Select a single transport before starting a run. Never retry on a different host.
_HAIKU_PROVIDER = os.getenv(
    "CINNAMON_HAIKU_PROVIDER", os.getenv("COMMUTER_HAIKU_PROVIDER", "vertex")
)
if _HAIKU_PROVIDER not in {"anthropic", "vertex"}:
    raise ValueError("Unsupported Haiku provider")
# Vertex US and EU multi-region endpoints have a 10% premium. Set the region
# once per process, before importing this module.
_HAIKU_REGION = os.getenv(
    "CINNAMON_HAIKU_REGION", os.getenv("COMMUTER_HAIKU_REGION", "global")
)
if _HAIKU_REGION not in {"us", "eu", "global"}:
    raise ValueError("Unsupported Vertex region")
if _HAIKU_PROVIDER == "anthropic":
    if _HAIKU_REGION != "global":
        raise ValueError("Vertex regions cannot be set on the direct route")
    MODELS["haiku"] = Model(
        "Claude Haiku 5.5", "Anthropic", "claude-haiku-5-5", 0.10, 0.50, 0.01
    )
elif _HAIKU_REGION != "global":
    MODELS["haiku"] = Model(
        "Claude Haiku 5.5",
        f"Vertex AI ({_HAIKU_REGION.upper()})",
        "claude-haiku-5-5",
        0.11,
        0.55,
        0.011,
    )
_TINKER = (
    "TINKER_API_KEY",
    "https://serving.thinkingmachines.dev/prod/oai/api/v1/chat/completions",
)
_DIRECT = {
    "tinker-mini": _TINKER,
    "tinker-small": _TINKER,
    "meta-ember": ("MUSE_API_KEY", "https://api.meta.ai/v1/responses"),
    "luna": ("OPENAI_API_KEY", "https://api.openai.com/v1/responses"),
    "lightning": ("HF_TOKEN", "https://router.huggingface.co/v1/chat/completions"),
}
_RESPONSES = {"luna", "meta-ember"}
_GEMINI = {"gemini-31", "gemini-35"}


class APIError(RuntimeError):
    """Sanitized error. Even a failed request may be billable."""

    def __init__(self, reason: str, status: int | None = None):
        super().__init__(reason)
        self.status = status


class _Assistant(dict):
    _parts: list[dict] | None = None


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _unique_fields(pairs):
    # Preserve raw Chat argument strings for the agent. At the wire level a
    # duplicate can silently replace a billed counter or a native tool input.
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def _object(text):
    obj = json.loads(text, object_pairs_hook=_unique_fields)
    if not isinstance(obj, dict):
        raise TypeError
    return obj


def _response_items(messages):
    for m in messages:
        if m["role"] == "tool":
            yield {
                "type": "function_call_output",
                "call_id": m["tool_call_id"],
                "output": m["content"],
            }
            continue
        if m.get("content"):
            yield {"role": m["role"], "content": m["content"]}
        for c in m.get("tool_calls", ()):
            fn = c["function"]
            yield {
                "type": "function_call",
                "call_id": c["id"],
                "name": fn["name"],
                "arguments": fn["arguments"],
            }


def _vertex_history(messages, gemini):
    """Group parallel tool results as one user turn in their original order."""
    history = []
    pending = {}
    for m in messages:
        role = m["role"]
        if role == "system":
            continue
        if role == "tool":
            call_id = m["tool_call_id"]
            parts, index, native = pending.pop(call_id)
            if gemini:
                try:
                    result = _object(m["content"])
                except (ValueError, TypeError):
                    result = {"result": m["content"]}
                response = {"name": native["name"], "response": result}
                if "id" in native:
                    response["id"] = native["id"]
                parts[index] = {"functionResponse": response}
            else:
                parts[index] = {
                    "type": "tool_result",
                    "tool_use_id": call_id,
                    "content": m["content"],
                }
            continue
        if pending:
            raise ValueError
        text = m.get("content")
        calls = m.get("tool_calls", ())
        if gemini:
            parts = getattr(m, "_parts", None)
            if parts is None:
                parts = [{"text": text}] if text else []
                for c in calls:
                    fn = c["function"]
                    parts.append(
                        {
                            "functionCall": {
                                "name": fn["name"],
                                "args": _object(fn["arguments"]),
                            }
                        }
                    )
            functions = [p["functionCall"] for p in parts if "functionCall" in p]
            history.append(
                {"role": "model" if role == "assistant" else "user", "parts": parts}
            )
        else:
            parts = [{"type": "text", "text": text}] if text else []
            for c in calls:
                fn = c["function"]
                parts.append(
                    {
                        "type": "tool_use",
                        "id": c["id"],
                        "name": fn["name"],
                        "input": _object(fn["arguments"]),
                    }
                )
            history.append({"role": role, "content": parts})
            functions = calls
        if calls:
            results = [None] * len(calls)
            history.append({"role": "user", "parts" if gemini else "content": results})
            pending = {
                c["id"]: (results, i, f)
                for i, (c, f) in enumerate(zip(calls, functions, strict=True))
            }
            if len(pending) != len(calls):
                raise ValueError
    if pending:
        raise ValueError
    return history


def _body(key, messages, tools, limit):
    model = MODELS[key].model_id
    functions = [t["function"] for t in tools]
    if key in _RESPONSES:
        body = {
            "model": model,
            "input": list(_response_items(messages)),
            "max_output_tokens": limit,
            "store": False,
            "stream": False,
            "reasoning": {"effort": "none" if key == "luna" else "minimal"},
        }
        if key == "luna":
            # No explicit cache breakpoints in these short conversations.
            body["prompt_cache_options"] = {"mode": "explicit"}
        if tools:
            body.update(
                tools=[{"type": "function", **f} for f in functions],
                # Meta rejects forced function selection, including "required".
                tool_choice="required" if key == "luna" else "auto",
            )
        return body
    system = "\n".join(m["content"] for m in messages if m["role"] == "system")
    if key in _GEMINI:
        body = {
            "contents": _vertex_history(messages, True),
            "generationConfig": {
                "maxOutputTokens": limit,
                "temperature": 0,
                "thinkingConfig": {"thinkingLevel": "MINIMAL"},
            },
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        if tools:
            body["toolConfig"] = {"functionCallingConfig": {"mode": "ANY"}}
            body["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": f["name"],
                            "description": f.get("description", ""),
                            "parametersJsonSchema": f["parameters"],
                        }
                        for f in functions
                    ]
                }
            ]
        return body
    if key == "haiku":
        body = {
            **(
                {"model": model}
                if _HAIKU_PROVIDER == "anthropic"
                else {"anthropic_version": "vertex-2023-10-16"}
            ),
            "messages": _vertex_history(messages, False),
            "max_tokens": limit,
            "output_config": {"effort": "low"},
        }
        if system:
            body["system"] = system
        if tools:
            body["tool_choice"] = {"type": "any"}
            body["tools"] = [
                {
                    "name": f["name"],
                    "description": f.get("description", ""),
                    "input_schema": f["parameters"],
                }
                for f in functions
            ]
        return body
    body = {"model": model, "messages": messages, "stream": False}
    if key == "lightning":
        body.update(max_tokens=limit, temperature=0.01, seed=42)
    else:
        body.update(
            max_completion_tokens=limit, temperature=0, reasoning_effort="minimal"
        )
    if tools:
        # Requiring tools can turn a missing Inkling call into HTTP 422.
        body.update(tools=tools, tool_choice="auto")
    return body


def payload(key, messages, tools, max_tokens=512) -> dict:
    """Build the exact JSON request without consulting any credentials."""
    if type(max_tokens) is not int or not 1 <= max_tokens <= 2048:
        raise APIError("Invalid output limit")
    try:
        body = _body(key, messages, tools, max_tokens)
        if len(_json(body).encode()) > 90_000:
            raise APIError("Request exceeds short-context limit")
        return body
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        raise APIError("Invalid model or request") from None


def _count(n):
    if type(n) is not int or n < 0:
        raise APIError("Invalid usage")
    return n


def validate_model(key, model):
    expected = MODELS[key].model_id
    if model != expected and not (
        # HF Router can echo the public HF identifier or the CoreWeave
        # providerId from this model's inferenceProviderMapping.
        key == "lightning"
        and model
        in (expected.removesuffix(":coreweave"), "nvidia/nemotron-3.5-lightning")
    ):
        raise APIError("Response model mismatch")


def _usage(key, data, limit, *, expected_model=None):
    model = data.get("modelVersion" if key in _GEMINI else "model")
    if expected_model is None:
        validate_model(key, model)
    elif expected_model != model:
        raise APIError("Response model mismatch")
    write = 0
    if key in _GEMINI:
        u = data["usageMetadata"]
        inp = _count(u["promptTokenCount"])
        out = _count(u.get("candidatesTokenCount", 0)) + _count(
            u.get("thoughtsTokenCount", 0)
        )
        cached = _count(u.get("cachedContentTokenCount", 0))
    elif key == "haiku":
        u = data["usage"]
        cached = _count(u.get("cache_read_input_tokens", 0))
        write = _count(u.get("cache_creation_input_tokens", 0))
        inp = _count(u["input_tokens"]) + cached + write
        out = _count(u["output_tokens"])
    else:
        u = data["usage"]
        ik, ok = (
            ("input_tokens", "output_tokens")
            if key in _RESPONSES
            else ("prompt_tokens", "completion_tokens")
        )
        inp, out = _count(u[ik]), _count(u[ok])
        details = u.get(ik + "_details")
        if details is None:
            details = {}
        cached = _count(details.get("cached_tokens", 0))
        write = _count(details.get("cache_write_tokens", 0))
    if not 0 < inp <= 100_000 or not 0 < out <= limit or cached + write > inp:
        raise APIError("Inconsistent usage")
    usage = {
        "input_tokens": inp,
        "output_tokens": out,
        "cached_tokens": cached,
        "model_id": model,
    }
    if write:
        usage["cache_write_tokens"] = write
    return usage


def _call(cid, name, args):
    if not all(isinstance(v, str) and v for v in (cid, name)) or not isinstance(
        args, str
    ):
        raise ValueError
    return {
        "type": "function",
        "id": cid,
        "function": {"name": name, "arguments": args},
    }


def _assistant(key, data, index):
    msg = _Assistant(role="assistant", content="")
    calls = []
    if key in _RESPONSES:
        if (
            data["status"] == "incomplete"
            and data["incomplete_details"]["reason"] == "max_output_tokens"
        ):
            return msg
        if data["status"] != "completed":
            raise ValueError
        for item in data["output"]:
            if item.get("status", "completed") != "completed":
                continue
            if item["type"] == "function_call":
                calls.append(_call(item["call_id"], item["name"], item["arguments"]))
            elif (
                item["type"] == "message"
                and item.get("role", "assistant") == "assistant"
                and item.get("phase") in (None, "final_answer")
            ):
                msg["content"] += "".join(
                    p["text"] for p in item["content"] if p["type"] == "output_text"
                )
    elif key in _GEMINI:
        (candidate,) = data["candidates"]
        if candidate["finishReason"] in (
            "MAX_TOKENS",
            "MALFORMED_FUNCTION_CALL",
            "UNEXPECTED_TOOL_CALL",
        ):
            return msg
        if candidate["finishReason"] != "STOP":
            raise ValueError
        msg._parts = candidate["content"]["parts"]
        for p in msg._parts:
            if "functionCall" in p:
                f = p["functionCall"]
                calls.append(
                    _call(
                        f.get("id") or f"gemini_{index}_{len(calls)}",
                        f["name"],
                        _json(f.get("args", {})),
                    )
                )
            elif not p.get("thought"):
                msg["content"] += p.get("text", "")
    elif key == "haiku":
        if data["stop_reason"] == "max_tokens":
            return msg
        if data["stop_reason"] not in ("end_turn", "tool_use", "stop_sequence"):
            raise ValueError
        for p in data["content"]:
            if p["type"] == "text":
                msg["content"] += p["text"]
            elif p["type"] == "tool_use":
                calls.append(_call(p["id"], p["name"], _json(p["input"])))
    else:
        (choice,) = data["choices"]
        if choice["finish_reason"] == "length":
            return msg
        m = choice["message"]
        if (
            choice["finish_reason"] not in ("stop", "tool_calls")
            or m["role"] != "assistant"
        ):
            raise ValueError
        msg["content"] = m["content"] if m.get("content") is not None else ""
        if not isinstance(msg["content"], str):
            raise ValueError
        for c in m.get("tool_calls") or ():
            if c["type"] != "function":
                raise ValueError
            calls.append(
                _call(c["id"], c["function"]["name"], c["function"]["arguments"])
            )
    if calls:
        if len({c["id"] for c in calls}) != len(calls):
            raise ValueError
        msg["tool_calls"] = calls
    return msg


_CLIENT = httpx.Client(timeout=httpx.Timeout(60, connect=10), follow_redirects=False)
_TOKEN_LOCK = Lock()
_VERTEX_TOKEN: dict[str, tuple[float, str]] = {}


def _access_token():
    credentials, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    credentials.refresh(Request())
    return credentials.token


def _vertex_token(project):
    with _TOKEN_LOCK:
        expires, token = _VERTEX_TOKEN.get(project, (0, ""))
        now = monotonic()
        if now >= expires:
            token = _access_token()
            if token:
                _VERTEX_TOKEN[project] = (now + 2400, token)
        return token


def _route(key):
    if key == "haiku" and _HAIKU_PROVIDER == "anthropic":
        url = "https://api.anthropic.com/v1/messages"
        token = os.getenv("ANTHROPIC_API_KEY")
    elif key in _DIRECT:
        env, url = _DIRECT[key]
        token = os.environ.get(env)
    else:
        project = os.environ.get("GOOGLE_CLOUD_PROJECT", "")
        if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project):
            raise APIError("Missing or invalid GOOGLE_CLOUD_PROJECT ID")
        model = MODELS[key].model_id
        region = _HAIKU_REGION if key == "haiku" else "global"
        host = (
            "aiplatform.googleapis.com"
            if region == "global"
            else f"aiplatform.{region}.rep.googleapis.com"
        )
        target = (
            f"google/models/{model}:generateContent"
            if key in _GEMINI
            else f"anthropic/models/{model}:rawPredict"
        )
        url = f"https://{host}/v1/projects/{project}/locations/{region}/publishers/{target}"
        try:
            token = _vertex_token(project)
        except (ValueError, GoogleAuthError, OSError):
            raise APIError("Vertex authentication failed") from None
    if not token or not token.strip():
        raise APIError("Missing credential")
    return url, token.strip()


# Never surface arbitrary provider text, including seemingly benign codes and
# parameter names. A proxy can echo arbitrary prompt fields or credentials.
_ERROR_CODES = frozenset(
    [
        "INVALID_ARGUMENT",
        "NOT_FOUND",
        "UNAUTHENTICATED",
        "PERMISSION_DENIED",
        "RESOURCE_EXHAUSTED",
        "FAILED_PRECONDITION",
        "INTERNAL",
        "UNAVAILABLE",
        "DEADLINE_EXCEEDED",
        "invalid_request_error",
        "invalid_api_key",
        "invalid_value",
        "unsupported_parameter",
        "unsupported_value",
        "unknown_parameter",
        "invalid_function_parameters",
        "invalid_tool_choice",
        "model_not_found",
        "permission_denied",
        "insufficient_quota",
        "rate_limit_exceeded",
        "rate_limit_error",
        "billing_error",
        "insufficient_credits",
        "not_found_error",
        "authentication_error",
        "permission_error",
        "api_error",
        "overloaded_error",
    ]
)
_ERROR_PARAMS = frozenset(
    [
        "model",
        "tools",
        "tool_choice",
        "reasoning",
        "reasoning_effort",
        "reasoning.effort",
        "input",
        "messages",
        "max_tokens",
        "max_completion_tokens",
        "max_output_tokens",
        "thinking",
        "output_config",
        "prompt_cache_options",
        "prompt_cache_options.mode",
        "temperature",
        "seed",
        "store",
        "stream",
    ]
)


def _http_error(response):
    status = response.status_code
    reason = f"Provider HTTP {status}"
    try:
        err = response.json().get("error")
        if isinstance(err, dict):
            for field in ("status", "code", "type"):
                code = err.get(field)
                if isinstance(code, str) and code in _ERROR_CODES:
                    reason += f" {code}"
                    break
            param = err.get("param")
            if isinstance(param, str) and param in _ERROR_PARAMS:
                reason += f" ({param})"
    except (ValueError, TypeError, AttributeError, RecursionError):
        pass
    return APIError(reason, status)


def generate(key, messages, tools, max_tokens=512) -> tuple[dict, dict]:
    """Send once. Return normalized assistant state and measured, inclusive usage."""
    body = payload(key, messages, tools, max_tokens)
    url, token = _route(key)
    try:
        response = _CLIENT.post(
            url,
            json=body,
            headers={"x-api-key": token, "anthropic-version": "2023-06-01"}
            if key == "haiku" and _HAIKU_PROVIDER == "anthropic"
            else {"Authorization": f"Bearer {token}"},
            follow_redirects=False,
        )
    except (httpx.HTTPError, ValueError, OSError):
        raise APIError("Provider transport failed") from None
    if response.status_code != 200:
        raise _http_error(response)
    try:
        data = response.json(object_pairs_hook=_unique_fields)
        usage = _usage(key, data, max_tokens)
        return _assistant(key, data, len(messages)), usage
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
        raise APIError("Malformed provider response or usage") from None
