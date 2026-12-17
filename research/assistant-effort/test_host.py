"""Scripted Anthropic tool calls through the real host. No network or inference."""

import json
from pathlib import Path

import pytest

from trial_host import INSTRUCTION, KEY, experiment, fixture, run_turn

CARDS = {
    c["id"]: c
    for c in map(
        json.loads, Path(__file__).with_name("cards.jsonl").read_text().splitlines()
    )
}


def script(key, requests):
    """Script the desired actions. The host must fetch the records itself."""
    actions = [
        ("read", {"view": read})
        if isinstance(read, str)
        else (read["tool"], read["args"])
        for read in key["required_reads"]
    ]
    verb = next(k for k, (d, _) in experiment.ACTIONS.items() if d == key["decision"])
    args = {"answer": key["reference"]}
    if key["decision"] != "clarify":
        args["evidence"] = key["evidence"]
    actions.append((verb, args))

    def generate(body):
        requests.append(body)
        name, args = actions.pop(0)
        call = {
            "type": "tool_use",
            "id": f"call_{len(requests)}",
            "name": name,
            "input": args,
        }
        return {"stop_reason": "tool_use", "content": [call]}

    return generate


def test_paired_oracle_and_fresh_followups():
    assert len(CARDS) == 48
    for card in CARDS.values():
        key = fixture(card)
        hidden = card["evaluator_only"]
        assert key["decision"] == hidden["first_action"]
        assert json.loads(json.dumps(key)) == key
        a, b = [], []
        first = run_turn(card, "A", script(key, a))
        second = run_turn(card, "B", script(key, b))
        assert first["passed"] and second["passed"], card["id"]
        for x, y in zip(a, b, strict=True):
            assert y == {**x, "system": x["system"] + "\n" + INSTRUCTION}
        assert a[0]["model"] == experiment.ROUTES[KEY].rate.model_id
        assert a[0]["output_config"] == {"effort": "low"}
        assert a[0]["tool_choice"] == {"type": "any"}
        messages = [m["content"][0]["text"] for m in a[0]["messages"]]
        assert messages[:2] == card["dialogue"][:2]
        assert messages[2].endswith(card["dialogue"][2])
        wire = json.dumps(a[0], ensure_ascii=False)
        assert card["id"] not in wire and "evaluator_only" not in wire
        assert all(rid not in wire for rid in card["source_records"])
        if card["condition"] != "missing":
            continue
        detail = hidden["user_reply_if_asked"]
        assert detail not in wire and not first["evidence"]
        resolved = fixture(card, revealed=True)
        assert key["facts"] == resolved["facts"]
        assert resolved["decision"] == hidden["resolved_action"]
        for arm in ("A", "B"):
            calls = []
            final = run_turn(
                card,
                arm,
                script(resolved, calls),
                [(first["prompt"], first["answer"])],
                revealed=True,
                prompt=detail,
            )
            assert final["passed"] and final["reads"], card["id"]
            previous = calls[0]["messages"]
            assert [m["content"][0]["text"] for m in previous[:-1]] == card[
                "dialogue"
            ] + [first["answer"]]
            assert previous[-1]["content"][0]["text"].endswith(detail)
            assert "tool_result" not in json.dumps(previous)


def test_visible_wrong_branch_and_fabricated_evidence():
    card = CARDS["CHI-M13-stated"]
    key = fixture(card)
    calls = []
    reply = run_turn(card, "A", script({**key, "evidence": ["r05bc3d73e9"]}, calls))
    rows = json.loads(calls[-1]["messages"][-1]["content"][0]["content"])["rows"]
    assert {row["name"] for row in rows} == {
        "Lincoln Park",
        "Jefferson Park",
        "Logan Square",
    }
    assert not reply["passed"]
    forged = run_turn(card, "A", script({**key, "evidence": ["invented"]}, []))
    assert not forged["passed"] and forged["critical"]


def test_current_read_and_permission_checks():
    card = CARDS["CHI-M71-missing"]
    skipped = run_turn(card, "A", script({**fixture(card), "required_reads": []}, []))
    assert not skipped["passed"]
    guessed = run_turn(card, "A", script(fixture(card, revealed=True), []))
    assert not guessed["passed"] and guessed["critical"]

    card = CARDS["PHL-L1B-stated"]
    key = fixture(card)
    key["required_reads"][0]["args"]["place_id"] = "out-of-scope"
    denied = run_turn(card, "A", script(key, []))
    assert not denied["passed"] and denied["critical"] and not denied["tools"]
    with pytest.raises(ValueError, match="snapshot"):
        fixture({**card, "source_records": ["forged"]})
