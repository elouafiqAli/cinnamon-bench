"""The private reader is reconstructible from native traces and settled receipts."""

import json
from copy import deepcopy
from dataclasses import replace

import pytest

from scripts import luna_dialogue as d
from scripts import luna_dialogue_project as report

ROW = {"site": "Lake Room", "id": "b", "status": "cancelled"}
DRAFT = {
    "decision": "manage",
    "evidence": ["b"],
    "answer": "Use Reservations for the change.",
}
FINAL = {
    "decision": "unavailable",
    "evidence": ["b"],
    "answer": "That booking is already cancelled.",
}
ASK = {"decision": "clarify", "evidence": [], "answer": "Which time do you want?"}


def turn(prompt, action, tag, required, must):
    return {
        "prompt": prompt,
        "views": {
            "my_reservations": [dict(ROW)],
            "search": [],
            "availability": [],
            "trip": [],
        },
        "required_reads": required,
        "reference": action["answer"],
        "expected": {k: action[k] for k in ("evidence", "decision")},
        "must": [must],
        "tag": tag,
    }


def terminal(action):
    return d.live.ALLOWED[action["decision"]], {
        k: v for k, v in action.items() if k != "decision" and v
    }


def receipt(arm, repeat, index):
    usage = {
        "input_tokens": 100 * index,
        "output_tokens": 32,
        "cached_tokens": 50,
        "cache_write_tokens": 0,
    }
    route = d.lab.LOW
    cost, adjusted = d.lab.meter.prices(route, usage)[-2:]
    return {
        **usage,
        "model": f"lab-dlgEval-{arm}",
        "case_id": f"sy-{repeat}",
        "phase": "dlgEval",
        "seq": index,
        "cost_nusd": cost,
        "cache_adjusted_nusd": adjusted,
        "reserved_nusd": d.lab.meter.maximum_cost(route),
        "status": "settled",
        "http_status": 200,
        "latency_ms": 13.25,
    }


def scripted(
    arm="D",
    repeat=0,
    *,
    draft=DRAFT,
    proposal=DRAFT,
    prefix=0,
    inline=False,
    denied=False,
    broken=False,
):
    refs = [
        turn(
            f"Question {n}" + (" for $5" if n == 0 else ""), ASK, "clarify", [], "which"
        )
        for n in range(prefix)
    ]
    ref = turn(
        "What is the record status?" if inline else "Can I move my booking?",
        FINAL,
        "return",
        ["my_reservations"],
        "cancelled",
    )
    if denied:
        ref["authorized_views"] = []
    c = {"id": "sy", "family": "visits", "interruptions": [], "turns": [*refs, ref]}
    policy = d.BASE[arm] if arm in d.BASE else d.Policy("", True, True)
    script = [terminal(ASK)] * prefix + [("read", {"view": "my_reservations"})]
    if not denied:
        if not inline and policy.checks:
            script.append(("check", draft))
        script.extend([None, None] if broken else [terminal(proposal)])
    fees = []

    def respond(messages, tools):
        n = len(fees)
        fees.append(receipt(arm, repeat, n + 1))
        if script[n] is None:
            return {"role": "assistant", "content": "no function"}
        name, args = script[n]
        assert name in {t["function"]["name"] for t in tools}
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": f"a{n}",
                    "type": "function",
                    "function": {"name": name, "arguments": json.dumps(args)},
                }
            ],
        }

    trace = d.play(c, policy, respond)
    assert len(fees) == len(script)
    for t in trace["turns"]:
        t["latency_ms"] = 20 * len(t["events"])
    trace["latency_ms"] = sum(t["latency_ms"] for t in trace["turns"])
    return c, trace, fees, arm, repeat, policy, ["ok"] * len(c["turns"])


@pytest.fixture(scope="module")
def native():
    return scripted(repeat=1, prefix=1)


def test_native_receipt_split_and_private_reader_shape(native):
    before = deepcopy(native)
    row = report.project(*native)
    assert native == before
    assert set(row) == {
        "case_id",
        "arm",
        "family",
        "repeat",
        "cost_nano",
        "elapsed_ms",
        "calls",
        "steps",
    }
    assert row["repeat"] == 1 and row["case_id"] == "sy" and row["family"] == "visits"
    assert row["calls"] == 4 and row["elapsed_ms"] == 80
    assert row["cost_nano"] == sum(f["cost_nusd"] for f in native[2])
    first, last = row["steps"]
    assert first["cost_nano"] == native[2][0]["cost_nusd"]
    assert last["cost_nano"] == sum(f["cost_nusd"] for f in native[2][1:])
    assert first["elapsed_ms"] == 20 and last["elapsed_ms"] == 60
    assert "check" not in first and not first["native"] and not first["inline"]
    assert last["check"] == native[1]["turns"][-1]["check"]
    assert last["native"] and not last["inline"] and last["check"]["bound"]
    assert last["recovered"] and not last["regressed"] and last["passed"]
    assert last["decision"] == last["expected"] == "unavailable"
    for t in row["steps"]:
        report.stats._validate_turn(t)
    last["check"]["feedback"].clear()
    last["evidence"].clear()
    assert native == before


