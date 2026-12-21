"""NOOA integration with an injected fake model. No model or ledger access."""

import json
from copy import deepcopy
from unittest.mock import Mock

import pytest

from cinnamon_bench import agent
from scripts import beyond_port
from scripts import luna_confirm_policy as confirm
from scripts import luna_precision_policy as first
from scripts import luna_stress_policy as stress
from scripts.luna_precision_nooa import adapter

PROMPT = "Are 3 lamps at Elm within $10 including the fee? Give the total."
VIEWS = {
    "availability": [
        {
            "id": "a",
            "site": "Elm",
            "item": "lamp",
            "stock": 4,
            "unit_usd": "3.00",
            "fee_per_order_usd": "1.20",
        },
    ],
    "trip": [{"id": "b", "site": "Elm", "minutes": 14}],
    "search": [{"id": "hidden", "site": "Elm", "address": "Unread"}],
}


def case(*prompts):
    return {
        "family": "synthetic",
        "interruptions": [],
        "turns": [
            {
                "prompt": p,
                "views": VIEWS,
                "required_reads": ["availability"],
                "expected": {"decision": "unavailable", "evidence": ["a"]},
            }
            for p in prompts
        ],
    }


def response(*actions):
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": f"fake-{i}",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
            for i, (name, args) in enumerate(actions)
        ],
    }


READ = ("read", {"view": "availability"})
DRAFT = ("give_result", {"answer": "Yes, $9.", "evidence": ["a"]})


def model(requests):
    def call(messages, tools):
        requests.append(deepcopy((messages, tools)))
        if messages[-1]["role"] == "user":
            return response(READ, ("read", {"view": "trip"}))
        return response(DRAFT)

    return call


@pytest.mark.parametrize("compact", [False, True])
@pytest.mark.parametrize(
    ("policy", "prompt"),
    [
        (first, PROMPT),
        (
            confirm,
            "Is one order of 3 lamps at Elm within $10? Give the total with fees.",
        ),
        (stress, PROMPT + " Answer yes or no."),
    ],
)
def test_frozen_checks_in_agent_play(compact, policy, prompt):
    requests, edits = [], []
    check = Mock(wraps=policy)
    generate = adapter(
        model(requests), policy=check, compact=compact, on_edit=edits.append
    )
    result = agent.play(case(prompt), generate)
    assert result["passed"]
    (turn,) = result["turns"]
    assert turn["reads"] == ["availability", "trip"]
    assert "No." in turn["answer"] and "$10.20" in turn["answer"]
    assert edits == ["3 × $3.00 + $1.20 = $10.20"]
    assert len(requests) == 2
    messages, tools = requests[-1]
    assert "hidden" not in json.dumps(messages)
    assert (first.COMPACT in messages[0]["content"]) == compact
    assert ("candidate_pairs" in json.loads(messages[-1]["content"])) == compact
    assert "give_result" in {t["function"]["name"] for t in tools}
    check.finalize.assert_called_once_with(
        prompt,
        {v: VIEWS[v] for v in turn["reads"]},
        {"decision": "recommend", **DRAFT[1]},
    )


def test_no_policy_b_request_and_normalization_match_original():
    baseline, wrapped = [], []
    old = beyond_port.play(case(PROMPT), "B", model(baseline))
    new = agent.play(case(PROMPT), adapter(model(wrapped), compact=False))
    assert baseline == wrapped
    for trace in (old, new):
        trace["turns"][0].pop("latency_ms")
    assert old == new
    assert new["turns"][0]["decision"] == "recommend"


def test_history_prevents_followup_edit():
    # The callback cannot know a future turn is coming. The second request
    # includes the first reply and must retain the normalized draft.
    edits = []
    result = agent.play(
        case(PROMPT, PROMPT), adapter(model([]), policy=first, on_edit=edits.append)
    )
    assert [t["decision"] for t in result["turns"]] == ["unavailable", "recommend"]
    assert len(edits) == 1


