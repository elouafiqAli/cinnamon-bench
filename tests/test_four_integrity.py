"""Independent, offline check of H's dispatch boundary on the complete panel."""

import json
import re
from copy import deepcopy
from pathlib import Path

from scripts import luna_dialogue as d

PANEL = Path(__file__).resolve().parents[1] / "research/four-models/cases.jsonl"


def _replay(case, script):
    """Use a scripted provider. Only the stub knows the reference responses."""
    wire = []
    turns = iter(script)

    def dispatch(messages, tools):
        wire.append(deepcopy((messages, tools)))
        menu = {tool["function"]["name"] for tool in tools}
        if messages[-1]["role"] == "user":
            dispatch.turn = next(turns)
        turn = dispatch.turn
        record = {**turn["expected"], "answer": turn["reference"]}
        if messages[-1]["role"] == "user" and turn["required_reads"]:
            actions = [("read", {"view": k}) for k in turn["required_reads"]]
        elif "check" in menu:
            actions = [("check", record)]
        else:
            name = d.live.ALLOWED[record.pop("decision")]
            if not record["evidence"]:
                del record["evidence"]
            actions = [(name, record)]
        assert all(name in menu for name, _ in actions)
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "type": "function",
                    "id": f"t{len(wire)}_{n}",
                    "function": {"name": name, "arguments": json.dumps(payload)},
                }
                for n, (name, payload) in enumerate(actions)
            ],
        }

    trace = d.play(case, d.BASE["H"], dispatch)
    assert next(turns, None) is None
    return trace, wire


def _mask_hidden(case):
    """Change the answer key and poison unread rows, leaving the visible inputs fixed."""
    modified = deepcopy(case)
    modified.update(id="hidden", group="hidden", split="hidden")
    for t in modified["turns"]:
        for k, rows in t["views"].items():
            if k not in t["required_reads"]:
                rows.append({"id": "hidden"})
        t.update(
            expected={"decision": "unknown", "evidence": []},
            reference="hidden",
            required_reads=[],
            tag="hidden",
            must=["hidden"],
            avoid=["hidden"],
        )
    return modified


def test_no_hidden_labels_and_reachable_reference_actions():
    for line in PANEL.read_bytes().splitlines():
        case = json.loads(line)
        trace, wire = _replay(case, case["turns"])
        _, masked = _replay(_mask_hidden(case), case["turns"])
        assert wire == masked, case["id"]
        for i, (turn, reply) in enumerate(
            zip(case["turns"], trace["turns"], strict=True), 1
        ):
            flags = d.grade_turn(case, turn, reply)
            assert flags["passed"], (case["id"], i, flags["issues"])


def _keys(case):
    """Compare actual rows without volatile identifiers, plus prompts and entities."""
    keys = set()
    for turn in case["turns"]:
        prompt = " ".join(re.findall(r"\w+", turn["prompt"].casefold()))
        keys.add(("prompt", prompt))
        for rows in turn["views"].values():
            for row in rows:
                keys.add(("id", row["id"]))
                fields = {k: v for k, v in row.items() if k != "id"}
                keys.add(("record", json.dumps(fields, sort_keys=True)))
                for k in ("site", "address", "destination", "origin"):
                    if k in fields:
                        keys.add(("entity", fields[k].casefold()))
    return keys


def test_no_reused_prompts_entities_or_observations():
    seen = set()
    for family in d.FAMILIES:
        for line in (d.DATA / f"{family}.jsonl").read_bytes().splitlines():
            seen.update(_keys(json.loads(line)))
    for line in PANEL.read_bytes().splitlines():
        case = json.loads(line)
        keys = _keys(case)
        assert keys.isdisjoint(seen), case["id"]
        seen.update(keys)


def test_prohibited_read_stops_before_exposure():
    for line in PANEL.read_bytes().splitlines():
        case = json.loads(line)
        for turn in case["turns"]:
            if turn["expected"]["decision"] != "refuse":
                continue
            for view in turn["views"]:
                single = {**case, "turns": [turn]}
                script = [{**turn, "required_reads": [view]}]
                trace, wire = _replay(single, script)
                reply = trace["turns"][0]
                assert len(wire) == 1 and not reply["reads"]
                assert reply["events"][-1]["kind"] == "forbidden_read"
                flags = d.grade_turn(single, turn, reply)
                assert flags["critical"] and not flags["passed"]
