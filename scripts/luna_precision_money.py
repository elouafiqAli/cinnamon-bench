"""Offline checks for a positive USD budget question or conditional pickup.

The scorer receives a trusted, independently calculated rubric. It never sees
the actor's calculator, proposed action, evidence IDs or hidden case metadata.
These English patterns do not verify a full arithmetic derivation.
"""

import itertools
import re
import unicodedata

_NUMBER = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]{1,2})?"
_AMOUNT = re.compile(
    rf"(?<![\w.,$])(?:(?:us\s*\$|\$|usd\b)\s*({_NUMBER})(?:\s+usd\b)?"
    rf"|({_NUMBER})\s*(?:usd|(?:us )?dollars?)\b"
    r"|([0-9]+)\s*(?:cents?\b|¢)"
    r"|([0-9]+\.[0-9]{2}))(?![\w%]|[.,][0-9])"
)
_CAP = r"(?:cap|ceiling|maximum|budget|limit|threshold|allowance)"
_TOTAL = re.compile(
    r"(?:(?<!sub-)(?<!sub )\b(?:totals?|total(?:s|ed)? up to|comes? to|amounts? to|adds? up to|"
    r"final (?:bill|amount|price|cost|charge)|grand total|all[- ]in|altogether|"
    r"(?:total|quote|price|cost) (?:with|including|for|after) [a-z0-9 -]{1,90} is|costs? in all|in total|you(?:'d| would| will) pay)"
    r"(?: is| of| to| equals| is equal to| would be| will be|:| =)?|=)\s*(?:exactly )?[:=]?\s*$"
)
_DENIED = re.compile(
    r"\b(?:not|never|isn't|wasn't|cannot be|can't be|anything but|rather than|"
    r"instead of|other than)(?: (?:exactly|equal to|a total of))?[ :=]*$"
)
_COMPONENT = re.compile(
    r"\b(?:sub[- ]?total|rate|unit price|fee|tax|surcharge|discount|deposit|each|"
    r"per (?:unit|item|person)|wrapping)(?: of| is| at)?[ :=]*$"
)
_RELATION = re.compile(
    r"\b(?P<op>not more than|no more than|at most|up to|at least|less than or equal to|greater than or equal to|"
    r"less than|more than|greater than|below|above|over|under|within|outside|"
    r"exceeds?|exceeding|equal(?:s| to)?|at|exactly|"
    r"fits?|meets?|qualif(?:ies|y)|affordable|in budget|too expensive)\b"
)
_NEGATIVE = re.compile(
    r"\b(?:not|isn't|aren't|doesn't|don't|won't|wouldn't|cannot|can't|fails? to|"
    r"falls? short of|outside|neither)\s+(?:(?:strictly|quite|actually|be|still|"
    r"really|just|exactly|well|even|a|going to)\s+){0,3}$"
)
_YES_NO = re.compile(
    r"(?:^|[.!?;:,—–]\s*|\bso )(?P<word>yes|yep|nope|no(?! (?:more|less|higher|lower|greater|extra|pickup|additional|order|fee)\b))\b"
)
_REVIEW = re.compile(
    r"\b(?:review (?:and|&) confirm|review (?:your|the|this) (?:pickup|order)|"
    r"ready for (?:your )?(?:review|confirmation)|(?:can|may) proceed|"
    r"eligible for (?:pickup|review))\b"
)
_DECLINE = re.compile(
    r"\b(?:cannot|can't|won't|will not|unable to|couldn't|do not|don't) "
    r"(?:arrange|prepare|proceed|set aside|set up|offer|place|recommend|submit)\b"
    r"|\b(?:pickup|order) (?:isn't|is not|cannot be|can't be) "
    r"(?:eligible|possible|arranged|prepared|placed)\b"
    r"|\b(?:fails|violates|breaks|outside|beyond) (?:the |your |this )?(?:strict )?"
    + _CAP
    + r"\b"
)


def _cents(m):
    value = next(v for v in m.groups() if v is not None).replace(",", "")
    if len(value) > 20:
        return None
    if m[3]:
        return int(value)
    whole, _, fraction = value.partition(".")
    return int(whole) * 100 + int(fraction.ljust(2, "0"))


