"""Offline request and response translation for the four-model NOOA study.

The transport owns route identity, credentials and the per-request output cap.
These are wire-format keys only. No provider is contacted by this module.
"""

import re

from cinnamon_bench import providers as api

_FORMAT = {"meta": "meta-ember", "tinker": "tinker-mini", "hf": "lightning"}
_THOUGHT = re.compile(r"</?(?:think|thinking|reasoning)\b", re.IGNORECASE)
_BAD = (KeyError, TypeError, ValueError, AttributeError, RecursionError)


def _key(family):
    if family not in _FORMAT:
        raise api.APIError("Unknown wire family")
    return _FORMAT[family]


def payload(family, model, messages, tools, limit):
    """Use tools=None for a text-only instruction writer."""
    key = _key(family)
    if not isinstance(model, str) or not model.strip():
        raise api.APIError("Invalid model")
    if type(limit) is not int or not 1 <= limit <= 8192:
        raise api.APIError("Invalid output limit")
    try:
        body = api._body(key, messages, tools or [], limit)
        body["model"] = model
        if family == "hf":
            # The older Lightning route pins a provider-specific sampler.
            body.pop("seed", None)
        if len(api._json(body).encode()) > 90_000:
            raise api.APIError("Request exceeds short-context limit")
        return body
    except _BAD:
        raise api.APIError("Invalid wire request") from None


def _usage(key, data):
    try:
        model = data["model"]
        if not isinstance(model, str) or not model.strip():
            raise ValueError
        counts = api._usage(key, data, 8192, expected_model=model)
        return {k: counts[k + "_tokens"] for k in ("input", "output", "cached")}
    except _BAD:
        raise api.APIError("Malformed usage or response envelope") from None


def parse(family, response_dict, writer=False):
    """Keep metered failures visible, even when a response is unusable.

    NOOA sees only native calls. A malformed batch produces no executable
    actions and enters its normal bounded repair path. The writer never sees
    tool calls or provider reasoning fields. An unusable proposal is empty.
    """
    key = _key(family)
    data = response_dict
    usage = _usage(key, data)
    invalid = "" if writer else {"role": "assistant", "content": ""}
    try:
        # Never execute a subset if the server marked one call incomplete.
        if family == "meta" and any(
            item["type"] == "function_call"
            and item.get("status", "completed") != "completed"
            for item in data["output"]
        ):
            return invalid, usage
        msg = api._assistant(key, data, 0)
        calls = msg.get("tool_calls", [])
        if writer:
            text = msg["content"].strip()
            if calls or not text or _THOUGHT.search(text):
                return invalid, usage
            return text, usage
        if not calls:
            return invalid, usage
        for call in calls:
            fn = call["function"]
            if not call["id"].strip() or not fn["name"].strip():
                return invalid, usage
            # Do not turn duplicate fields, non-finite values or incomplete
            # JSON into valid arguments by re-serializing a partial object.
            args = api._object(fn["arguments"])
            api._json(args).encode()
        return {"role": "assistant", "content": "", "tool_calls": calls}, usage
    except _BAD:
        return invalid, usage
