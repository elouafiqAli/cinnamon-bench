"""Serve a reviewed city policy through an injected, metered Luna transport."""

import json
from functools import cache

from scripts import beyond_search as s
from scripts import beyond_verify_arm as verifier
from scripts import gepa_luna as g

REVIEWED = "3cc5150e7a5681bd72609ea4905297782ba590db4c717a818b5d382e2fafbeec"


@cache
def instruction(arm):
    if arm == "H":
        return instruction("M")
    if arm == "B":
        return ""
    if arm not in ("G", "S", "M", "V"):
        raise ValueError("Expected B, G, S, M, V or H")
    raw = (s.DATA / "policies.json").read_bytes()
    if g.digest(raw) != REVIEWED:
        raise ValueError("Changed policy file")
    return json.loads(raw)["policies"]["G" if arm == "V" else arm]["text"]


def play(case, arm, transport):
    """The callback returns a raw assistant message. Meter every call, even tool-free checks."""
    text = instruction(arm)

    def call(messages, tools):
        response = transport(messages, tools)
        return g.experiment.normalize(response) if tools else response

    if arm in ("V", "H"):
        return verifier._play(case, text, call)
    route = "B" if arm == "B" else "C"
    return g.agent.play(case, lambda m, t: call(*g.request(route, text, m, t)))