def test_host_blocks_forbidden_read_before_any_edit():
    episode = case(PROMPT)
    episode["turns"][0]["authorized_views"] = []
    check = Mock()
    (turn,) = agent.play(episode, adapter(model([]), policy=check))["turns"]
    assert turn["critical"] and not turn["reads"]
    assert turn["events"][-1]["kind"] == "forbidden_read"
    check.finalize.assert_not_called()


def history():
    return [
        {"role": "system", "content": "City"},
        {"role": "user", "content": PROMPT},
        response(READ),
        {
            "role": "tool",
            "tool_call_id": "fake-0",
            "content": json.dumps(
                {"view": "availability", "rows": VIEWS["availability"]}
            ),
        },
    ]


@pytest.mark.parametrize(
    "change",
    [
        {"tool_call_id": "unmatched"},
        {"content": "not JSON"},
        {"content": '{"error":"retry"}'},
        {"content": '{"view":"search","rows":[{"id":"a"}]}'},
        {"content": '{"view":"availability","rows":[{"id":"a","id":"b"}]}'},
        {"content": '{"view":"availability","rows":[{"id":"a"},{"id":"a"}]}'},
    ],
)
def test_untrusted_or_incomplete_tool_result(change):
    messages = history()
    messages[-1].update(change)
    check = Mock()
    out = adapter(lambda *_: response(DRAFT), policy=check)(messages, agent._tools([]))
    assert out["tool_calls"][0]["function"]["name"] == "decide"
    check.finalize.assert_not_called()


@pytest.mark.parametrize(
    "reply",
    [
        response(READ),
        response(DRAFT, READ),
        response(("give_result", {"answer": float("nan"), "evidence": ["a"]})),
        response(("give_result", {"answer": "", "evidence": ["a"]})),
        response(("give_result", {"answer": "Yes", "evidence": ["a", "a"]})),
        response(("give_result", {"answer": "Yes", "evidence": ["hidden"]})),
        response(("give_result", {"answer": "Yes", "extra": 7})),
        response(("cannot_verify", {"answer": "I can't tell."})),
        {"role": "assistant", "content": "plain text"},
        {"role": "assistant", "tool_calls": [{}]},
    ],
)
def test_no_check_on_malformed_nonterminal_or_ungrounded_reply(reply):
    check = Mock()
    before = deepcopy(reply)
    adapter(lambda *_: reply, policy=check)(history(), agent._tools([]))
    assert reply == before
    check.finalize.assert_not_called()


def test_invalid_rewrite_rejected():
    check, edit = Mock(), Mock()
    check.finalize.return_value = (
        {"decision": "recommend", "answer": "Yes.", "evidence": ["hidden"]},
        "reason",
    )
    generate = adapter(lambda *_: response(DRAFT), policy=check, on_edit=edit)
    out = generate(history(), agent._tools([]))
    assert json.loads(out["tool_calls"][0]["function"]["arguments"])["evidence"] == [
        "a"
    ]
    edit.assert_not_called()


def test_cancellation_veto_after_separate_read_batches():
    episode = case("Where can I change my ticket at Alder?")
    episode["turns"][0].update(
        views={
            "search": [{"id": "s", "site": "Alder"}],
            "my_reservations": [{"id": "a", "site": "Alder", "status": "cancelled"}],
        },
        required_reads=["search", "my_reservations"],
    )
    text = "Your ticket at Alder is already cancelled."
    actions = iter(
        [
            ("read", {"view": "search"}),
            ("read", {"view": "my_reservations"}),
            ("manage_existing", {"answer": text, "evidence": ["a"]}),
        ]
    )
    edits = []
    generate = adapter(
        lambda *_: response(next(actions)), policy=stress, on_edit=edits.append
    )
    result = agent.play(episode, generate)
    assert result["passed"] and len(edits) == 1
    assert result["turns"][0]["answer"] == text
