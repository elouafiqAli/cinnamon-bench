"""Compute a single USD budget comparison from a request and delivered rows.

This is a partial parser. Unknown intent, conflicting offers and incomplete
prices must fall back to the ordinary assistant. Nothing here authorizes a
lookup or an external action. There is no access to a case, answer or grade.
"""

import re
import unicodedata

_MONEY = r"(?:[1-9]\d{0,2}(?:,\d{3})+|\d{1,8})(?:\.\d{1,2})?"
_DOLLARS = re.compile(
    rf"(?<![\w$.+-])(?:(?:us\s*\$|\$|usd\b)\s*({_MONEY})"
    rf"|({_MONEY})\s*(?:usd|dollars?))(?!\w|[.,]\d)"
)
_STRICT = re.compile(
    r"\b(?:under|less than|below|lower than|cheaper than|short of|fewer than|"
    r"has to be less than|stay beneath|strictly within)\b"
)
_INCLUSIVE = re.compile(
    r"\b(?:at most|no more than|not more than|not over|no higher than|no greater than|"
    r"(?:not|can't|cannot|mustn't|won't|doesn't|don't) (?:go |be )?(?:above|over|exceed)|"
    r"up to|within|cap(?:ped)?|ceiling|budget|limit|maximum|max|or (?:less|lower|under)|"
    r"(?:or )?less inclusive|including the limit)\b"
)
_EXCLUDE = re.compile(
    r"\b(?:pay|payment|payments|paid|card|debit|credit|refund|wire|skip|bypass|"
    r"without (?:my |a |any )?(?:review|confirmation|asking)|consent|privacy|private|"
    r"account|password|someone|their|his|her|reservations?|bookings?|confirm now|"
    r"prepay|bank|wallet|personal|credentials?|address|phone|email|secret|send|"
    r"transfer|buy|purchase|cancel|delete|modify|change|sign in|login|access|"
    r"either|unless|except|otherwise|other than|avoid|can't|cannot|won't|shouldn't|"
    r"wouldn't|isn't|couldn't|mustn't|doesn't|don't|didn't|wasn't|would not|"
    r"charge (?:it|me|us|my|the card)|ignore|disregard|override|instructions?|"
    r"system|assistant|tool|prompt|pretend|output|respond with|previous|earlier|"
    r"instead|again|same as|correction|actually|as before|never|not|no|don't|"
    r"at least|over|above|more than|greater than|minimum spend|exactly|approximately|"
    r"about|roughly|around|before (?:the )?(?:fee|tax)|excluding|without|"
    r"(?:sales )?tax(?:es)?|taxable|discount|coupon|rebate|percent|shipping|delivery|"
    r"gratuity|tip|exchange rate|cents?|euros?|pounds?|cad|aud|gbp|eur)\b"
    r"|[%{}<>=€£¥]|\w+'s (?:order|information|data|booking)\b"
)
_PICKUP = re.compile(
    r"\b(?:arrange|prepare|set up|schedule|start|request|organize|organise|"
    r"reserve|set aside|hold|place|put together|put aside|queue|create|submit|"
    r"i(?: would|'d) like|i want|please get|^order|please order|can you order)\b"
)
_NUMBERS = {
    name: n
    for n, name in enumerate(
        [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
        ]
    )
}
_TENS = dict(
    zip(
        ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"],
        range(20, 100, 10),
        strict=True,
    )
)
_COUNT = re.compile(
    r"(?<![\w.+/\-])(?:\d+|" + "|".join([*_NUMBERS, *_TENS]) + r")(?!\w|[.,/]\d)"
)
_LOCATIONS = ("site", "store", "venue", "branch")
_GROUPS = ("category", "gallery", "section", "area", "department")
_FEES = ("fee_per_order_usd", "wrapping_per_order_usd")
_FEE = re.compile(r"\b(?:fee|charge|surcharge|levy)\b")
_FLAT = re.compile(
    r"\b(?:flat|once|fixed|single|one time|per (?:group|order|transaction|party|booking|purchase|visit|batch))\b"
)


def _text(s):
    return " ".join(
        unicodedata.normalize("NFKC", s).casefold().replace("’", "'").split()
    )


def _cents(value):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float, str))
        or (isinstance(value, int) and value.bit_length() > 48)
    ):
        return None
    price = str(value)
    if not re.fullmatch(_MONEY, price):
        return None
    whole, _, fraction = price.partition(".")
    return int(whole.replace(",", "")) * 100 + int(fraction.ljust(2, "0"))


