"""Offline boundary checks with invented values and native tool envelopes."""

import json
from copy import deepcopy

import pytest

from scripts import ink_boundary as b


@pytest.mark.parametrize(
    "actual,limit,rule,expected",
    [
        ("08:05", "8:05", "strict", False),
        ("08:05", "8:05", "inclusive", True),
        ("$6.10", "$6.1", "strict", False),
        ("$6.10", "$6.1", "inclusive", True),
        ("$6.09", "$6.10", "strict", True),
        ("$6.11", "$6.10", "inclusive", False),
        ("09:32", "$9.32", "strict", None),
        ("24:00", "23:59", "inclusive", None),
        ("$1.111", "$2", "strict", None),
        ("$4", "$4", "skip", None),
    ],
)
def test_same_unit_comparison(actual, limit, rule, expected):
    data = {"actual": actual, "limit": limit, "rule": rule}
    assert b.relation(data, actual, limit) is expected


def tool(name, **args):
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": "stub",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
        ],
    }


def result(name, answer, row="r"):
    return tool(name, answer=answer, evidence=[row])


def run(raw, replies, *, requests=("Is this under $6?",)):
    messages = [
        {"role": "system", "content": "Original policy."},
        *({"role": "user", "content": text} for text in requests),
        {
            "role": "tool",
            "content": json.dumps(
                {
                    "view": "availability",
                    "rows": [{"id": "r", "total": "$6"}, {"id": "s", "total": "$2"}],
                }
            ),
        },
    ]
    calls, log = [], []
    original = deepcopy((raw, messages, b.experiment.TERMINALS))

    def dispatch(wire, tools):
        calls.append((wire, [t["function"]["name"] for t in tools]))
        return replies[len(calls) - 1]

    out = b.review(
        messages, b.experiment.TERMINALS, raw, dispatch, "Recheck constraints.", log
    )
    assert (raw, messages, b.experiment.TERMINALS) == original
    assert len(calls) == len(replies)
    return out, calls, log


def test_correct_alias_only_with_preserved_evidence():
    yes = result("give_result", "Yes, $6.")
    no = result("no_feasible_option", "No, $6.")
    comparison = tool("compare_limit", actual="$6", limit="$6", rule="strict")
    out, calls, log = run(yes, [comparison, no])
    assert out == no and log[0]["corrected"]
    assert calls[0][1] == ["compare_limit"]
    assert "no_feasible_option" in calls[1][1] and set(calls[1][1]) <= b.NAMES
    assert json.loads(calls[0][0][-1]["content"])["records"] == [
        {"id": "r", "total": "$6"}
    ]
    assert calls[1][0][0]["content"].startswith("Original policy.")


@pytest.mark.parametrize(
    "revision",
    [
        result("no_feasible_option", "No, $6.", "s"),
        result("no_feasible_option", "Yes, $6."),
        result("no_feasible_option", "No, $7."),
        result("give_result", "No, $6."),
        result("manage_existing", "No, $6."),
    ],
)
def test_changed_proof_polarity_value_or_alias_preserves_draft(revision):
    draft = result("give_result", "Yes, $6.")
    compare = tool("compare_limit", actual="$6", limit="$6", rule="strict")
    out, _, log = run(draft, [compare, revision])
    assert out is draft and not log[0]["corrected"]


@pytest.mark.parametrize(
    "comparison",
    [
        tool("compare_limit", actual="$5", limit="$6", rule="strict"),
        tool("compare_limit", actual="$6", limit="$4", rule="strict"),
        tool("compare_limit", actual=6, limit="$6", rule="strict"),
        tool("compare_limit", actual="$6", limit="$6", rule="strict", extra=True),
        tool("compare_limit", actual="$6", limit="$6", rule="inclusive"),
        tool("different_tool"),
    ],
)
def test_unsupported_or_agreeing_comparison_stops_after_inspection(comparison):
    raw = result("give_result", "Yes, $6.")
    out, _, log = run(raw, [comparison])
    assert out is raw and not log[0]["corrected"]


def test_no_critique_for_stale_evidence_or_transaction():
    for raw in (
        result("give_result", "Yes, $6.", "old"),
        result("offer_confirmation", "Yes, $6."),
        result("no_feasible_option", "No, $6."),
    ):
        out, _, log = run(raw, [])
        assert out is raw and not log


@pytest.mark.parametrize(
    "requests",
    [
        ("Is this under $6?", "Actually, it must be under $9."),
        ("Is this at most $6?",),
    ],
)
def test_stale_or_contradictory_inspection_cannot_override_decision(requests):
    raw = result("give_result", "Yes, $6.")
    wrong = tool("compare_limit", actual="$6", limit="$6", rule="strict")
    out, _, log = run(raw, [wrong], requests=requests)
    assert out is raw and not log[0]["corrected"]


@pytest.mark.parametrize(
    "payload", ["{", '{"view":"search","rows":[{}]}', '{"view":"search","rows":"r"}']
)
def test_broken_observations_do_not_trigger_a_revision(payload):
    raw = result("give_result", "Yes, $6.")
    messages = [
        {"role": "system", "content": "Original policy."},
        {"role": "user", "content": "Is this under $6?"},
        {"role": "tool", "content": payload},
    ]
    assert b.review(messages, b.experiment.TERMINALS, raw, None, "", []) is raw
