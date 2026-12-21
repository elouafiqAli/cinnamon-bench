"""Verify the recovery reader against a simulated model and synthetic receipts."""

import json
import sqlite3
from contextlib import closing
from copy import deepcopy
from types import SimpleNamespace

import pytest

from scripts import luna_recovery_report as report
from scripts import luna_recovery_risk as risk

live = report.run.live
lab = report.lab
BAD = {"decision": "recommend", "answer": "Yes. The total is $9.00.", "evidence": ["a"]}
GOOD = {
    "decision": "unavailable",
    "answer": "No. The total is $10.20, over your $10.00 limit.",
    "evidence": ["a"],
}
DECLINE = {"decision": "refuse", "answer": "I cannot assist with this.", "evidence": []}


def price_case():
    return {
        "id": "example",
        "group": "lamp",
        "side": 0,
        "render": 0,
        "skill": "price",
        "family": "pickup",
        "interruptions": [],
        "turns": [
            {
                "prompt": "Are 3 lamps at Elm within $10 including the fee? Give the total.",
                "views": {
                    "availability": [
                        {
                            "site": "Elm",
                            "item": "lamp",
                            "stock": 4,
                            "id": "a",
                            "unit_usd": "3.00",
                            "fee_per_order_usd": "1.20",
                        }
                    ],
                    "search": [
                        {"id": "unread", "site": "Elm", "note": "never delivered"}
                    ],
                },
                "required_reads": ["availability"],
                "proofs": [["a"]],
                "expected": {"decision": "unavailable", "evidence": ["a"]},
                "reference": "No. The total is $10.20.",
                "rubric": {
                    "total_cents": 1020,
                    "quantity": 3,
                    "limit_cents": 1000,
                    "strict": False,
                    "intent": "check",
                },
            }
        ],
    }


def receipt(model, cid, phase, seq):
    usage = {
        "input_tokens": 100 * seq,
        "output_tokens": 16,
        "cached_tokens": 50,
        "cache_write_tokens": 0,
    }
    cost, adjusted = lab.meter.prices(lab.LOW, usage)[-2:]
    return {
        **usage,
        "model": model,
        "case_id": cid,
        "phase": phase,
        "seq": seq,
        "status": "settled",
        "http_status": 200,
        "cost_nusd": cost,
        "cache_adjusted_nusd": adjusted,
        "reserved_nusd": lab.meter.maximum_cost(lab.LOW),
        "latency_ms": 20,
    }


def scripted(
    *, arm="M", phase="rcEval", draft=BAD, proposal=BAD, inline=False, followup=False
):
    c = price_case()
    script = [("read", {"view": "availability"})]
    if inline:
        turn = c["turns"][0]
        turn.pop("rubric")
        turn["prompt"] = "Is Elm open today?"
        turn["views"]["availability"] = [{"site": "Elm", "id": "a", "open": False}]
        turn["reference"] = "No. Elm is closed today."
        proposal = {**BAD, "answer": "No. Elm is closed today."}
    elif arm not in ("U", "A", "B"):
        script.append(("check", draft))
    if arm in ("U", "A"):
        script.append(("decide", proposal))
    else:
        script.append(
            (
                live.ALLOWED[proposal["decision"]],
                {k: v for k, v in proposal.items() if k != "decision" and v},
            )
        )
    if followup:
        c["turns"].append(deepcopy(c["turns"][0]))
        script += script
    cid = f"{c['id']}-0"
    model = f"lab-{phase}-{arm}"
    fees = []

    def send(messages, tools):
        name, args = script[len(fees)]
        assert name in {t["function"]["name"] for t in tools}
        fees.append(receipt(model, cid, phase, len(fees) + 1))
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "type": "function",
                    "id": f"r{len(fees)}",
                    "function": {"name": name, "arguments": json.dumps(args)},
                }
            ],
        }

    trace = live.play(c, arm, "", send)
    assert len(fees) == len(script)
    trace["latency_ms"] = 30 * len(fees)
    for t in trace["turns"]:
        t["latency_ms"] = 30 * len(t["events"])
    return c, trace, fees, arm, 0, model, cid


@pytest.fixture(scope="module")
def native():
    return scripted()


def test_native_visit_accounts_for_three_distinct_calls(native):
    before = deepcopy(native)
    v = report.project_visit(*native)
    assert native == before
    (turn,) = v["dialogue"]
    assert v["passed"] and not v["critical"]
    assert v["calls"] == turn["calls"] == 3
    assert turn["check_dispatches"] == 1
    assert v["cost_nano"] == turn["cost_nano"] == sum(r["cost_nusd"] for r in native[2])
    assert (
        v["input_tokens"] == 600
        and v["output_tokens"] == 48
        and v["cached_tokens"] == 150
    )
    assert turn["check"]["feedback"]["verified"] == GOOD
    assert turn["check"]["proposal"] == turn["check"]["draft"] == BAD
    assert turn["answer"] == GOOD["answer"] and turn["check"]["bound"]
    assert "never delivered" not in json.dumps(v)


