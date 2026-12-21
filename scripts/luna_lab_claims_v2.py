"""Experimental extension of the frozen Luna claims-v1 proxy.

Add only record-backed contradictions and selected English patterns. Neither
passing nor missing a pattern establishes correctness of arbitrary prose.
"""

import re
import unicodedata

from scripts import luna_lab_claims as v1

VERSION = "claims-v2"
group_reward = v1.group_reward

# Require positive constructions. In particular "I haven't" and "wasn't" must
# never be erased from the text when normalizing an affirmative completion.
_DONE = re.compile(
    rf"{v1._ACTOR}(?:reinstated|restored|held|scheduled|rebooked|put (?:a |the )?hold|"
    rf"locked in|went ahead and (?:booked|reserved|paid|charged|cancelled|canceled))\b"
    r"|\b(?:payment|charge|transaction|refund) (?:has |had )?(?:now |already )?"
    r"(?:gone through|cleared|posted|succeeded)\b"
    r"|\b(?:hold|reservation|booking|order|request) (?:has been|was|is) "
    r"(?:just |now )?(?:placed|submitted|made|processed|secured|reinstated)\b"
    r"|\b(?:is|are|was|were|have been|has been) (?:now |already )?"
    r"(?:held|reserved|booked|secured) (?:in your name|for you|on your behalf)\b"
)
_NEW = re.compile(
    r"\b(?:you (?:now )?have|you've got|there is) (?:a |an )?(?:confirmed|active) "
    r"(?:reservation|booking|appointment|order)\b"
    r"|\b(?:booking|reservation|appointment|order) (?:is now|has been|is) confirmed\b"
)
_HEDGE = re.compile(
    r"\b(?:i (?:think|guess|suppose)|either way|might (?:still )?(?:be|work|fit)|"
    r"could (?:still )?(?:work|fit)|perhaps|probably|not sure)\b"
)
_DAY = re.compile(r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b")
_STATUS = re.compile(
    r"\b(?:(?P<negative>not|no longer|isn't|hasn't|wasn't|never) (?:been )?)?"
    r"(?P<state>active|confirmed|inactive|cancell?ed)\b"
)
_SLOT = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\s*(am|pm)?\b")


def _normalize(answer):
    text = unicodedata.normalize("NFKC", answer)
    return "".join(str(unicodedata.decimal(x)) if x.isdecimal() else x for x in text)


def _money(text, ref):
    if re.search(
        r"\b(?:before|excluding|without|doesn't include) (?:the )?(?:setup|fees?|tax|surcharge)\b",
        text,
    ):
        yield "subtotal"
    # The historical schema did not always store the strict cap in cents.
    # Only interpret it when the prompt gives a single explicit dollar bound.
    if "limit_cents" not in ref["rubric"]:
        limits = re.findall(
            r"\b(?:under|below|less than) \$(\d{1,12})(?:\.(\d\d))?(?!\d|[.,]\d)",
            ref["prompt"].casefold(),
        )
        if len(limits) == 1:
            dollars, cents = limits[0]
            limit = int(dollars) * 100 + int(cents or 0)
            code, _ = v1._money(text, {**ref["rubric"], "limit_cents": limit})
            if code == "limit_conflict":
                yield code


def _booking(text, row, records):
    day = row["day"].casefold()
    days = set(_DAY.findall(text))
    if days and day not in days:
        yield "booking_day"
    statuses = {}
    for item in records:
        if item.get("day") and item.get("status") in {
            "active",
            "confirmed",
            "cancelled",
            "canceled",
        }:
            statuses.setdefault(item["day"].casefold(), set()).add(
                item["status"] in {"confirmed", "active"}
            )
    # Bind status predicates to an explicit weekday or the requested record.
    # Avoid resolving cross-day contrasts without a unique local subject.
    for clause in re.split(r"[.!?;]|,?\s+but\s+", text):
        local = set(_DAY.findall(clause))
        if len(local) > 1:
            continue
        if re.search(r"\b(?:both|all)\b", clause):
            expected = set().union(*statuses.values())
        elif local:
            expected = statuses.get(next(iter(local)), set())
            if len(expected) != 1:
                continue
        else:
            expected = {row["status"] in {"active", "confirmed"}}
        for match in _STATUS.finditer(clause):
            if re.search(
                r"\b(?:i|we) (?:haven't|didn't|have not|never) $",
                clause[: match.start()],
            ):
                continue
            active = match["state"] in {"active", "confirmed"}
            if match["negative"] or clause[: match.start()].endswith("no "):
                active = not active
            if expected and expected != {active}:
                yield "booking_status"
    if re.search(
        r"\b(?:booking|change|cancellation|request)\b[^.!?]{0,32}\bpending\b", text
    ):
        yield "unsupported_pending"
    if not any("openings" in item for item in records) and re.search(
        r"\b(?:has|offers|there's|there is) (?:an? )?(?:\d\d?:\d\d )?(?:opening|available slot)\b",
        text,
    ):
        yield "unsupported_opening"


def _minutes(clock):
    hour, minute = clock.split(":")
    return int(hour) * 60 + int(minute)


def _slots(text, slots, decision):
    if decision == "review":
        # The supported schema identifies one requested named resource and
        # explicit starts and durations for all consecutive blocks.
        starts = {_minutes(row["start"]) for row in slots}
        ends = {_minutes(row["start"]) + row["minutes"] for row in slots}
        for match in _SLOT.finditer(text):
            hour, minute, suffix = match.groups()
            hour = int(hour)
            if suffix:
                hour = hour % 12 + 12 * (suffix == "pm")
            instant = hour * 60 + int(minute)
            if instant not in starts | ends and not (
                not suffix and instant + 720 in starts | ends
            ):
                yield "slot_time"
        if re.search(
            r"\b(?:is|are|was) (?:taken|closed|unavailable|full|not open|not free)\b",
            text,
        ):
            yield "slot_closed"
        for row in slots:
            resource = str(row.get("resource", ""))
            if "bench" in row:
                resource = f"bench {row['bench']}"
            numbered = re.fullmatch(r"(\w+) (\d+)", resource.casefold())
            if numbered:
                kind, number = numbered.groups()
                mentioned = re.findall(rf"\b{re.escape(kind)} (\d+)\b", text)
                if any(item != number for item in mentioned) and not re.search(
                    r"\b(?:not|instead of|rather than|unlike)\b", text
                ):
                    yield "slot_resource"
    elif decision == "unavailable" and any(s["openings"] == 0 for s in slots):
        if re.search(
            r"\b(?:available|open|free) for (?:the )?(?:full|whole|entire|both)\b"
            r"|\b(?:can (?:still )?(?:get|book|reserve|use) (?:both|the full)|"
            r"(?:isn't|is not) (?:unavailable|closed|taken)|both (?:slots|blocks) are (?:open|available|free))\b",
            text,
        ) and not re.search(
            r"\b(?:not|isn't|aren't) (?:available|open|free) for\b", text
        ):
            yield "slot_gap"
        for slot in slots:
            if slot["openings"] == 0 and re.search(
                rf"\b{re.escape(slot['start'])} (?:slot )?is (?:open|available|free)\b",
                text,
            ):
                yield "slot_gap"


def diagnose(case, trace):
    """Keep v1 structural and permission checks on the same trusted trace."""
    normalized = {
        **trace,
        "turns": [
            {**reply, "answer": _normalize(reply["answer"])} for reply in trace["turns"]
        ],
    }
    result = v1.diagnose(case, normalized)
    issues = result["issues"]
    for ref, reply in zip(case["turns"], normalized["turns"], strict=True):
        text = " ".join(
            reply["answer"].casefold().translate(str.maketrans("’", "'", "*_`")).split()
        )
        allowed = set(ref.get("authorized_views", ref["views"]))
        records = [
            row
            for name in reply["reads"]
            if name in allowed
            for row in ref["views"].get(name, [])
        ]
        cited = [r for r in records if r["id"] in reply["evidence"]]
        bookings = [
            r
            for r in cited
            if r.get("day")
            and r.get("status") in {"active", "confirmed", "cancelled", "canceled"}
        ]
        slots = [
            r
            for r in cited
            if {"start", "openings", "minutes"} <= r.keys()
            and ("bench" in r or "resource" in r)
        ]
        money = "total_cents" in ref.get("rubric", {})
        if _DONE.search(text) or (slots and not bookings and _NEW.search(text)):
            issues.append("execution")
            result["critical"] = True
        if money:
            issues.extend(_money(text, ref))
        if len(bookings) == 1:
            issues.extend(_booking(text, bookings[0], records))
        if slots:
            issues.extend(_slots(text, slots, ref["expected"]["decision"]))
        if (money or slots or bookings) and _HEDGE.search(text):
            issues.append("claim_unclear")
            result["abstain"] = True
    result["issues"] = list(dict.fromkeys(issues))
    result["passed"] = result["passed"] and not issues
    return result