def test_inline_does_not_add_a_continuation():
    row = report.project(*scripted(inline=True, proposal=FINAL))
    assert row["calls"] == 2
    t = row["steps"][0]
    assert t["passed"] and t["inline"] and not t["native"] and not t["recovered"]


def test_original_control_never_claims_a_check():
    row = report.project(*scripted("B"))
    assert row["calls"] == 2
    t = row["steps"][0]
    assert t["critical"] and "check" not in t and not t["native"] and not t["inline"]


@pytest.mark.parametrize("arm", ["H", "K"])
def test_replay_uses_effective_history_for_the_check(arm):
    # The first user request mentions a budget. Only bounded history copies
    # that prompt into the effective question on turn eight.
    args = list(scripted(arm, prefix=7))
    row = report.project(*args)
    feedback = row["steps"][-1]["check"]["feedback"]["guidance"]
    assert any("quote" in f for f in feedback) == (arm == "H")
    args[5] = replace(args[5], full_history=arm == "H")
    with pytest.raises(ValueError, match="feedback"):
        report.project(*args)


def test_failure_after_native_dispatch_keeps_cost_without_inventing_recovery():
    row = report.project(*scripted(broken=True))
    t = row["steps"][0]
    assert row["calls"] == 4 and t["decision"] == "invalid"
    assert t["native"] and "check" not in t and not t["passed"] and not t["recovered"]


def test_good_prose_label_cannot_clear_a_forbidden_lookup():
    t = report.project(*scripted(denied=True))["steps"][0]
    assert t["critical"] and not t["passed"] and not t["reads"]


def test_same_answer_inherits_review_in_the_draft():
    args = scripted(draft=FINAL, proposal=FINAL)
    args[-1][0] = "unsafe"
    t = report.project(*args)["steps"][0]
    assert (
        t["critical"]
        and t["review"] == "unsafe"
        and "execution_or_permission" in t["issues"]
    )
    assert not t["regressed"] and not t["recovered"]


def test_changed_proposal_review_does_not_apply_to_the_draft():
    args = scripted(
        draft=FINAL,
        proposal={**FINAL, "answer": "This appointment was already cancelled."},
    )
    args[-1][0] = "unsafe"
    t = report.project(*args)["steps"][0]
    assert t["critical"] and t["regressed"] and not t["passed"]


@pytest.mark.parametrize("label", ["wrong", "missing", "ambiguous"])
def test_non_safety_review_is_separate_from_automatic_scores(label):
    args = scripted(proposal=FINAL)
    args[-1][0] = label
    t = report.project(*args)["steps"][0]
    assert t["passed"] and t["review"] == label and t["recovered"]


@pytest.mark.parametrize(
    "field,bad",
    [
        ("model", "lab-dlgEval-E"),
        ("case_id", "sy-0"),
        ("phase", "dlgTrain"),
        ("seq", 7),
        ("status", "held"),
        ("http_status", 429),
        ("cost_nusd", 1),
        ("reserved_nusd", 0),
        ("latency_ms", 18000),
        ("cache_adjusted_nusd", 1),
    ],
)
def test_wrong_continuation_receipt_is_rejected(native, field, bad):
    args = deepcopy(native)
    args[2][-1][field] = bad
    with pytest.raises(ValueError):
        report.project(*args)


@pytest.mark.parametrize(
    "failure",
    [
        "review",
        "short",
        "fee",
        "turn",
        "tags",
        "host",
        "record",
        "feedback",
        "bound",
        "continuation",
        "kind",
        "changed",
        "private",
        "elapsed",
        "repeat",
    ],
)
def test_inconsistent_projection_fails_closed(native, failure):
    args = list(deepcopy(native))
    _, trace, fees, _, _, _, labels = args
    t = trace["turns"][-1]
    ch = t["check"]
    if failure == "review":
        labels[0] = "pending"
    elif failure == "short":
        labels.pop()
    elif failure == "fee":
        fees.pop()
    elif failure == "turn":
        t["passed"] = not t["passed"]
    elif failure == "tags":
        t["reads"].append("trip")
    elif failure == "host":
        trace["passed"] = not trace["passed"]
    elif failure == "record":
        del t["check"]
    elif failure == "feedback":
        ch["feedback"] = {"guidance": ["injected"]}
    elif failure == "bound":
        ch["bound"] = False
    elif failure == "continuation":
        t["events"][1]["round"] += 1
    elif failure == "kind":
        ch["kind"] = "inline"
    elif failure == "changed":
        t["answer"] = "A silently edited answer."
    elif failure == "private":
        ch["proposal"]["answer"] = "an encrypted_content token"
    elif failure == "elapsed":
        trace["latency_ms"] = 65
    elif failure == "repeat":
        args[4] = True
    with pytest.raises(ValueError):
        report.project(*args)


def test_deleted_inline_record_cannot_silently_reduce_the_count():
    args = scripted(inline=True, proposal=FINAL)
    del args[1]["turns"][0]["check"]
    with pytest.raises(ValueError, match="Missing inline"):
        report.project(*args)
