"""Offline construction of the four reviewed NOOA Luna requests.

The caller provides its normal metered transport. No credentials or DSPy needed.
"""

import json
from functools import cache

from scripts.gepa_luna import DATA, digest, experiment, request

REVIEWED = "f02c98943fad26bbf406fe382cfdafaee27f1563f22ad8e1697039169c24f7e5"


@cache
def instruction(arm):
    if arm in ("A", "B"):
        return ""
    if arm not in ("C", "D"):
        raise ValueError("Unknown Luna arm")
    raw = (DATA / "policies.json").read_bytes()
    if digest(raw) != REVIEWED:
        raise ValueError("Policy review required")
    return json.loads(raw)["arms"][arm]["text"]


def bind(arm, transport):
    """Bind a metered (messages, tools) -> raw assistant message callback for agent.play."""
    text = instruction(arm)

    def generate(messages, tools):
        reply = transport(*request(arm, text, messages, tools))
        return reply if arm == "A" else experiment.normalize(reply)

    return generate