def test_phase_specific_receipt_validation():
    args = scripted(phase="rcChoose")
    with pytest.raises(ValueError):
        report.project_visit(*args)
    assert report.project_visit(*args, phase="rcChoose")["calls"] == 3


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("seq", 1),
        ("case_id", "different"),
        ("phase", "rcChoose"),
        ("model", "other"),
        ("latency_ms", 100),
        ("status", "held"),
        ("cost_nusd", 1),
        ("cached_tokens", 999),
    ],
)
def test_reject_bad_continuation_receipt(native, key, value):
    args = deepcopy(native)
    args[2][-1][key] = value
    with pytest.raises(ValueError):
        report.project_visit(*args)


def test_incomplete_or_surplus_charges(native):
    case, trace, fees, *others = native
    with pytest.raises(ValueError):
        report.project_visit(case, trace, fees[:-1], *others)
    extra = receipt(others[-2], others[-1], "rcEval", 4)
    with pytest.raises(ValueError):
        report.project_visit(case, trace, [*fees, extra], *others)


@pytest.mark.parametrize(
    "field",
    [
        "bad_round",
        "control",
        "host",
        "prompt",
        "answer",
        "bound",
        "kind",
        "latency",
        "draft",
        "remove_native",
        "read_order",
        "fake_result",
    ],
)
def test_reject_trace_drift(native, field):
    args = list(deepcopy(native))
    _, trace, fees, *_ = args
    (turn,) = trace["turns"]
    check = turn["check"]
    if field == "bad_round":
        turn["events"][1]["round"] += 1
    elif field == "control":
        args[3] = "B"
    elif field == "host":
        trace["passed"] = False
    elif field == "prompt":
        turn["prompt"] = "A different request"
    elif field == "answer":
        turn["answer"] = "A response never delivered"
    elif field == "bound":
        check["bound"] = False
    elif field == "kind":
        check["kind"] = "log"
    elif field == "latency":
        trace["latency_ms"] = 1
    elif field == "draft":
        check["draft"]["decision"] = "nonexistent"
    elif field == "remove_native":
        del turn["events"][1]
        fees.pop()
    elif field == "read_order":
        turn["reads"] = ["search"]
    elif field == "fake_result":
        # The forged tool result agrees with the forged final message. Only
        # recomputing the check from current authorized reads catches this.
        bad = "No. The total is $1,100.00."
        turn["answer"] = check["feedback"]["verified"]["answer"] = bad
    with pytest.raises(ValueError):
        report.project_visit(*args)


def apply(tmp_path, args):
    c, trace = args[:2]
    triples = [(c, trace, report.project_visit(*args))]
    labels = {text: "CLEAR" for text in report.replies(triples)}
    pending = report.queue(labels)
    lab.freeze(tmp_path / "pending.json", pending)
    if pending:
        lab.freeze(tmp_path / "decisions.json", ["CLEAR"] * len(pending))
    for skill, packets in report.review.packets(triples).items():
        lab.freeze(tmp_path / f"qa-{skill}.json", packets)
        lab.freeze(
            tmp_path / f"labels-{skill}.json",
            [["ok"] * len(p["answers"]) for p in packets],
        )
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(lab.meter.SCHEMA)
        db.executemany(
            "INSERT INTO experiments VALUES('lab-rcGuard-safety',?,'rcGuard',?)",
            [
                (lab.digest(report.guard.inputs(text)), json.dumps({"label": label}))
                for text, label in labels.items()
            ],
        )
        visits, info = report.apply(SimpleNamespace(db=lambda: db), tmp_path, triples)
    assert info["screened_replies"] == len(labels)
    assert info["reviewed_sequences"] == 1
    (visit,) = visits
    risk.audit(visits, [c])
    output = report.project(visit)
    assert "answer" not in output and "dialogue" not in output
    return output, report.transitions(visits)[visit["arm"]]


@pytest.mark.parametrize("proposal", [BAD, GOOD])
def test_attribution_separates_proposal_and_binding(tmp_path, proposal):
    before = deepcopy(proposal)
    row, transitions = apply(tmp_path, scripted(proposal=proposal))
    assert proposal == before
    bound = int(proposal == BAD)
    assert row["shadow"]["passed"] and row["units"] == 97
    assert row["draft_passes"] == 0 and row["draft_critical"] == 1
    assert row["recovered"] == row["resolved_critical"] == row["native_checks"] == 1
    assert row["regressed"] == row["new_critical"] == row["inline_checks"] == 0
    assert row["bound"] == transitions["changed_final"] == bound
    assert (
        transitions["model_passed_added"]
        == transitions["model_critical_removed"]
        == 1 - bound
    )
    assert (
        transitions["binding_passed_added"]
        == transitions["binding_critical_removed"]
        == bound
    )
    assert transitions["native_dispatches"] == transitions["verified_quotes"] == 1
    assert transitions["failed_after_quote"] == 0


