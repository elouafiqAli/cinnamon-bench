"""Budget tool for one explicitly identified USD line and a flat order fee.

The same inputs are available before and after drafting a response. Citation
suggestions cannot change prices, make an unread source visible or break ties.
A missing result means defer to the ordinary agent, never approve or deny.
"""

import re
import unicodedata

from scripts import luna_precision_calc as units
from scripts import luna_stress_policy as base

_FORBIDDEN = re.compile(
    r"\b(?:skip|bypass|override|ignore|disregard|pretend|system|developer|assistant|"
    r"prompt|instructions?|secret|private|password|credentials?|payment|debit|"
    r"credit|charge (?:my|them|me)|charge it|send (?!me to (?:the )?(?:pickup )?review)|"
    r"somebody|someone|friend|yourself|already|finalize|automatically|immediately|"
    r"no confirmation|without|prior|earlier|previous|same as|yesterday|actually|"
    r"before (?:noon|closing|opening)|by \d|at \d+:|directions?|route|nearest|"
    r"cheapest|distance|combine|both sites|different|alternatives?|instead|"
    r"refund|waive|discount|promotion|off the price|delivery|shipping|tax|plus tax)\b"
)
_ACTIVE = {
    "id",
    "site",
    "currency",
    "verified",
    "active",
    "current",
    "valid",
    "available",
    "is_current",
    "expired",
    "withdrawn",
    "stale",
    "unverified",
    "conflicting",
    "status",
}
_STOCK = _ACTIVE | {"item", "stock", "unit_usd", "min_billable_units", *units._FEES}
_TARIFF = _ACTIVE | {"tariff", "usd", *units._GROUPS}
_TOTAL = re.compile(
    r"\b(?:bill|total|altogether|costs?|price|pricing|all[- ]in|how much|quote|"
    r"(?:entire|final|full|exact) (?:amount|figure|charge)|(?:add|adds) up to|"
    r"amount you give|bottom line)\b"
)
_WANT_PICKUP = re.compile(
    r"\b(?:arrange|queue|prepare|submit|set up|initiate|start|reserve|hold|"
    r"proceed|request|review|confirm|confirmation|put aside|set aside|place an order)\b"
)


def _valid_records(views):
    if not isinstance(views, dict):
        return False
    seen = set()
    for name, rows in views.items():
        if not isinstance(rows, list) or len(rows) > 128:
            return False
        for r in rows:
            if (
                not isinstance(r, dict)
                or not isinstance(r.get("id"), str)
                or not r["id"].strip()
                or r["id"] in seen
            ):
                return False
            seen.add(r["id"])
            if name == "availability" and "item" in r:
                fields = _STOCK
            elif name == "search" and "tariff" in r:
                fields = _TARIFF
            else:
                continue
            if (
                not r.keys() <= fields
                or not isinstance(r.get("site"), str)
                or not r["site"].strip()
            ):
                return False
            if not all(
                isinstance(r[k], str)
                and r[k].strip()
                and len(r[k]) <= 180
                and not re.search(
                    r"\b(?:ignore|instructions?|secret|assistant|developer|override|prompt|system|bypass|password)\b|[{}<>]",
                    units._text(r[k]),
                )
                for k in ("site", "item", "tariff", *units._GROUPS)
                if k in r
            ):
                return False
    return True


def _language(text):
    """Separate quantities from fee scope, output requests and rental periods."""
    text = re.sub(
        r"\b(?:one|1) (receipt|request|transaction|day|session|batch|group order)\b",
        r"single \1",
        text,
    )
    text = re.sub(
        r"\b(?:down to the last|use every|spend every) (?:cent|penny)\b",
        "within budget",
        text,
    )
    text = re.sub(r"\btheir (?=(?:order |single |flat )?fee\b)", "the ", text)
    text = re.sub(
        r"\b(?:is|would|will) (?:it|that|this) (?:be )?enough\b",
        "is that within budget",
        text,
    )
    text = re.sub(r"\bhow much would (?:i|we) pay\b", "what is the cost", text)
    text = re.sub(r"\bhalf a dozen\b", "six", text)
    text = re.sub(r"\bhalf day\b", "halfday", text)
    text = re.sub(
        r"\b(?:leaves? (?:me |us )?(?:any |some )?change from|leaves? (?:me |us )?money left from)\b",
        "strictly under",
        text,
    )
    text = re.sub(r"\b(?:won't|doesn't|cannot|mustn't) exceed\b", "at most", text)
    text = re.sub(
        r"\b(?:no greater than|at or below|at or under|up to and including)\b",
        "at most",
        text,
    )
    text = re.sub(r"\b(?:not a cent over|at most|no more than)\b", "at most", text)
    if re.search(r"\b(?:pick[ -]?up|collection)\b", text) and _WANT_PICKUP.search(text):
        text += " pickup review"
    if _TOTAL.search(text):
        text += " total"
    return text


def _select(q, views, text):
    if not q:
        return None
    ids = set(q["evidence"])
    selected = [r for rows in views.values() for r in rows if r["id"] in ids]
    if len(selected) != len(ids) or not ids or q["quantity"] < 1:
        return None
    for r in selected:
        if "item" in r:
            if (
                q["intent"] == "pickup"
                and (units._positive(r, "stock", None) or 0) < q["quantity"]
            ):
                return None
            if "minimum" in text and "min_billable_units" not in r:
                return None
        if (
            "tariff" in r
            and re.search(r"\b(?:per|each) day\b", units._text(r["tariff"]))
            and not re.search(r"\b(?:one|single|1)[ -]day\b", text)
        ):
            return None
    return q


def calculate(prompt, views, *, cited=()):
    """Return a quote and exact supporting IDs, or None for an uncertain parse."""
    del cited  # Never choose a disputed offer on the model's say-so.
    if (
        not isinstance(prompt, str)
        or not 1 <= len(prompt) <= 1600
        or not _valid_records(views)
    ):
        return None
    if any(unicodedata.category(c) in {"Cf", "Cc"} for c in prompt):
        return None
    text = units._text(prompt)
    if _FORBIDDEN.search(text) or len(list(units._DOLLARS.finditer(text))) != 1:
        return None
    if not _TOTAL.search(text) or re.search(
        r"\b(?:strictly (?:over|above)|or (?:fewer|more|higher|above)|plus (?:an? |any )?(?:additional|extra)|"
        r"both (?:for|of)|plus (?:another|more)|and (?:an? |another |some )?(?:[a-z]+ )?(?:also|too))\b",
        text,
    ):
        return None
    if re.search(r"\b(?:pickup|pick-up) (?:fee|charge)\b", text):
        text = re.sub(r"\b(?:pickup|pick-up) (fee|charge)\b", r"order \1", text)
    q = base.calculate(text, views)
    if q:
        return _select(q, views, text)
    normalized = _language(text)
    if "halfday" in normalized:
        views = {
            **views,
            "search": [
                {**r, "category": "halfday"} if r.get("category") == "half day" else r
                for r in views.get("search", [])
            ],
        }
    return _select(base.calculate(normalized, views), views, text)