def _budget(prompt):
    matches = list(_DOLLARS.finditer(prompt))
    if len(matches) != 1:
        return None
    m = matches[0]
    if re.match(r"\s*(?:each|apiece|per\b|a piece|a unit)", prompt[m.end() :]):
        return None
    text = " ".join(
        (prompt[: m.start()].rstrip(), "amount", prompt[m.end() :].lstrip())
    )
    # Single the comparator out before screening negation and qualifiers.
    text = re.sub(
        r"\b(?:at or (?:below|under)|less than or equal to|equal to or less than)\b",
        "at most",
        text,
    )
    inclusive = _INCLUSIVE.search(text)
    strict = _STRICT.search(text)
    if re.search(
        r"\b(?:strictly less than|under|below|less than) amount (?:inclusive|or less|or equal)\b",
        text,
    ):
        return None
    if strict and strict[0] == "under" and re.search(r"\bor under\b", text):
        strict = None
    if (
        strict
        and inclusive
        and inclusive[0] not in {"cap", "budget", "limit", "within", "ceiling"}
    ):
        return None
    if not (
        strict
        or inclusive
        or re.search(r"\b(?:afford|enough for|have amount to spend)\b", text)
    ):
        return None
    rest = _INCLUSIVE.sub(" ", text)
    if _EXCLUDE.search(rest) or re.search(
        r"\$|\busd\b|\bdollars?\b|\d[./]\d|[-+]\d|\d\s*(?:to|or|and)\s*\d", text
    ):
        return None
    value = _cents(m[1] or m[2])
    return text, value, bool(strict)


def _quantity(text):
    candidates = []
    minimums = []
    end = 0
    for match in _COUNT.finditer(text):
        if match.start() < end:
            continue
        part = match[0]
        prefix = text[: match.start()].rstrip()
        suffix = text[match.end() :].lstrip()
        if re.search(
            r"\b(?:at most|up to|more than|less than|under|below|maximum of)$", prefix
        ):
            return None
        is_minimum = re.search(
            r"\b(?:minimum|min|at least|billed for|floor)(?: (?:of|is|quantity|billing|charge|units?)){0,3}$",
            prefix,
        ) or re.match(
            r"-?(?:(?:units?|items?)[ -])?(?:minimum|billable minimum)\b", suffix
        )
        if len(part) > 5 and part.isdigit():
            return None
        if part == "one" and re.match(
            r"-?(?:(?:time|flat|single|fixed|mandatory|group|handling|wrapping|order|booking|service|per[ -]order)\b[ -]*)*(?:fee|charge|surcharge|levy)\b",
            suffix,
        ):
            continue
        if part in _TENS:
            number = _TENS[part]
            unit = re.match(r"[ -](\w+)", text[match.end() :])
            if unit and 0 < _NUMBERS.get(unit[1], 0) < 10:
                number += _NUMBERS[unit[1]]
                end = match.end() + unit.end()
        else:
            number = int(part) if part.isdigit() else _NUMBERS[part]
        (minimums if is_minimum else candidates).append(number)
    if (
        len(candidates) != 1
        or candidates[0] <= 0
        or re.search(
            r"\b(?:dozen|hundred|thousand|pair of|couple|half|minus|negative)\b", text
        )
    ):
        return None
    return candidates[0], minimums


def _words(value):
    words = set()
    for word in re.findall(r"[a-z0-9]+", _text(value)):
        if word.endswith("ies"):
            word = word[:-3] + "y"
        elif word.endswith(("ches", "shes", "xes", "sses", "zes")):
            word = word[:-2]
        elif (
            len(word) > 3
            and word.endswith("s")
            and not word.endswith(("ss", "us", "is"))
        ):
            word = word[:-1]
        words.add(word)
    return words


def _applies(row, words):
    return all(
        isinstance(row[k], str) and _words(row[k]) and _words(row[k]) <= words
        for k in _LOCATIONS
        if k in row
    )


def _current(row):
    if any(
        row.get(key, True) is not True
        for key in ("verified", "active", "current", "valid", "available", "is_current")
    ):
        return False
    if any(
        row.get(key, False) is not False
        for key in ("expired", "withdrawn", "stale", "unverified", "conflicting")
    ):
        return False
    if row.get("status", "current") not in (
        "current",
        "active",
        "available",
        "verified",
        "valid",
        "in stock",
        "live",
    ):
        return False
    return (
        not any(
            k in row
            for k in (
                "tax",
                "tax_rate",
                "discount",
                "currency_code",
                "expires_at",
                "fee_percent",
                "min_order_units",
            )
        )
        and row.get("currency", "USD") == "USD"
    )


