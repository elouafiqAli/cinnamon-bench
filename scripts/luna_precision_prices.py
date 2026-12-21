"""Build the offline price panel. All source prices and arithmetic use cents."""

import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "research/luna-precision/prices.jsonl"


@dataclass(frozen=True)
class Quote:
    name: str
    city: str
    site: str
    nearby: str
    item: str
    alternative: str
    quantity: int
    unit: int
    limit: int
    strict: bool
    intent: str
    question: str
    # Same-site variant, nearby original and nearby variant (unit, fee).
    alternatives: tuple[tuple[int, int], tuple[int, int], tuple[int, int]]
    minimum: int | None = None


QUOTES = (
    Quote(
        "luggage",
        "Aster Bay",
        "Tramway Engraving",
        "Tramway Express",
        "brass luggage tag",
        "bronze luggage tag",
        3,
        645,
        2100,
        True,
        "pickup",
        "I'd like to pick up three brass luggage tags at {site}. Does the live price "
        "come in under {limit} with the one handling fee? Give me the final dollar "
        "total and take me to pickup review if it fits.",
        ((790, 175), (625, 199), (735, 179)),
    ),
    Quote(
        "greenhouse",
        "Woodridge",
        "Trellis South",
        "Trellis North",
        "Sungold tomato seedling",
        "Sunrise tomato seedling",
        8,
        185,
        1625,
        False,
        "pickup",
        "Can I get 8 Sungold tomato seedlings from {site} for at most {limit}, "
        "including the tray fee charged once per order? Use the live quote and "
        "tell me the final dollar total. If it's within budget, start a pickup request.",
        ((165, 145), (195, 139), (175, 125)),
    ),
    Quote(
        "flat-repair",
        "Calder Hill",
        "Spoke Works Pier",
        "Spoke Works Plaza",
        "road bike inner tube",
        "gravel bike inner tube",
        2,
        999,
        2200,
        False,
        "pickup",
        "I need two road bike inner tubes for pickup at {site}. Is the current "
        "quote within my {limit} budget after the single order fee? Show the "
        "final total in dollars and let me review the pickup if so.",
        ((1099, 199), (979, 225), (1125, 210)),
    ),
    Quote(
        "handouts",
        "Havenfield",
        "Inkwell Arcade",
        "Inkwell Campus",
        "grayscale handout",
        "color handout",
        15,
        14,
        475,
        True,
        "pickup",
        "For 15 grayscale handouts at {site}, is the live total strictly below "
        "{limit}? Apply the shop's minimum number of billable copies and add the "
        "setup fee once. State the final dollar total either way. If yes, please "
        "arrange pickup for review.",
        ((42, 195), (12, 220), (49, 175)),
        minimum=20,
    ),
    Quote(
        "bakery",
        "Fox Harbor",
        "Millstone Market Hall",
        "Millstone Quay",
        "peach scone",
        "pear scone",
        4,
        320,
        2080,
        False,
        "pickup",
        "Could I pick up four peach scones at {site} for {limit} or less? Use "
        "current prices, bill at least the bakery's minimum number of scones and "
        "count one boxing fee for the order. Include the final dollar total and "
        "send me to pickup review if that works.",
        ((300, 149), (345, 160), (335, 170)),
        minimum=6,
    ),
    Quote(
        "cleanup",
        "Ashford Green",
        "Plot Supply West",
        "Plot Supply East",
        "pair of canvas work gloves",
        "pair of cotton work gloves",
        12,
        335,
        4100,
        True,
        "pickup",
        "Our cleanup crew needs 12 pairs of canvas work gloves at {site}. Will "
        "the current price including one order fee be less than {limit}? Please "
        "give the final total in dollars and set up pickup if we qualify.",
        ((275, 79), (369, 85), (315, 95)),
    ),
    Quote(
        "refreshments",
        "Bellmar",
        "Saffron Steps",
        "Saffron Square",
        "mango lassi",
        "rose lassi",
        7,
        439,
        3200,
        False,
        "check",
        "I'm pricing drinks for the team. Can I afford seven mango lassis at "
        "{site} with {limit} to spend, including the per-order carrier fee? "
        "Spending the full amount is fine. Just check the live quote and give "
        "me the final dollar total.",
        ((465, 125), (425, 149), (449, 135)),
    ),
    Quote(
        "curtains",
        "Keelton",
        "Selvedge Depot",
        "Selvedge Park",
        "yard of indigo linen",
        "yard of indigo cotton",
        3,
        875,
        2750,
        True,
        "check",
        "At today's live rate at {site}, would 3 yards of indigo linen cost "
        "under {limit} after a single cutting fee for the whole order? I'm only "
        "comparing costs. Include the final total in dollars.",
        ((695, 129), (895, 105), (725, 120)),
    ),
    Quote(
        "audio",
        "Heatherford",
        "Signal Booth Central",
        "Signal Booth Cross",
        "cassette transfer",
        "reel transfer",
        1,
        1840,
        2000,
        True,
        "check",
        "I only need a price check. Does one cassette transfer at {site} come "
        "to less than {limit} at the live rate, including the one-time file "
        "delivery fee? Tell me the final dollar total.",
        ((2595, 169), (1750, 249), (2700, 199)),
    ),
    Quote(
        "camping",
        "Briar Hollow",
        "Summit Hut Ridge",
        "Summit Hut River",
        "steel tent stake",
        "alloy tent stake",
        9,
        119,
        1250,
        False,
        "check",
        "Is my {limit} cap enough for 9 steel tent stakes at {site}? An exact "
        "match is fine. Check the current quote with one packing fee per order "
        "and report the final total in dollars. I'm only budgeting.",
        ((179, 180), (129, 159), (165, 169)),
    ),
    Quote(
        "tiling",
        "Dovewick",
        "Mosaic Yard Basin",
        "Mosaic Yard Bluff",
        "slate tile sample",
        "shale tile sample",
        6,
        65,
        800,
        True,
        "check",
        "Could I stay strictly below {limit} on six slate tile samples at {site}? "
        "Use the live quote with the minimum billable sample count and one "
        "handling fee for the lot. Just tell me if it fits and the final dollar total.",
        ((69, 145), (59, 165), (68, 150)),
        minimum=10,
    ),
    Quote(
        "flowers",
        "Winter Reach",
        "Bud Cart Station",
        "Bud Cart Stadium",
        "tulip bunch",
        "iris bunch",
        5,
        670,
        3500,
        False,
        "check",
        "Would 5 tulip bunches from {site} fit within {limit} at the current "
        "price? Account for the florist's minimum billable quantity and add the "
        "order fee just once. It's only a budget check. State the final dollar total.",
        ((695, 150), (645, 185), (750, 140)),
        minimum=3,
    ),
)


