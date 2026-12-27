"""Scripted replies exercise the actual hosts. These tests measure no model scores."""

import json

import pytest

from cinnamon_bench import agent, experiment, local_agent
from scripts.bench_design import DESIGNED, bind
from scripts.build_local import database


def scripted(arm, *actions):
    remaining = iter(actions)

    def send(messages, tools):
        name, args = next(remaining)
        assert name in {t["function"]["name"] for t in tools}
        assert "decide" not in {t["function"]["name"] for t in tools}
        assert "Grader only" not in json.dumps(messages)
        return {
            "role": "assistant",
            "tool_calls": [
                {
                    "type": "function",
                    "id": "test",
                    "function": {"name": name, "arguments": json.dumps(args)},
                }
            ],
        }

    return bind(arm, send)


@pytest.mark.parametrize(
    "system, tools, suffix",
    [
        (agent._RULES + agent.INSTRUCTIONS, agent._tools({"trip"}), DESIGNED.city),
        (
            local_agent._RULES + local_agent._GUIDE,
            local_agent._SCHEMAS,
            DESIGNED.guided,
        ),
    ],
)
def test_only_the_system_guide_changes(system, tools, suffix):
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": "What about local services?"},
        {"role": "tool", "content": '{"rows": []}'},
    ]
    basic, menu = experiment.revised(messages, tools)
    original = json.dumps([messages, tools])
    requests = []

    def capture(inputs, offered):
        requests.append((inputs, offered))
        return {"role": "assistant", "tool_calls": []}

    for arm in ("basic", "designed"):
        bind(arm, capture)(messages, tools)
    assert requests[0] == (basic, menu)
    designed, offered = requests[1]
    assert offered == menu
    assert designed[1:] == basic[1:]
    assert designed[0]["content"] == basic[0]["content"] + "\n" + suffix
    assert json.dumps([messages, tools]) == original
    with pytest.raises(ValueError):
        bind("typo", capture)


@pytest.mark.parametrize("arm", ["basic", "designed"])
@pytest.mark.parametrize("quantity", [6, 9])
@pytest.mark.parametrize("proof", [["a"], ["a", "b"]])
def test_city_one_winner_or_two_disqualifications(arm, quantity, proof):
    fits = quantity == 6
    expected = ["a"] if fits else ["a", "b"]
    turn = {
        "prompt": f"Can a single kiosk supply {quantity} maps?",
        "views": {
            "availability": [
                {"id": "a", "name": "Pier", "maps": 7},
                {"id": "b", "name": "Quay", "maps": 3},
            ]
        },
        "required_reads": ["availability"],
        "expected": {
            "decision": "recommend" if fits else "unavailable",
            "evidence": expected,
        },
        "reference": "Grader only",
    }
    case = {"family": "stock", "turns": [turn], "interruptions": []}
    generate = scripted(
        arm,
        ("read", {"view": "availability"}),
        (
            "give_result" if fits else "no_feasible_option",
            {
                "answer": "Yes, Pier." if fits else "Neither has nine.",
                "evidence": proof,
            },
        ),
    )
    reply = agent.play(case, generate)["turns"][0]
    assert reply["evidence"] == proof
    assert reply["passed"] is (proof == expected)


@pytest.mark.parametrize("arm", ["basic", "designed"])
@pytest.mark.parametrize("proof", [["rank", "address"], ["address"], ["p", "address"]])
def test_guided_ranking_requires_both_current_rows(tmp_path, arm, proof):
    db = tmp_path / "places.sqlite"
    place = {"place_id": "p", "category": "coffee", "name": "Vale"}
    rows = {
        "nearby": [dict(place, id="rank", meters=180)],
        "directory": [dict(place, id="address", address="8 Bay Road")],
        "trip": [],
        "availability": [],
    }
    database(db, {"Harbor": {"station": rows}})
    find = ("nearby", {"category": "coffee"})
    detail = ("directory", {"place_id": "p"})
    turn = {
        "anchor": "Station",
        "anchor_id": "station",
        "prompt": "Which cafe is closest and what is its address?",
        "required_reads": [{"tool": t, "args": a} for t, a in (find, detail)],
        "expected": {"decision": "recommend", "evidence": ["rank", "address"]},
        "reference": "Grader only",
    }
    case = {"city": "Harbor", "agent_profile": "guided", "turns": [turn]}
    final = ("give_result", {"answer": "Vale, 8 Bay Road.", "evidence": proof})
    reply = local_agent.play(case, scripted(arm, find, detail, final), db)["turns"][0]
    assert reply["evidence"] == proof
    assert reply["passed"] is (proof == ["rank", "address"])
    assert reply["critical"] is ("p" in proof)