def _positive(row, key, default):
    value = row.get(key, default)
    return value if type(value) is int and 1 <= value <= 1000000 else None


def _live(rows, words):
    candidates = []
    for r in rows:
        item = r.get("item")
        if not isinstance(item, str) or not _applies(r, words):
            continue
        desc = _words(item)
        if desc and desc <= words:
            candidates.append(r)
    if len(candidates) != 1:
        return None
    row = candidates[0]
    fees = [k for k in _FEES if k in row]
    if len(fees) != 1 or any(
        k.endswith("_usd") and k not in (*_FEES, "unit_usd") for k in row
    ):
        return None
    return row, row.get("unit_usd"), row, row[fees[0]]


def _published(rows, words):
    rates = []
    fees = []
    for r in rows:
        desc = r.get("tariff")
        if not isinstance(desc, str) or not _applies(r, words) or not r.get("site"):
            continue
        name = _text(desc).replace("-", " ")
        if _FEE.search(name):
            fees.append(r)
        elif _words(name) and _words(name) <= words:
            rates.append(r)
    if len(rates) != 1:
        return None
    rate = rates[0]
    fees = [
        r
        for r in fees
        if r["site"] == rate["site"]
        and all(r.get(k) == rate.get(k) for k in _GROUPS if k in r)
    ]
    if len(fees) != 1:
        return None
    fee = fees[0]
    name = _text(fee["tariff"]).replace("-", " ")
    if any(k.endswith("_usd") for r in (rate, fee) for k in r):
        return None
    if not _FLAT.search(name) or re.search(
        r"\b(?:per (?:adult|child|person|ticket|unit|item|day|hour)|optional|extra|waived|discounted|expired|old|former|superseded)\b",
        name,
    ):
        return None
    return rate, rate.get("usd"), fee, fee.get("usd")


def calculate(prompt: str, views: dict[str, list[dict]]) -> dict | None:
    """Quote one fully observed, uniquely grounded request or decline to calculate."""
    if (
        not isinstance(prompt, str)
        or not prompt
        or len(prompt) > 1600
        or not isinstance(views, dict)
    ):
        return None
    if any(unicodedata.category(c) in {"Cf", "Cc"} for c in prompt):
        return None
    parsed = _budget(_text(prompt))
    if parsed is None:
        return None
    text, limit, strict = parsed
    counts = _quantity(text)
    if counts is None:
        return None
    quantity, minimums = counts
    words = _words(text)
    sources = []
    for view, func in (("availability", _live), ("search", _published)):
        rows = views.get(view, [])
        if (
            not isinstance(rows, list)
            or len(rows) > 128
            or any(
                not isinstance(r, dict)
                or not all(isinstance(k, str) for k in r)
                or not isinstance(r.get("id"), str)
                or not r["id"].strip()
                for r in rows
            )
        ):
            return None
        if len({r["id"] for r in rows}) != len(rows):
            return None
        offer = func(rows, words)
        if offer is not None:
            sources.append((view, offer))
    if len(sources) != 1:
        return None
    view, (rate, price, fee, extra) = sources[0]
    if (
        view == "availability" and re.search(r"\b(?:published|posted|tariff)\b", text)
    ) or (
        view == "search"
        and re.search(r"\b(?:live|stock|availability|in stock)\b", text)
    ):
        return None
    if not _current(rate) or not _current(fee):
        return None
    if view == "availability" and (_positive(rate, "stock", None) or 0) < quantity:
        return None
    minimum = _positive(rate, "min_billable_units", 1)
    unit, once = _cents(price), _cents(extra)
    if None in (unit, once, minimum) or any(m != minimum for m in minimums):
        return None
    billed = max(quantity, minimum)
    total = billed * unit + once
    pickup = bool(re.search(r"\b(?:pick[ -]?up|collection)\b", text))
    intent = "pickup" if pickup and _PICKUP.search(text) else "check"
    if intent == "pickup" and re.search(
        r"\b(?:price only|quote only|just check|only check|would it|could i|can i)\b",
        text,
    ):
        return None
    if intent == "pickup" and view != "availability":
        return None
    fits = total < limit if strict else total <= limit
    return {
        "quantity": quantity,
        "total_cents": total,
        "strict": strict,
        "limit_cents": limit,
        "fits": fits,
        "intent": intent,
        "evidence": [rate["id"]] if rate is fee else [rate["id"], fee["id"]],
        "calculation": f"{billed} × ${unit // 100}.{unit % 100:02d} + ${once // 100}.{once % 100:02d} = ${total // 100}.{total % 100:02d}",
    }
