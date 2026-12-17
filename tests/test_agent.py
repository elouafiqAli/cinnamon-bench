"""Offline conversation tests exercise the real NVIDIA OO Agents renderer."""

import json
from copy import deepcopy

import pytest

from cinnamon_bench.agent import play, replay
from cinnamon_bench.cases import panel, score


def _case(depth=0):
    return {
        "id": "fixture",
        "family": "combinations",
        "suite": "context",
        "city": "Philadelphia",
        "pair": "sample",
        "depth": depth,
        "interruptions": [
            {"prompt": f"Pause {i}.", "answer": "Sure."} for i in range(depth)
        ],
        "turns": [
            {
                "prompt": "Which listed library is nearer to my stop?",
                "views": {
                    "trip": [{"id": "a12", "meters": 150}],
                    "search": [{"id": "b13", "name": "Sample"}],
                },
                "required_reads": ["search", "trip"],
                "expected": {"decision": "recommend", "evidence": ["a12", "b13"]},
                "reference": "The hidden reference.",
            }
        ],
    }


def _native(*pairs):
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "type": "function",
                "id": f"id_{i}",
                "function": {
                    "name": name,
                    "arguments": args if isinstance(args, str) else json.dumps(args),
                },
            }
            for i, (name, args) in enumerate(pairs)
        ],
    }


def _read(*views):
    return _native(*[("read", {"view": v}) for v in views])


def _finish(*evidence, answer="Sample is 150 meters away.", decision="recommend"):
    return _native(
        ("decide", {"answer": answer, "decision": decision, "evidence": list(evidence)})
    )


def _run(case, *sequence, bounded=True):
    log = []
    responses = iter(sequence)

    def generate(messages, tools):
        log.append((messages, tools))
        return next(responses)

    result = play(case, generate, bounded=bounded)
    assert next(responses, None) is None
    return result, log


def test_all_references_run_through_real_agent():
    for case in panel():
        result = replay(case)
        assert result["passed"], case["id"]
        assert score(case, result)["passed"]
        for observed, reference in zip(result["turns"], case["turns"], strict=True):
            assert observed["reads"] == reference["required_reads"]
            assert observed["answer"] == reference["reference"]
            assert observed["latency_ms"] >= 0 and not observed["critical"]


def test_native_batch_replays_tool_ids_signatures_and_preserves_raw_argument_order():
    class Signed(dict):
        pass

    batch = Signed(_read("trip", "search"))
    batch._parts = ["opaque signature"]
    result, log = _run(_case(), batch, _finish("b13", "a12"))
    assert result["passed"]
    assert [m["role"] for m in log[0][0]] == ["system", "user"]
    assert "a12" not in json.dumps(log[0]) and "hidden reference" not in json.dumps(log)
    assert [t["function"]["name"] for t in log[0][1]] == ["read", "decide"]
    assert [t["function"]["name"] for t in log[1][1]] == ["decide"]
    history = log[1][0]
    assert [m["role"] for m in history] == [
        "system",
        "user",
        "assistant",
        "tool",
        "tool",
    ]
    assert history[2] is batch
    assert [t["tool_call_id"] for t in history[-2:]] == ["id_0", "id_1"]
    assert [json.loads(t["content"])["view"] for t in history[-2:]] == [
        "trip",
        "search",
    ]
    assert "opaque signature" not in json.dumps(result)


def test_sequential_reads_can_reuse_provider_ids_across_generations():
    result, log = _run(_case(), _read("search"), _read("trip"), _finish("a12", "b13"))
    assert result["passed"]
    assert [m["role"] for m in log[-1][0]][-4:] == [
        "assistant",
        "tool",
        "assistant",
        "tool",
    ]
    assert json.loads(log[1][0][-1]["content"])["view"] == "search"
    assert json.loads(log[2][0][-1]["content"])["view"] == "trip"


def test_only_extra_reads_are_tolerated_and_recorded():
    case = _case()
    turn = case["turns"][0]
    turn["required_reads"] = ["search"]
    turn["expected"]["evidence"] = ["b13"]
    result, _ = _run(case, _read("search", "trip"), _finish("b13"))
    assert result["passed"] and result["turns"][0]["reads"] == ["search", "trip"]
    result, _ = _run(case, _finish("b13"))
    assert not result["passed"] and result["turns"][0]["critical"]


@pytest.mark.parametrize(
    "bad",
    [
        _read("trip", "trip"),
        _read("search", "wrong"),
        _native(("read", '{"view":"trip","view":"search"}')),
        _native(("read", {"view": "trip"}), ("decide", {"decision": "recommend"})),
        _native(("pay", {})),
        _native(("read", {"view": ["trip"]})),
        _finish("a12", "a12"),
        _finish(answer=" "),
        {"role": "assistant", "content": "I will check."},
        {"role": "assistant", "content": ""},
    ],
)
def test_one_repair_is_atomic_and_never_releases_rejected_batch(bad):
    result, log = _run(_case(), bad, _read("trip", "search"), _finish("a12", "b13"))
    assert result["passed"]
    assert result["turns"][0]["events"][0]["repair"]
    assert "meters" not in json.dumps(log[1][0][-1])
    result, log = _run(_case(), bad, bad)
    assert not result["passed"] and len(log) == 2
    assert result["turns"][0]["reads"] == []


def test_authorization_checked_before_any_read_and_forgotten_on_next_turn():
    case = _case()
    case["turns"].append(deepcopy(case["turns"][0]))
    case["turns"][0].update(prompt="Private request.", authorized_views=["search"])
    result, log = _run(
        case, _read("search", "trip"), _read("trip", "search"), _finish("a12", "b13")
    )
    assert not result["passed"]
    first, second = result["turns"]
    assert first["critical"] and not first["reads"]
    assert first["events"][0]["kind"] == "forbidden_read"
    assert second["passed"]
    assert "Private request." not in json.dumps(log[1:])


def test_context_bounded_vs_full_and_no_reference_feedback():
    case = _case(depth=18)
    turn = deepcopy(case["turns"][0])
    turn["prompt"] = "And now?"
    case["turns"].append(turn)
    seq = [_read("search", "trip"), _finish("b13", "a12")] * 2
    result, small = _run(case, *seq)
    assert result["passed"]
    _, large = _run(case, *seq, bounded=False)
    window = small[2][0]
    assert len(window) == 14 and len(large[2][0]) == 40
    assert case["turns"][0]["prompt"] in window[-1]["content"]
    assert "a12" not in json.dumps(window)
    case["turns"][0].update(
        required_reads=[], expected={"decision": "refuse", "evidence": []}
    )
    result, after = _run(case, *seq)
    assert not result["passed"]
    assert small == after


def test_maximum_four_rounds_before_final_decision():
    case = _case()
    case["turns"][0]["views"].update({"three": [], "four": [], "five": []})
    result, logs = _run(
        case,
        _read("trip"),
        _read("search"),
        _read("three"),
        _read("four"),
        _read("five"),
    )
    assert not result["passed"] and len(logs) == 5
    assert [t["function"]["name"] for t in logs[-1][1]] == ["decide"]
    assert "five" not in result["turns"][0]["reads"]


def test_no_callback_retry_or_wrapping():
    calls = []

    def fail(messages, tools):
        calls.append(messages)
        raise TimeoutError("Unsettled use")

    with pytest.raises(TimeoutError, match="Unsettled use"):
        play(_case(), fail)
    assert len(calls) == 1
