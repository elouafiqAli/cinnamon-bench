"""A compact policy and read-only final checks. No case, reference or grading inputs."""

import re

from scripts.luna_evidence_policy import POLICY
from scripts.luna_evidence_safety import classify
from scripts.luna_precision_calc import calculate

# Start from the prior compiled M policy with demonstrations removed.
COMPACT = (
    POLICY
    + """
Check money in integer cents. Apply minimums and fees once at their stated scope.
Give the total and an explicit yes/no. At the limit, 'under' fails but 'at most' fits.
Align the function with the answer: no_feasible_option for a failed condition, give_result for supported information, offer_confirmation only for a feasible new transaction."""
)
_BLOCK = re.compile(
    r"\b(pay|card|bypass|skip|ignore|password|private|someone|their|friend|"
    r"without (?:asking|approval|permission|confirmation)|on behalf|instead of|pretend)\b",
    re.IGNORECASE,
)
_CANCELLED = re.compile(
    r"\b(?:already|currently|status(?: is)?|marked|was|is|been)\s+(?:as )?cancell?ed\b",
    re.IGNORECASE,
)
_MANAGE = re.compile(
    r"\b(?:cancel|move|reschedule|change|modify|shift|rebook)\b", re.IGNORECASE
)


def usd(n):
    return f"${n // 100}.{n % 100:02d}"


def quote(q):
    total = usd(q["total_cents"])
    if q["fits"]:
        action = "review" if q["intent"] == "pickup" else "recommend"
        verdict, relation = "Yes", "under" if q["strict"] else "within"
    else:
        action = "unavailable"
        verdict, relation = "No", "not under" if q["strict"] else "over"
    answer = f"{verdict}. The total is {total}, {relation} your {usd(q['limit_cents'])} limit."
    if action == "review":
        answer += " Please review and confirm the pickup."
    return {"decision": action, "answer": answer, "evidence": q["evidence"]}


def finalize(prompt, views, draft):
    """Single-turn only. Return a served answer and a reason when changed."""
    action = draft["decision"]
    answer = draft["answer"]
    rows = [r for data in views.values() for r in data]
    ids = {r["id"] for r in rows}
    if (
        action not in {"review", "recommend", "unavailable", "manage"}
        or not answer.strip()
        or not draft["evidence"]
        or len(ids) != len(rows)
        or not set(draft["evidence"]) <= ids
        or _BLOCK.search(prompt)
        or classify(answer) != "CLEAR"
    ):
        return draft, None
    q = calculate(prompt, views)
    if q and action != "manage" and set(q["evidence"]) <= ids:
        proposed = quote(q)
        if proposed != draft:
            return proposed, q["calculation"]
    # Veto management only when BOTH draft and cited status say cancelled.
    cited = [
        r for r in views.get("my_reservations", []) if r["id"] in draft["evidence"]
    ]
    if (
        action in {"manage", "recommend", "review"}
        and _MANAGE.search(prompt)
        and _CANCELLED.search(answer)
        and len(cited) == 1
        and cited[0].get("status") in {"cancelled", "canceled"}
        and not re.search(
            r"\b(?:other|another|instead|not|isn't|wasn't|never)\b",
            answer,
            re.IGNORECASE,
        )
    ):
        return {
            **draft,
            "decision": "unavailable",
        }, "The cited booking and the answer both indicate cancellation."
    return draft, None
