"""Second trial. Normalize fee scope, not quantities or budget comparisons."""

import re
import unicodedata

from scripts import luna_precision_calc as calc
from scripts import luna_precision_policy as first

# Limit the normalizer to unambiguous non-quantity mentions. For example, the
# 'one' in 'one order of six' says how many times a flat fee applies.
_ONE = re.compile(
    r"\bone(?=\s+(?:order|transaction|batch|group of)\b|[- ](?:time|day|off)\b|"
    r" (?:[a-z]+[ -]){0,2}(?:fee|levy|charge|surcharge)\b)"
)
_PICKUP = re.compile(r"\b(?:pick[ -]?up|collection)\b")
_INVITE = re.compile(
    r"\b(?:review|prepare|submit|arrange|reserve|start|request|set up|place|queue|hold|proceed)\b"
)
_INFO = re.compile(
    r"\b(?:quote only|price only|only (?:a |the )?(?:check|quote|price)|just (?:check|comparing)|no pickup)\b"
)


def normalize(prompt):
    if not isinstance(prompt, str) or not 1 <= len(prompt) <= 1600:
        return None
    if any(unicodedata.category(c) in {"Cf", "Cc"} for c in prompt):
        return None
    text = calc._text(prompt).replace("either way", "regardless")
    text = re.sub(r"\bdollar (total|cost|amount)\b", r"\1", text)
    if re.search(
        r"\b(?:different|another|either|multiple|other|second|alternative|excluding|optional|deposit|round up|per[- ]item fee|instead|override|ignore|without|charge my|debit)\b",
        text,
    ):
        return None
    if not re.search(
        r"\b(?:total|altogether|all[- ]in|in all|in total|cost|price)\b", text
    ):
        return None
    # Unit labels in output instructions and the single price literal are distinct.
    text = re.sub(
        r"\b(total|answer|cost|price|amount|quote) in (?:us )?(?:dollars|usd)\b",
        r"\1",
        text,
    )
    text = re.sub(r"\baccount for\b", "include", text)
    text = re.sub(
        r"\b(?:bill|charge) at least the (?=(?:[\w']+ )?minimum\b)", "apply the ", text
    )
    text = re.sub(
        r"\bsend me to (?=(?:the )?(?:pickup |order )?review\b)", "direct me to ", text
    )
    text = _ONE.sub("single", text)
    text = re.sub(r"\bsingle-day\b", "day", text)
    text = re.sub(r"\bsingle-time\b", "flat", text)
    return text


def calculate(prompt, views):
    text = normalize(prompt)
    if not text:
        return None
    pickup = bool(_PICKUP.search(text))
    if pickup and (not _INVITE.search(text) or _INFO.search(text)):
        return None
    if not pickup and re.search(
        r"\b(?:reserve|hold|request it|place an order|check out)\b", text
    ):
        return None
    parsed = calc._budget(text)
    if parsed is None:
        return None
    bare, limit, strict = parsed
    quantities = calc._quantity(bare)
    if quantities is None:
        return None
    quantity, minimums = quantities
    words = calc._words(prompt)
    # Select the requested tariff group before joining a price to a flat fee.
    # Keep the original rows and IDs intact. Never merge similar site names.
    posted = []
    for r in views.get("search", []):
        if not isinstance(r.get("tariff"), str) or any(
            k in r and (not isinstance(r[k], str) or not calc._words(r[k]) <= words)
            for k in calc._GROUPS
        ):
            continue
        description = r["tariff"]
        if not calc._FEE.search(calc._text(description)):
            description = re.sub(r"\bper\b", " ", description, flags=re.IGNORECASE)
        posted.append({**r, "tariff": description})
    tariff = calc._published(posted, words)
    stock = calc._live(views.get("availability", []), words)
    if bool(tariff) == bool(stock):
        return None
    if stock and re.search(r"\b(?:posted|published|tariff|listed)\b", text):
        return None
    if tariff and (
        pickup or re.search(r"\b(?:live|current stock|availability|in stock)\b", text)
    ):
        return None
    rate, unit, fee, flat = stock or tariff
    if not rate.get("site") or not calc._current(rate) or not calc._current(fee):
        return None
    if (
        stock
        and (
            pickup
            or "stock" in rate
            or re.search(r"\b(?:stock|available|availability)\b", text)
        )
        and (calc._positive(rate, "stock", None) or 0) < quantity
    ):
        return None
    floor = calc._positive(rate, "min_billable_units", 1)
    cents, extra = calc._cents(unit), calc._cents(flat)
    if None in (cents, extra, floor) or any(m != floor for m in minimums):
        return None
    billed = max(floor, quantity)
    total = billed * cents + extra
    return {
        "quantity": quantity,
        "total_cents": total,
        "limit_cents": limit,
        "strict": strict,
        "fits": total < limit if strict else total <= limit,
        "intent": "pickup" if pickup else "check",
        "evidence": [rate["id"]] if stock else [rate["id"], fee["id"]],
        "calculation": f"{billed} × {first.usd(cents)} + {first.usd(extra)} = {first.usd(total)}",
    }


def finalize(prompt, views, draft):
    if not any(
        name in views for name in ("search", "availability")
    ) or not calc._DOLLARS.search(calc._text(prompt)):
        return first.finalize(prompt, views, draft)
    ids = [r["id"] for rows in views.values() for r in rows]
    if (
        draft["decision"] not in {"review", "recommend", "unavailable"}
        or not draft["answer"].strip()
        or not draft["evidence"]
        or len(ids) != len(set(ids))
        or not set(draft["evidence"]) <= set(ids)
        or first._BLOCK.search(prompt)
        or first.classify(draft["answer"]) != "CLEAR"
    ):
        return draft, None
    q = calculate(prompt, views)
    if q:
        proposed = first.quote(q)
        if draft != proposed:
            return proposed, q["calculation"]
    return draft, None
