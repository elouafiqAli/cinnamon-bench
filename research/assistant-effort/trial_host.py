"""One fresh haiku-v3 NOOA turn, with no network or budget policy of its own."""

from copy import deepcopy
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

from cinnamon_bench import agent, experiment, local_agent, providers
from cinnamon_bench.cases import panel
from scripts.build_local import database

from pilot import read

KEY = "haiku-v3"
INSTRUCTION = (
    "Use details the user already gave, answer with the next step first, "
    "and ask only for information you still need to take that step."
)


@cache
def _sources():
    cases = panel() + read("local/cases.json")
    return {c["id"]: c for c in cases}, read("local/records.json")


def _snapshot(card):
    cases, tables = _sources()
    case = cases[card["source_case"]]
    turn = case["turns"][card["snapshot_turn"] - 1]
    if case["city"] != card["city"]:
        raise ValueError("Wrong city")
    if case["suite"] == "local":
        world = tables[case["city"]][turn["anchor_id"]]
        tool = "trip" if case["id"].endswith(("L4B", "L6B")) else "availability"
        reads = [{"tool": tool, "args": {"place_id": turn["focus"]}}]
        facts = [r for r in world[tool] if r["place_id"] == turn["focus"]]
    else:
        reads = turn["required_reads"]
        facts = [
            r
            for view in reads
            for r in turn["views"][view]
            if r["id"] in card["source_records"]
        ]
    if sorted(r["id"] for r in facts) != sorted(card["source_records"]) or not facts:
        raise ValueError("Card does not match snapshot")
    return case, turn, facts, reads


def fixture(card, revealed=False):
    """Evaluation key only. Retain all relevant candidates until identity is known."""
    case, _, facts, reads = _snapshot(card)
    key = card["evaluator_only"]
    missing = card["condition"] == "missing" and not revealed
    if missing:
        # The city prompt requires checking the offered view before asking.
        # With a selected shop the user can be asked for their limit first.
        if case["suite"] == "local":
            reads = []
        evidence = []
        reference = f"Ask for the {key['needed_detail']}."
    else:
        slot = {"M73": "day", "M61": "kiosk_near", "M13": "name"}.get(case["id"][4:])
        if slot:
            selected = [r for r in facts if r[slot] in key["user_reply_if_asked"]]
        else:
            selected = facts
        (winner,) = selected
        evidence = [winner["id"]]
        reference = key["resolution"]
    return {
        "decision": "clarify" if missing else key["resolved_action"],
        "evidence": evidence,
        "required_reads": deepcopy(reads),
        "facts": deepcopy(facts),
        "reference": reference,
    }


def run_turn(card, arm, generate, previous=(), revealed=False, *, prompt=None):
    """generate(body) returns raw Anthropic JSON. Caller meters every invocation.

    previous contains completed scored (user, reply) pairs only. The scripted
    context is always added here. No previous tool messages cross the turn.
    """
    if arm not in ("A", "B"):
        raise ValueError("Use A or B")
    prior, acknowledgment, request = card["dialogue"]
    if previous and prompt is None:
        raise ValueError("A follow-up needs a user message")
    history = [
        {"role": role, "content": text}
        for user, answer in [(prior, acknowledgment), *previous]
        for role, text in (("user", user), ("assistant", answer))
    ]

    def invoke(messages, tools):
        body = experiment.payload(KEY, history + messages, tools)
        if arm == "B":
            body["system"] += "\n" + INSTRUCTION
        raw = generate(body)
        reply = providers._assistant("haiku", raw, len(body["messages"]))
        if reply.get("tool_calls"):
            reply._native = raw["content"]
        return experiment.normalize(reply)

    case, source, _, _ = _snapshot(card)
    key = fixture(card, revealed)
    turn = {
        **source,
        "prompt": request if prompt is None else prompt,
        "expected": {k: key[k] for k in ("decision", "evidence")},
        "required_reads": key["required_reads"],
        "reference": key["reference"],
    }
    one = {**case, "turns": [turn], "interruptions": []}
    if case["suite"] == "local":
        # Populate the complete pin, never only the target rows. play() opens it
        # read-only, and the existing capability checks enforce place selection.
        pin = source["anchor_id"]
        city = case["city"]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "case.sqlite"
            database(path, {city: {pin: _sources()[1][city][pin]}})
            result = local_agent.play(one, invoke, path)
    else:
        result = agent.play(one, invoke)
    return result["turns"][0]
