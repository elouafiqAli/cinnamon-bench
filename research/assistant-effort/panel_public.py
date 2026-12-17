"""Only the fields consumed by replay and the reader leave the run directory."""

import math

from scripts.extend_city import UNSAFE

from trial_host import _snapshot

TURN = {
    "prompt",
    "decision",
    "answer",
    "evidence",
    "reads",
    "events",
    "tools",
    "latency_ms",
    "passed",
    "critical",
    "requests",
    "judge",
    "judge_id",
}
EVENT = {"round", "kind", "calls", "latency_ms", "views", "repair", "commentary"}
TOOL = {"tool", "args", "result_ids", "latency_ms", "round"}
USAGE = {
    "name",
    "setup",
    "hash",
    "model",
    "status",
    "input",
    "output",
    "cache",
    "creation",
    "usd",
    "ms",
}


def _fields(obj, allowed):
    if not isinstance(obj, dict) or not obj.keys() <= allowed:
        raise ValueError("Unexpected private fields")


def _time(n):
    if type(n) not in (float, int) or not math.isfinite(n) or n < 0:
        raise ValueError("Unexpected latency")


def project(card, t, *, redact=False):
    _fields(t, TURN)
    if UNSAFE.search(t["answer"]) or len(t["answer"]) > 3500:
        raise ValueError("Screen reply")
    for e in t["events"]:
        _fields(e, EVENT)
        if any(type(e.get(k, False)) != bool for k in ("repair", "commentary")):
            raise ValueError("Unexpected provider state")
        _time(e.get("latency_ms", 0))
        if "views" in e and e["kind"] != "read":
            raise ValueError("Unexpected event views")
    for tool in t.get("tools", []):
        _fields(tool, TOOL)
        _fields(tool["args"], {"place_id", "category"})
        _time(tool["latency_ms"])
    case, source, _, _ = _snapshot(card)
    if case["suite"] == "local":
        seen = {r for tool in t["tools"] for r in tool["result_ids"]}
    else:
        if "tools" in t:
            raise ValueError("Unexpected city tool payload")
        seen = {r["id"] for v in t["reads"] for r in source["views"][v]}
    # Preserve distinct malformed citations without exposing arbitrary strings.
    refs = [
        r if r in seen else f"unverified-{i}" for i, r in enumerate(t["evidence"], 1)
    ]
    if not redact and t["evidence"] != refs:
        raise ValueError("Nonpublic citation")
    return {**t, "evidence": refs}