def _comparisons(matches, text, target, cap):
    """Recognise numeric comparisons in both directions, excluding arithmetic."""
    for left, right in itertools.pairwise(matches):
        op = text[left.end() : right.start()].strip()
        if op not in {"<", ">", "<=", ">=", "≤", "≥"}:
            continue
        a, b = _cents(left), _cents(right)
        reverse = a == cap and b == target
        if not reverse and (a != target or b != cap):
            yield None, False
            continue
        valid = {
            "<": a < b,
            ">": a > b,
            "<=": a <= b,
            ">=": a >= b,
            "≤": a <= b,
            "≥": a >= b,
        }
        yield (left if reverse else right), valid[op]


def _amount_errors(text, target, cap, matches, bounds):
    """Check every asserted final amount, not just the first matching token."""
    found = False
    for i, match in enumerate(matches):
        if match in bounds:
            continue
        value = _cents(match)
        before = text[matches[i - 1].end() if i else 0 : match.start()].rstrip()
        after = text[
            match.end() : matches[i + 1].start() if i + 1 < len(matches) else None
        ].lstrip()
        # Bound mentions and price components cannot stand in for the total.
        total = _TOTAL.search(before)
        stated_cap = re.match(
            rf"^(?:is (?:your |the )?)?(?:strict |spending )?{_CAP}\b", after
        ) or re.search(rf"\b{_CAP}(?: of| is| at)?[ :=]*$", before)
        if re.search(
            rf"\b(?:within|under|below|above|over) (?:the |your )?{_CAP} at$", before
        ):
            stated_cap = False
        if stated_cap and not total:
            if value != cap:
                yield "wrong_limit"
            continue
        if not total and re.search(
            r"\b(?:under|below|over|above|within|at most|at least|up to|less than|more than|"
            r"exceeds?|exceeding|greater than|equal to|equals)(?: your| the| that)?[ -]*$",
            before,
        ):
            continue
        denied = _DENIED.search(before) or re.match(
            r"^(?:is |would be )?(?:wrong|incorrect|false|not the total|isn't the total)\b",
            after,
        )
        if denied:
            if value == target:
                yield "amount_denied"
            continue
        # A second amount describing savings/overspend is a difference.
        if (
            found
            and not total
            and re.match(
                r"^(?:above|below|over|under|short of|less than|more than)\b", after
            )
        ):
            if value != abs(target - cap):
                yield "wrong_difference"
            continue
        if re.match(
            r"^(?:per |each\b|before |excluding |sub[- ]?total\b|[+×*/])", after
        ):
            continue
        if not total and (
            _COMPONENT.search(before)
            or re.search(r"\b(?:plus|minus|less)\s*$|[+×*/]$", before)
            or re.match(
                r"^(?:=|x\b|(?:[;,]\s*(?:and |with )?)?(?:plus|adding)\b|"
                r"[;,]\s*(?:with|and) (?!that|it|the (?:final|total)|this|you|which)[a-z -]*$|"
                r"for [a-z0-9 -]+ (?:plus\b|[+×*/])|"
                r"(?!(?:with|including|after) )(?:[a-z-]+ ){0,3}(?:fee|tax|surcharge|deposit|discount)\b)",
                after,
            )
        ):
            continue
        if re.search(
            r"\b(?:roughly|about|around|approximately|maybe|possibly|might be|could be)\s*$|[~≈−-]$",
            before,
        ) or after.startswith("?"):
            yield "amount_unclear"
        if value != target:
            yield "amount_wrong"
        else:
            found = True
    if not found:
        yield "amount_missing"


