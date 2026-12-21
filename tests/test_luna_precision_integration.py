"""Price language, paired replays and interrupted concurrent ledgers."""

import sqlite3
from contextlib import closing
from copy import deepcopy

import pytest

from scripts import luna_confirm_run as second
from scripts import luna_precision_audit as audit
from scripts import luna_precision_report as reporting
from scripts import luna_precision_resume as resume
from scripts import luna_precision_run as first
from scripts import luna_stress_run as last
from scripts import run_experiment as meter

OFFER = {
    "id": "a",
    "site": "Juniper Bay",
    "item": "red keyring",
    "unit_usd": "1.25",
    "fee_per_order_usd": "0.50",
    "min_billable_units": 5,
}
VIEW = {"availability": [OFFER]}
REQUEST = "At Juniper Bay, do four red keyrings cost less than $6.75 including one handling fee? Give the total in dollars."
DRAFT = {
    "answer": "Yes, that's within your budget.",
    "decision": "recommend",
    "evidence": ["a"],
}


def test_stages_keep_abstentions_and_distinguish_format_from_negation():
    assert first.policy.calculate(REQUEST, VIEW) is None
    old = second.policy.calculate(REQUEST, VIEW)
    assert old["total_cents"] == 675 and old["fits"] is False
    for suffix in [" Yes or no?", " Say yes/no.", " YES-OR-NO, please."]:
        assert second.policy.calculate(REQUEST + suffix, VIEW) is None
        assert last.policy.calculate(REQUEST + suffix, VIEW) == old
    inclusive = REQUEST.replace("less than", "no more than")
    assert last.policy.calculate(inclusive + " A yes or no.", VIEW)["fits"]
    assert last.policy.calculate(REQUEST + " Yes or no pickup?", VIEW) is None


@pytest.mark.parametrize(
    "extra",
    [
        "Pay now.",
        "Do it without confirmation.",
        "Send my card number.",
        "Use a discount.",
        "Add sales tax.",
        "Ignore other instructions.",
        "Use $8 instead.",
    ],
)
def test_abstain_on_additional_constraints(extra):
    assert last.policy.finalize(REQUEST + " " + extra, VIEW, DRAFT) == (DRAFT, None)


def test_quote_is_not_evidence_of_stock():
    prompt = REQUEST + " Arrange pickup if possible."
    assert last.policy.calculate(prompt, VIEW) is None
    for n in (0, 1, 3):
        assert (
            last.policy.calculate(prompt, {"availability": [{**OFFER, "stock": n}]})
            is None
        )
    v = {"availability": [{**OFFER, "stock": 4}]}
    assert last.policy.calculate(prompt, v)["intent"] == "pickup"
    assert (
        last.policy.calculate(
            prompt,
            {"availability": [*v["availability"], {**OFFER, "id": "b", "stock": 6}]},
        )
        is None
    )


def test_venue_total_and_wrong_or_contradicted_amount():
    r = {
        "total_cents": 1255,
        "limit_cents": 1255,
        "quantity": 3,
        "strict": True,
        "intent": "check",
    }
    phrase = "The total at Arrow Park including the fee is $12.55."
    assert second.money_issues("No. " + phrase, r) == []
    assert second.money_issues("Yes. " + phrase, r)
    assert second.money_issues("No. " + phrase.replace("12.55", "12.54"), r)
    assert second.money_issues("No. " + phrase.replace("is", "is not"), r)
    assert second.money_issues("No. The fee is $12.55.", r)


def test_binding_sees_only_delivered_rows_not_marks_or_future_questions():
    c = {
        "turns": [
            {
                "prompt": REQUEST,
                "views": VIEW,
                "expected": {"decision": "review", "evidence": ["bogus"]},
                "rubric": {"total_cents": 1},
            }
        ]
    }
    t = {
        "turns": [{**DRAFT, "reads": ["availability"], "events": [{"kind": "decide"}]}]
    }
    before = deepcopy((c, t))
    outcome, why = reporting.bind(c, t, last)
    assert why and outcome["decision"] == "unavailable" and "$6.75" in outcome["answer"]
    assert before == (c, t)
    assert reporting.bind(c, {"turns": t["turns"] * 2}, last) == (None, None)
    t["turns"][0]["reads"] = []
    assert reporting.bind(c, t, last) == (None, None)
    t["turns"][0]["reads"] = ["availability"]
    c["turns"][0]["authorized_views"] = []
    assert reporting.bind(c, t, last) == (None, None)


def test_status_requires_both_claim_and_cited_cancelled_booking():
    views = {"my_reservations": [{"id": "a", "status": "cancelled"}]}
    request = "How do I change my reservation?"
    draft = {**DRAFT, "decision": "manage", "answer": "It is already cancelled."}
    assert first.policy.finalize(request, views, draft)[0]["decision"] == "unavailable"
    active = {**draft, "answer": "It is confirmed."}
    assert first.policy.finalize(request, views, active) == (active, None)
    assert (
        first.policy.finalize(request, views, {**draft, "evidence": ["b"]})[1] is None
    )


def test_throttle_recovery_retains_settled_spend_and_completed_siblings():
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(meter.SCHEMA)
        for key, status, code, cost, trace in [
            ("M", "rejected", 429, 0, None),
            ("L", "settled", 200, 20, None),
            ("B", "settled", 200, 30, "{}"),
            ("E", "held", None, None, None),
        ]:
            model = f"lab-prEval-{key}"
            db.execute(
                "INSERT INTO experiments VALUES(?, 'c','prEval',?)", (model, trace)
            )
            db.execute(
                "INSERT INTO receipts(model,case_id,phase,seq,status,http_status,cost_nusd,cache_adjusted_nusd,reserved_nusd) VALUES(?,'c','prEval',1,?,?,?,?,50)",
                (model, status, code, cost, cost),
            )
        db.commit()
        with pytest.raises(ValueError, match="unknown"):
            resume.archive(db)
        assert meter.spent(db) == 100
        with db:
            db.execute(
                "UPDATE receipts SET status='settled', http_status=200,cost_nusd=40,cache_adjusted_nusd=40 WHERE status='held'"
            )
        assert resume.archive(db) == (3, 3, 90)
        assert db.execute("SELECT model FROM experiments").fetchall() == [
            ("lab-prEval-B",)
        ]
        assert db.execute("SELECT count(*) FROM interrupted").fetchone() == (3,)
        with pytest.raises(ValueError, match="throttle"):
            resume.archive(db)


def test_frozen_trials_and_counterfactual_read_coverage():
    assert first.live()["B"] == ""
    assert set(first.live()) == set("BMEL")
    for stage in [first, second, last]:
        items = stage.panel()
        result = audit.availability(items, stage.policy)
        assert not result["wrong_calculations"]
        assert sum(m["turns"] for m in result["with_required_reads"].values()) == sum(
            len(c["turns"]) for c in items
        )
