"""One Luna request after beyond_port has already applied the policy."""

import httpx

from cinnamon_bench import experiment
from cinnamon_bench import providers as api


def payload(effort, messages, tools):
    """Keep the port's exact instructions and tool list, including empty lists."""
    if effort not in ("off", "low"):
        raise ValueError("Expected off or low")
    route = experiment.ROUTES[f"luna-{effort}"]
    body = api.payload("luna", messages, tools, route.limit)
    if effort == "low":
        body["reasoning"] = {"effort": route.effort}
        body["include"] = ["reasoning.encrypted_content"]
        body["input"] = [
            item
            for m in messages
            for item in (getattr(m, "_native", None) or api._response_items([m]))
        ]
        if len(api._json(body).encode()) > 90_000:
            raise api.APIError("Request exceeds short-context limit")
    return body


def generate(effort, messages, tools):
    """Return the raw action for beyond_port to normalize, plus inclusive usage."""
    body = payload(effort, messages, tools)
    url, headers = experiment.endpoint(f"luna-{effort}")
    try:
        response = api._CLIENT.post(
            url, json=body, headers=headers, follow_redirects=False
        )
    except (httpx.HTTPError, ValueError, OSError):
        raise api.APIError("Provider transport failed") from None
    if response.status_code != 200:
        raise api._http_error(response)
    try:
        data = response.json(object_pairs_hook=api._unique_fields)
        usage = api._usage("luna", data, body["max_output_tokens"])
        msg = api._assistant("luna", data, len(messages))
        if effort == "low" and msg.get("tool_calls"):
            # Carry provider state through the current loop, outside serialized traces.
            msg._native = data["output"]
        return msg, usage
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
        raise api.APIError("Malformed provider response or usage") from None