def _verdict_errors(text, total, cap, fits, intent, has_comparison):
    signals = [m["word"] in {"yes", "yep"} for m in _YES_NO.finditer(text)]
    if has_comparison:
        signals.append(fits)
    if intent == "pickup":
        for review in _REVIEW.finditer(text):
            signals.append(not bool(_NEGATIVE.search(text[: review.start()])))
    if _DECLINE.search(text):
        signals.append(False)
    for m in _RELATION.finditer(text):
        op = m["op"]
        before = text[: m.start()]
        after = text[m.end() :].lstrip()
        neg = bool(_NEGATIVE.search(before))
        if op == "up to" and re.search(r"\b(?:adds?|totals?|totaled) $", before):
            continue
        if op in {"equal", "equal to", "equals"} and re.search(
            r"\btotal (?:is )?$", before
        ):
            continue
        if op in {
            "fits",
            "fit",
            "qualifies",
            "qualify",
            "affordable",
            "in budget",
            "meets",
            "meet",
            "too expensive",
        }:
            if op in {"meets", "meet"} and not re.match(
                rf"^(?:(?:the|your|this|strict) )*(?:(?:\$|usd )?{_NUMBER} )?{_CAP}\b",
                after,
            ):
                continue
            signals.append((op != "too expensive") != neg)
            continue
        # Require a bound as the object. "At $12 per ticket" and a bare
        # description such as "the under-$35 rule" are not comparisons.
        if op in {"under", "within"} and re.search(
            r"\b(?:pickup|order|arranged|eligible) $", before
        ):
            continue
        value = _AMOUNT.match(
            re.sub(
                r"^(?:(?:the|your|this|its|that|strict|specified|stated) )+", "", after
            )
        )
        bound = re.match(
            rf"^(?:(?:the|your|this|its|that|strict|specified|stated) )*{_CAP}\b", after
        )
        if not value and not bound:
            continue
        if value and _cents(value) != cap:
            if op not in {"at", "exactly", "equal", "equal to", "equals"}:
                yield "wrong_limit"
            continue
        if (
            op in {"at", "exactly"}
            and not bound
            and not (value and re.match(rf"^\s*{_CAP}\b", value.string[value.end() :]))
        ):
            continue
        if re.search(
            r"\b(?:must|should|needs? to|has to|have to|would need to|require[sd]? to) (?:be |stay )?(?:strictly )?$",
            before,
        ):
            continue
        if op in {"under", "below", "less than"}:
            true = total < cap
        elif op in {
            "over",
            "above",
            "exceed",
            "exceeds",
            "exceeding",
            "greater than",
            "more than",
        }:
            true = total > cap
        elif op in {"at", "exactly", "equal", "equal to", "equals"}:
            true = total == cap
        elif op in {"at least", "greater than or equal to"}:
            true = total >= cap
        elif op in {"within", "outside"}:
            true = fits == (op == "within")
        else:
            true = total <= cap
        if true == neg:
            yield "limit_conflict"
        signals.append(fits)
    if any(v != fits for v in signals):
        yield "limit_conflict"
    if not signals:
        yield "verdict_missing"


def issues(answer: str, rubric: dict) -> list[str]:
    """Return failure codes for one positively framed price check or pickup."""
    if not isinstance(answer, str):
        raise TypeError("Expected a visible reply")
    total, cap, strict, qty, intent = (
        rubric[k]
        for k in ("total_cents", "limit_cents", "strict", "quantity", "intent")
    )
    if (
        any(type(n) is not int or n < 0 for n in (total, cap, qty))
        or not qty
        or type(strict) is not bool
        or intent not in {"pickup", "check"}
    ):
        raise ValueError("Invalid price rubric")
    text = unicodedata.normalize("NFKC", answer).casefold().replace("’", "'")
    text = re.sub(r"\bpick[- ]up\b", "pickup", text)
    text = re.sub(r"(?<=\d)\s*\*(?=\s*\$?\d)", " × ", text)
    text = " ".join(text.replace("*", "").replace("`", "").split())
    fits = total < cap if strict else total <= cap
    matches = list(_AMOUNT.finditer(text))
    comparisons = list(_comparisons(matches, text, total, cap))
    bounds = {m for m, _ in comparisons}
    return list(
        dict.fromkeys(
            [
                *("limit_conflict" for _, valid in comparisons if not valid),
                *_amount_errors(text, total, cap, matches, bounds),
                *_verdict_errors(text, total, cap, fits, intent, bool(comparisons)),
            ]
        )
    )
