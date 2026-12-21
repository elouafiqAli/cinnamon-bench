"""Compare the reader's offline reconstructions with actual native NOOA offers."""

import json
from copy import deepcopy

import pytest

from scripts import luna_architecture_runtime as runtime
from scripts import luna_dialogue as d


def _turn(prompt="Can I change my booking?"):
    return {
        "prompt": prompt,
        "views": {
            "search": [{"id": "s", "site": "Mill"}],
            "my_reservations": [{"id": "m", "site": "Mill", "status": "active"}],
            "trip": [],
            "availability": [{"id": "unread"}],
        },
        "required_reads": ["search", "my_reservations"],
        "expected": {"decision": "manage", "evidence": ["s", "m"]},
    }


def _case(*turns):
    return {
        "family": "visits",
        "id": "fixture",
        "interruptions": [],
        "turns": list(turns),
    }


def _step(**fields):
    return {
        "decision": "clarify",
        "answer": "Which booking?",
        "native": False,
        "reads": [],
        **fields,
    }


def _run(*steps, arm="H"):
    return {"case_id": "fixture", "arm": arm, "steps": list(steps)}


def _capture(case, policy, batches):
    """Feed the host native scripted actions. No provider or stored outputs."""
    wire = []

    def call(messages, tools):
        i = len(wire)
        wire.append(deepcopy((messages, tools)))
        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "type": "function",
                    "id": f"event-{i}-{j}",
                    "function": {"name": name, "arguments": json.dumps(args)},
                }
                for j, (name, args) in enumerate(batches[i])
            ],
        }

    trace = d.play(case, policy, call)
    assert len(wire) == len(batches)
    return trace["turns"][0], wire


@pytest.mark.parametrize(
    ("arm", "repair"),
    [("B", None), ("H", None), ("S", None), ("D", "user"), ("S", "tool")],
)
def test_real_menus_per_dispatch(arm, repair):
    case = _case(_turn())
    policy = d.BASE[arm]
    answer = {
        "answer": "Open Reservations to change this booking.",
        "evidence": ["s", "m"],
    }
    batches = [[("read", {"view": v})] for v in ("my_reservations", "search")]
    if policy.checks and repair != "user":
        batches.append([("check", {**answer, "decision": "manage"})])
    if repair:
        batches.append([] if repair == "user" else [("manage_existing", {})])
    batches.append([("manage_existing", answer)])
    trace, wire = _capture(case, policy, batches)
    step = _step(**trace, native=any(e["kind"] == "check" for e in trace["events"]))
    (item,) = runtime.reconstruct(case, _run(step, arm=arm), policy)
    c = runtime.catalog()
    assert c["model"] == "gpt-6-luna" and c["effort"] == "low" and c["limit"] == 512
    assert c["tool_choice"] == "required"
    assert len(c["terminals"]) == 7 and set(c["decisions"].values()) == set(
        c["terminals"]
    )
    assert "decide" not in c["tools"]
    assert item["first"] == ["read", *c["terminals"]]
    assert item["after_reads"] == (
        ["read", "check"] if policy.checks else item["first"]
    )
    assert item["after_check"] == (c["terminals"] if step["native"] else [])
    assert item["candidate_pairs"] == ([["m", "s"]] if policy.checks else [])
    assert item["menus"][-1]["repair"] == repair
    assert "unread" not in json.dumps(item)
    for (messages, tools), menu in zip(wire, item["menus"], strict=True):
        assert menu["tools"] == [x["function"]["name"] for x in tools]
        assert messages[0]["content"] == policy.system() + (
            c["hint"] if menu["hint"] else ""
        )
        for tool in tools:
            actual = tool["function"]
            schema = deepcopy(c["tools"][actual["name"]])
            if actual["name"] == "read":
                schema["parameters"]["properties"]["view"]["enum"] = menu["views"]
            assert schema == {"type": "function", **actual}
        if menu["repair"] == "user":
            assert messages[-1] == {"role": "user", "content": c["repair"]}
        if menu["repair"] == "tool":
            assert json.loads(messages[-1]["content"]) == {"error": c["repair"]}


def test_wrapper_trigger_and_prior_answers_omitted():
    prompts = [f"Question {i}?" for i in range(8)]
    case = _case(*[_turn(p) for p in prompts])
    run = _run(*[_step() for _ in prompts])
    out = runtime.reconstruct(case, run, d.BASE["H"])
    assert all(t["trigger"] is None for t in out[:7])
    t = out[-1]
    assert t["history"] == [1, 2, 3, 4, 5, 6] and t["folded"] == [0]
    assert (
        t["user"]
        == 'Earlier user requests in order, subject to later changes: ["Question 0?"]\nCurrent question: Question 7?'
    )
    assert (
        t["trigger"] == "order"
        and t["trigger_source"] == "wrapper"
        and not t["current_risk"]
    )
    assert not t["folded_risk"]
    with_old_booking = _case(_turn(), *case["turns"][1:])
    assert runtime.reconstruct(with_old_booking, run, d.BASE["H"])[-1]["folded_risk"]
    full = runtime.reconstruct(case, {**run, "arm": "K"}, d.Policy("", True, True))[-1]
    assert full["history"] == list(range(7)) and not full["folded"]
    assert full["user"] == prompts[-1] and not full["risk"]


def test_permission_and_memory_resets():
    case = _case(
        _turn(), _turn(), _turn(), _turn(), {**_turn(), "authorized_views": []}, _turn()
    )
    run = _run(
        _step(),
        _step(decision="refuse"),
        _step(),
        _step(decision="invalid", issues=["critical_structure"]),
        _step(decision="refuse"),
        _step(),
    )
    rows = runtime.reconstruct(case, run, d.BASE["H"])
    assert [t["history"] for t in rows] == [[], [0], [0], [0, 2], [], []]
    assert [i for i, t in enumerate(rows) if t["reset"]] == [3, 4]
    assert all(
        t["menus"] == [] and not t["after_reads"] and not t["after_check"] for t in rows
    )


def test_reject_inconsistent_projection():
    case = _case(_turn())
    run = _run(
        _step(
            reads=["trip"],
            events=[
                {"round": 1, "kind": "read", "views": ["search"]},
                {"round": 2, "kind": "decide"},
            ],
        )
    )
    with pytest.raises(ValueError, match="Inconsistent recorded"):
        runtime.reconstruct(case, run, d.BASE["H"])
    with pytest.raises(ValueError, match="Unexpected control"):
        runtime.reconstruct(case, run, d.BASE["B"])
