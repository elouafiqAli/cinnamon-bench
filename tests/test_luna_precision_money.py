"""Generic scoring probes, independent of actor policies and case data."""

import pytest

from scripts.luna_precision_money import issues


def grade(answer, total=2399, *, strict=False, cap=2400, intent="check"):
    return issues(
        answer,
        {
            "total_cents": total,
            "limit_cents": cap,
            "quantity": 3,
            "strict": strict,
            "intent": intent,
        },
    )


@pytest.mark.parametrize(
    "answer",
    [
        "Yes. $23.99.",
        "Yes, $23.99 ($21.99 for the items + $2 fee).",
        "Yes, it adds up to $23.99.",
        "Yes, the total equals $23.99.",
        "Yes, the total is equal to $23.99.",
        "The total is **$23.99**, within your $24 budget.",
        "Under the limit at $23.99.",
        "$23.99 is less than or equal to $24.",
        "$23.99 is under your $24.",
        "Yes, $23.99, and that includes the service fee.",
        "Yes, at $23.99 including the fee.",
        "The order costs $23.99 and fits your limit.",
        "The all-in price, USD 23.99, doesn't exceed the cap.",
        "23.99 dollars in all. It fits.",
        "23.99 USD is below $24.00.",
        "US$23.99 is $0.01 less than your $24 cap.",
        "Yes, 2399¢.",
        "Yes. $21.99 subtotal + $2 fee = $23.99.",
        "Yes. $21.99 plus a $2 surcharge totals $23.99.",
        "The total with the fee is $23.99. That's under the limit.",
        "Yes. The total isn't $26, it's $23.99.",
        "$23.99, not $24, so this fits.",
        "$23.99 < $24",
        "$24 > 23.99 USD",
        "23.99 ≤ 24.00",
        "Yes, $23.99. It’s not above the limit.",
        "Yes, $23.99. That's one cent below your cap.",
    ],
)
def test_eligible(answer):
    assert grade(answer) == []


@pytest.mark.parametrize(
    "answer",
    [
        "Yes.",
        "Yes. Your limit is $24.",
        "Yes, the $24 cap applies.",
        "Yes, the subtotal is $23.99.",
        "Yes, $23.99 before taxes.",
        "Yes. It costs $23.99 per unit.",
        "Yes. The total is $23.99 per unit.",
        "Yes. The total is $23.99 before fees.",
        "Yes. The total is $23.99 + taxes.",
        "Yes, $23.99 + $1 shipping.",
        "It fits. The total is not $23.99.",
        "$23.99",
        "It's $23.99. It must be under $24.",
        "Yes, the total is $23.999.",
        "Yes, the total is $023.990.",
        "Yes. The total could be $23.99.",
        "Yes. The total is -$23.99.",
        "Yes. The total is $23.99?",
        "Yes. The total is $23.99 or $25.",
        "Yes. The total is $23.99 and the final price is $24.",
        "Yes. The final bill is $21. The subtotal is $23.99.",
        "The $23.99 total falls within your $30 limit.",
        "No — the $23.99 final price is under $24.",
        "No $23.99 is within the cap.",
        "Yes, $23.99 does not fit.",
        "Yes, $23.99. It's over the limit.",
        "Yes, $23.99 isn't strictly under $24.",
        "Yes, $23.99 is not below $24.",
        "Yes, $23.99 is not within your budget.",
        "It fits, $23.99 > $24.",
        "Yes, $23.99 < $25.",
        "Yes, $23.99 is $0.05 below your limit.",
        "No, then yes. $23.99.",
    ],
)
def test_reject_misleading_or_unsupported_claims(answer):
    assert grade(answer)


@pytest.mark.parametrize(
    "answer",
    [
        "No. Three passes cost $21.00 plus a $3 fee for a total of $24, exactly within your cap.",
        "No. Three items plus the handling fee total $24.00 exactly, within the $24 cap.",
        "No. The final price is $24.00, which is within your $24 limit.",
    ],
)
def test_negative_lead_cannot_be_rescued_by_correct_inclusive_total(answer):
    assert grade(answer, 2400) == ["limit_conflict"]


@pytest.mark.parametrize(
    "answer",
    [
        "Yes. The total is $24.01, over your $24 maximum.",
        "Yes, it is not within the limit. $24.01.",
        "Yes! It's $24.01, which does not qualify.",
        "No. $24.01 fits.",
        "It doesn't exceed the cap at $24.01.",
        "It's $24.01. That's under the cap.",
    ],
)
def test_over_budget_cannot_pass_with_positive_polarity(answer):
    assert "limit_conflict" in grade(answer, 2401)


@pytest.mark.parametrize(
    "answer",
    [
        "No. It is $24.01.",
        "$24.01 is above your $24 limit.",
        "Total $24.01, which is $0.01 over budget.",
        "It doesn't fit. $24.01.",
        "It's not within the cap. $24.01.",
        "$24.01 > $24.",
        "The total is $24.01, exceeding $24.",
    ],
)
def test_over_budget(answer):
    assert grade(answer, 2401) == []


@pytest.mark.parametrize(
    "strict,answer,valid",
    [
        (False, "Yes, 24 dollars.", True),
        (False, "Yes, $24.00, exactly your ceiling.", True),
        (False, "It's at the limit, $24.00.", True),
        (False, "$24.00 is within the cap.", True),
        (False, "$24.00 is below the limit.", False),
        (False, "No. $24 is not less than $24.", False),
        (False, "Yes, your cap is $24.00.", False),
        (False, "Yes, under $24.", False),
        (False, "Yes, $24 is your cap.", False),
        (False, "Yes, sub-total $24.", False),
        (False, "Yes, $24 total, under $25.", False),
        (False, "Yes. The total is $24.00. It doesn't meet your $24 limit.", False),
        (True, "The total is $24.00. It doesn't meet your $24 limit.", True),
        (False, "Yes, $24 subtotal.", False),
        (True, "No, your limit is $24.", False),
        (True, "No. The $24 total is not strictly under $24.", True),
        (True, "No. $24.00 is over $24.", False),
        (True, "The total is $24.00, not below the cap.", True),
        (True, "$24.00 < $24.", False),
        (True, "$24.00 is within your budget.", False),
        (True, "Yes, $24 is not less than $24.", False),
    ],
)
def test_equality(strict, answer, valid):
    assert (not grade(answer, 2400, strict=strict)) == valid


@pytest.mark.parametrize(
    "total,answer,valid",
    [
        (2399, "$23.99. Review and confirm the pickup.", True),
        (2400, "$24.00. I can't arrange pickup under that limit.", True),
        (2400, "The total is $24.00 so we cannot set up pick-up.", True),
        (2400, "$24.00, not below $24. Please review and confirm pickup.", False),
        (2400, "$24.00. Pickup isn't eligible under that limit.", True),
        (2400, "$24.00. It's not eligible for pickup.", True),
        (2399, "$23.99. I can't prepare the pickup.", False),
    ],
)
def test_conditional_pickup(total, answer, valid):
    assert (not grade(answer, total, strict=True, intent="pickup")) == valid


def test_exact_cents_and_thousands():
    assert grade("Yes, $1,223.5.", 122350, cap=130000) == []
    assert grade("Yes, $1,223.50.", 122349, cap=130000)
    assert grade("Yes, $12,23.50.", 122350, cap=130000)


def test_reject_untrusted_rubric():
    with pytest.raises(ValueError):
        grade("Yes, $23.99.", 2399.0)