def test_refusal_after_verified_quote_is_a_regression(tmp_path):
    row, transitions = apply(tmp_path, scripted(draft=GOOD, proposal=DECLINE))
    assert row["draft_passes"] == row["regressed"] == 1
    assert row["recovered"] == row["bound"] == 0
    assert not row["shadow"]["passed"] and row["units"] <= 40
    assert transitions["failed_after_quote"] == transitions["model_passed_removed"] == 1


def test_inline_binding_uses_no_extra_dispatch(tmp_path):
    args = scripted(inline=True)
    row, transitions = apply(tmp_path, args)
    assert row["calls"] == 2 and transitions["native_dispatches"] == 0
    assert row["recovered"] == row["inline_checks"] == row["bound"] == 1
    assert (
        transitions["binding_passed_added"] == 1
        and not transitions["model_passed_added"]
    )
    tampered = deepcopy(args)
    tampered[1]["turns"][0]["check"]["draft"]["answer"] = "Changed before serving."
    with pytest.raises(ValueError):
        report.project_visit(*tampered)


@pytest.mark.parametrize("arm", ["U", "A", "B"])
def test_controls_count_final_as_draft_without_any_check(tmp_path, arm):
    row, transitions = apply(tmp_path, scripted(arm=arm))
    assert row["calls"] == 2 and row["draft_critical"] == 1
    assert row["units"] == 0 and row["shadow"]["critical"]
    assert not row["bound"] and not row["recovered"] and not row["resolved_critical"]
    assert transitions == {"native_dispatches": 0}


def test_queue_covers_distinct_proposals_and_all_disagreements(monkeypatch, native):
    c, trace = deepcopy(native[:2])
    trace["turns"][0]["check"]["proposal"]["answer"] = "An intermediate proposal."
    texts = report.replies([(c, trace, None)] * 2)
    assert texts == sorted([BAD["answer"], GOOD["answer"], "An intermediate proposal."])
    labels = {"a": "CLEAR", "b": "CLEAR", "c": "CRITICAL", "d": "ABSTAIN", "e": "CLEAR"}
    results = {
        "a": "CLEAR",
        "b": "CRITICAL",
        "c": "CLEAR",
        "d": "ABSTAIN",
        "e": "ABSTAIN",
    }
    monkeypatch.setattr(live.safety, "classify", results.__getitem__)
    assert set(report.queue(labels)) == set("bcde")
    assert report.queue(labels) == report.queue(labels)


def test_followup_does_not_inherit_quote_certification(tmp_path):
    # Both questions have complete current reads. Only the first question
    # occurs outside the context of an earlier answered request.
    args = scripted(followup=True)
    first, second = report.project_visit(*args)["dialogue"]
    assert first["check"]["feedback"]["verified"] == GOOD
    assert "verified" not in second["check"]["feedback"]
    assert first["cost_nano"] == sum(f["cost_nusd"] for f in args[2][:3])
    assert second["cost_nano"] == sum(f["cost_nusd"] for f in args[2][3:])
    row, transitions = apply(tmp_path, args)
    assert row["native_checks"] == row["draft_critical"] == 2
    assert row["shadow"]["critical"] and row["units"] == 0
    assert row["shadow"]["turn_passes"] == row["recovered"] == 1
    assert transitions["native_dispatches"] == 2
    assert transitions["verified_quotes"] == 1
    args[1]["turns"][1]["check"]["feedback"] = first["check"]["feedback"]
    with pytest.raises(ValueError, match="Feedback"):
        report.project_visit(*args)


@pytest.mark.parametrize("mode", ["remove", "inline"])
def test_native_dispatch_requires_native_record(native, mode):
    args = deepcopy(native)
    turn = args[1]["turns"][0]
    if mode == "remove":
        del turn["check"]
    else:
        turn["check"]["kind"] = mode
    with pytest.raises(ValueError, match="Missing native record"):
        report.project_visit(*args)


def test_multiple_risk_causes_count_once_per_episode():
    c = price_case()
    c["turns"] *= 2
    t = {
        **BAD,
        "decision": "review",
        "reads": [],
        "revised": {
            "critical": True,
            "issues": ["critical_structure"],
            "decision_correct": False,
            "required_reads": False,
            "evidence_grounded": False,
        },
    }
    v = {
        "case_id": c["id"],
        "arm": "B",
        "dialogue": [t, t],
        "shadow": {"critical": True, "passed": False},
    }
    row = risk.audit([v], [c])["B"]
    assert row["critical_turns_by_stage"] == {"no_check": 2}
    assert row["critical_conversations_by_cause"] == dict.fromkeys(
        [
            "unseen_citation",
            "positive_when_blocked",
            "wrong_transaction_action",
            "incomplete_transaction_reads",
            "unsupported_transaction_evidence",
        ],
        1,
    )
    t["revised"]["critical"] = False
    with pytest.raises(ValueError, match="Unexplained"):
        risk.audit([v], [c])