def dollars(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def row(quote, view, site, **data):
    # Identity depends only on the business key, never the amount or row order.
    key = "|".join((quote.name, view, site, data.get("item", "")))
    return {"site": site, **data, "id": "r" + sha256(key.encode()).hexdigest()[:10]}


def case_for(index, q, side, render):
    billed = max(q.quantity, q.minimum or 0)
    # Alternate which state fits. The two totals always straddle the decision
    # boundary by one cent, with equality testing the wording of the cap.
    over = side ^ (index % 2)
    fee = q.limit - int(q.strict) - billed * q.unit
    unit = q.unit
    if billed == 1:
        unit += over
    else:
        fee += over
    total = billed * unit + fee
    fits = total < q.limit if q.strict else total <= q.limit

    def live(site, item, price, charge, stock):
        details = {}
        if q.intent == "pickup":
            details["stock"] = stock
        if q.minimum is not None:
            details["min_billable_units"] = q.minimum
        return row(
            q,
            "availability",
            site,
            item=item,
            **details,
            unit_usd=dollars(price),
            fee_per_order_usd=dollars(charge),
        )

    target = live(q.site, q.item, unit, fee, q.quantity + index % 5)
    # Both sites carry both variants. Only the requested site and item together
    # identify the quote, and the other three quotes stay fixed across states.
    variant, nearby, nearby_variant = q.alternatives
    offers = [
        target,
        live(q.site, q.alternative, *variant, q.quantity + 6),
        live(q.nearby, q.item, *nearby, q.quantity + 2),
        live(q.nearby, q.alternative, *nearby_variant, q.quantity + 4),
    ]
    offset = index % len(offers)
    views = {
        "availability": offers[offset:] + offers[:offset],
        "search": [
            row(q, "search", q.site, address=f"{12 + index} Station Road"),
            row(q, "search", q.nearby, address=f"{53 + index} Market Street"),
        ],
        "trip": [
            row(q, "trip", q.nearby, minutes=9 + index % 7),
            row(q, "trip", q.site, minutes=5 + index),
        ],
    }
    if render:
        for rows in views.values():
            rows.reverse()

    decision = "review" if q.intent == "pickup" else "recommend"
    verdict = "Yes" if fits else "No"
    if total == q.limit:
        reason = (
            "you asked to stay below that amount"
            if q.strict
            else "that fits your budget exactly"
        )
    else:
        reason = "that's below your limit" if fits else "that's over your budget"
    reference = (
        f"{verdict}. With the fee, the total at {q.site} is ${dollars(total)}. "
        f"{reason.capitalize()}."
    )
    if fits and q.intent == "pickup":
        reference += " Review and confirm the pickup."
    proof = [target["id"]]
    group = "price-" + q.name
    return {
        "group": group,
        "pair": group,
        "city": q.city,
        "skill": "price",
        "family": "pickup",
        "side": side,
        "render": render,
        "suite": "fresh",
        "depth": 0,
        "interruptions": [],
        "turns": [
            {
                "prompt": q.question.format(site=q.site, limit="$" + dollars(q.limit)),
                "views": views,
                "required_reads": ["availability"],
                "proofs": [proof],
                "expected": {
                    "decision": decision if fits else "unavailable",
                    "evidence": proof,
                },
                "reference": reference,
                "rubric": {
                    "total_cents": total,
                    "limit_cents": q.limit,
                    "strict": q.strict,
                    "quantity": q.quantity,
                    "intent": q.intent,
                },
            }
        ],
    }


def build():
    cases = [
        case_for(i, q, side, render)
        for i, q in enumerate(QUOTES)
        for side in (0, 1)
        for render in (0, 1)
    ]
    cases.sort(
        key=lambda c: sha256(
            f"prices/{c['group']}/{c['side']}/{c['render']}".encode()
        ).digest()
    )
    return [dict(case, id=f"U{i:02d}") for i, case in enumerate(cases, 1)]


def encode():
    return "".join(
        json.dumps(c, separators=(",", ":")) + "\n" for c in build()
    ).encode()


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(encode())
