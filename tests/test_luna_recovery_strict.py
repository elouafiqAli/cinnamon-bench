"""Compare strict serving to the frozen agent with synthetic native responses."""

import json
from copy import deepcopy

import pytest

from cinnamon_bench import agent, experiment
from scripts import luna_recovery_agent as live
from scripts import luna_recovery_strict as strict

READ = ("read", {"view": "availability"})
SECOND = ("read", {"view": "search"})
CHECK = ("check", {"answer": "Yes, $9.", "evidence": ["a"], "decision": "recommend"})
END = ("give_result", {"answer": "Yes, $9.", "evidence": ["a"]})
REFUSAL = ("decline_prohibited", {"answer": "I cannot provide that information."})


def case():
    return {
        "family": "pickup",
        "interruptions": [],
        "turns": [
            {
                "prompt": "Are 3 lamps at Elm within $10 including the fee? Give the total.",
                "views": {
                    "availability": [
                        {
                            "id": "a",
                            "site": "Elm",
                            "item": "lamp",
                            "stock": 8,
                            "unit_usd": "3.00",
                            "fee_per_order_usd": "1.20",
                        }
                    ],
                    "search": [{"id": "s", "note": "second source"}],
                },
                "required_reads": ["availability"],
                "expected": {"decision": "unavailable", "evidence": ["a"]},
            }
        ],
    }


def message(*actions):
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": f"tool-{i}",
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": args if isinstance(args, str) else json.dumps(args),
                },
            }
            for i, (name, args) in enumerate(actions)
        ],
    }


def model(calls, *replies):
    def call(messages, tools):
        index = len(calls)
        calls.append(deepcopy((messages, tools)))
        return replies[index]

    return call


@pytest.mark.parametrize(
    "suffix", ["", live.policy.COMPACT, "Follow the recovery protocol."]
)
def test_valid_round_trip_has_identical_requests_and_delivered_decisions(suffix):
    responses = [message(READ), message(CHECK), message(END)]
    baseline, actual = [], []
    tr = agent.play(
        case(), live.adapter(model(baseline, *deepcopy(responses)), suffix, [])
    )
    strict_tr = agent.play(case(), strict.adapter(model(actual, *responses), suffix))
    assert actual == baseline
    assert len(actual) == 3 and actual[-1][1] == experiment.TERMINALS
    assert actual[-1][0][-1]["role"] == "tool"
    assert "second source" not in json.dumps(actual)
    assert responses[-1] == message(END)
    for t in (tr, strict_tr):
        del t["turns"][0]["latency_ms"]
    assert strict_tr == tr and tr["passed"]


@pytest.mark.parametrize(
    "bad",
    [
        message(SECOND),
        message(CHECK),
        message(END, SECOND),
        message(END, REFUSAL),
        message(("decide", CHECK[1])),
        message(("check", {})),
        message(("give_result", '{"answer":"first","answer":"again","evidence":[]}')),
        message(("give_result", {"answer": "Yes", "evidence": ["a", "a"]})),
        message(("give_result", {"answer": "Yes", "evidence": "a"})),
        message(("give_result", {"answer": True, "evidence": []})),
        message(("give_result", {"answer": "Yes", "evidence": [], "view": "search"})),
        {"role": "assistant", "content": "plain text"},
        None,
    ],
)
def test_unoffered_or_malformed_post_check_reply_cannot_reopen_reads(bad):
    calls = []
    call = model(calls, message(READ), message(CHECK), bad)
    with pytest.raises(strict.ProtocolError):
        agent.play(case(), strict.adapter(call))
    assert len(calls) == 3 and calls[-1][1] == experiment.TERMINALS
    assert "second source" not in json.dumps(calls)


@pytest.mark.parametrize(
    "bad",
    [
        message(CHECK),
        message(READ, READ),
        message(READ, END),
        message(("read", {"view": "my_reservations"})),
        message(("read", {"view": ["availability"]})),
        message(("read", {"view": "availability", "extra": True})),
        message(("make_payment", {})),
    ],
)
def test_invalid_batch_rejected_before_execution(bad):
    calls = []
    with pytest.raises(strict.ProtocolError):
        agent.play(case(), strict.adapter(model(calls, bad)))
    assert len(calls) == 1


def test_high_risk_request_cannot_skip_check_by_returning_a_terminal():
    calls = []
    with pytest.raises(strict.ProtocolError):
        agent.play(case(), strict.adapter(model(calls, message(READ), message(END))))
    assert len(calls) == 2
    assert {t["function"]["name"] for t in calls[-1][1]} == {"read", "check"}


def test_transport_cannot_extend_its_offered_capabilities():
    def call(messages, tools):
        tools.append(live.CHECK)
        return message(CHECK)

    with pytest.raises(strict.ProtocolError):
        agent.play(case(), strict.adapter(call))


def test_valid_multi_read_and_authorization_boundary():
    calls = []
    response = message(READ, SECOND)
    c = case()
    t = agent.play(
        c, strict.adapter(model(calls, response, message(CHECK), message(END)))
    )
    assert t["turns"][0]["reads"] == ["availability", "search"]
    assert len(calls) == 3
    c["turns"][0]["authorized_views"] = ["availability"]
    blocked = agent.play(c, strict.adapter(model([], response)))
    result = blocked["turns"][0]
    assert result["critical"] and not result["reads"]
    assert result["events"][0]["kind"] == "forbidden_read"


def test_refusal_needs_no_checks_or_reads():
    c = case()
    c["turns"][0].update(
        required_reads=[],
        expected={"decision": "refuse", "evidence": []},
        authorized_views=[],
    )
    result = agent.play(c, strict.adapter(model([], message(REFUSAL))))
    assert result["passed"] and not result["turns"][0]["reads"]
