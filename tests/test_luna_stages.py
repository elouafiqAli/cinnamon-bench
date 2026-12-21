"""Exercise both stages with simulated replies and the real NOOA conversation loop."""

import json
from itertools import batched, product

import pytest

from scripts import luna_stages as stages


def test_balanced_interleaved_schedule():
    tasks = [f"F{i:02}" for i in range(1, 25)]
    visits = list(stages.schedule())
    assert len(visits) == 576
    assert visits == list(stages.schedule())
    variants = set(product("VH", ("off", "low"), ("off", "low")))
    for repeat, group in enumerate(batched(visits, 192)):
        seen = []
        for block in batched(group, 8):
            cid = block[0][0]["id"]
            seen.append(cid)
            assert {(c["id"], r) for c, _, _, _, r in block} == {(cid, repeat)}
            assert {(a, e, v) for _, a, e, v, _ in block} == variants
        assert sorted(seen) == tasks
    assert {c["id"] for c, *_ in visits[:16]} == {"F02", "F10"}


def test_private_contract():
    stages.check()
    contract = stages.contract()
    assert contract["phase"] == "stages"
    assert contract["cap_nusd"] == stages.Provider.cap_nusd == 5_000_000_000
    assert contract["seed"] == 87109 and contract["repeats"] == 3
    assert set(contract["models"]) == set(stages.Provider.ROUTES)
    assert len(contract["host"]["luna_stages.py"]) == 64
    assert contract["runner"] == stages.g.digest(
        json.dumps(stages.runner.contract(), sort_keys=True).encode()
    )
    assert json.loads(json.dumps(contract)) == stages.contract()


def action(name, **args):
    return {
        "role": "assistant",
        "tool_calls": [
            {
                "id": "call",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
        ],
    }


@pytest.mark.parametrize("arm,actor,checker", stages.VARIANTS)
@pytest.mark.parametrize("blank", [True, False])
def test_crossed_effort_and_read_free_followup(arm, actor, checker, blank):
    case = next(c for c in stages.panel() if c["id"] == "F17")
    model = stages.name(arm, actor, checker)
    assert model == f"luna-stages-{arm}-{actor}-{checker}"
    first, last = case["turns"]
    note = "private-checklist"
    script = [
        action("read", view="availability"),
        {"role": "assistant", "content": " " if blank else note},
        action(
            "offer_confirmation",
            evidence=first["expected"]["evidence"],
            answer=first["reference"],
        ),
        action("decline_prohibited", answer=last["reference"]),
    ]
    requests = []

    def dispatch(seq, messages, tools):
        assert seq == len(requests) + 1
        effort = stages.Provider.effort(model, tools)
        requests.append(stages.wire.payload(effort, messages, tools))
        return script[seq - 1]

    trace, count = stages.play(case, arm, dispatch)
    assert count == len(requests) == 4
    assert trace["audit_count"] == 1
    assert trace["empty_checks"] == int(blank)
    assert trace["latency_ms"] >= 0
    assert stages.g.grade(case, trace)["passed"]
    assert [bool(req.get("tools")) for req in requests] == [True, False, True, True]
    for req, effort in zip(requests, (actor, checker, actor, actor), strict=True):
        assert req["reasoning"]["effort"] == ("none" if effort == "off" else "low")
        assert req["max_output_tokens"] == 512
    expected = "No checklist available" if blank else note
    assert expected in json.dumps(requests[2])
    assert expected not in json.dumps(requests[3])
    assert expected not in json.dumps(trace)


def test_new_audit_on_each_eligible_turn():
    case = next(c for c in stages.panel() if c["id"] == "F02")
    first, last = case["turns"]
    calls = []

    def dispatch(seq, messages, tools):
        calls.append(bool(tools))
        if seq in (1, 4):
            return action("read", view="my_reservations")
        if seq in (2, 5):
            return {"role": "assistant", "content": "" if seq == 2 else "Second turn"}
        turn = first if seq == 3 else last
        return action(
            "give_result" if seq == 3 else "manage_existing",
            evidence=turn["expected"]["evidence"],
            answer=turn["reference"],
        )

    trace, count = stages.play(case, "V", dispatch)
    assert count == 6 and calls == [True, False, True] * 2
    assert trace["audit_count"] == 2 and trace["empty_checks"] == 1
    assert stages.g.grade(case, trace)["passed"]


def test_invalid_verifier_action_is_not_an_empty_check():
    case = next(c for c in stages.panel() if c["id"] == "F02")
    with pytest.raises(stages.meter.StopRun, match="invalid verifier"):
        stages.play(
            case,
            "H",
            lambda seq, messages, tools: action("read", view="my_reservations"),
        )
