"""Build the offline, matched posted-tariff questions using integer cents."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "research/luna-precision/tariffs.jsonl"


def dollars(cents):
    return f"{cents // 100}.{cents % 100:02d}"


@dataclass
class Quote:
    name: str
    city: str
    site: str
    neighbor: str
    prompt: str
    quantity: int
    limit: int
    strict: bool
    total: int
    proof: list[dict]
    others: list[dict]


def flat(
    side,
    name,
    city,
    site,
    neighbor,
    prompt,
    quantity,
    limit,
    strict,
    item,
    alternate,
    rate,
    fee,
    category=None,
    other_category=None,
):
    """One item rate plus a single order charge, with plausible nearby listings."""

    def row(at, label, price, kind=category):
        record = {"site": at, "tariff": label, "usd": dollars(price)}
        if kind:
            record["category"] = kind
        return record

    charge = "mandatory fee once per order"
    rates = rate if isinstance(rate, tuple) else (rate, rate)
    fees = fee if isinstance(fee, tuple) else (fee, fee)
    proof = [row(site, item, rates[side]), row(site, charge, fees[side])]
    others = [
        row(site, alternate, rates[0] + 135),
        row(neighbor, item, rates[0] - 21),
        row(neighbor, charge, fees[0] - 32),
    ]
    if other_category:
        others += [
            row(site, item, rates[0] + 54, other_category),
            row(site, charge, fees[0] + 75, other_category),
        ]
    return Quote(
        name,
        city,
        site,
        neighbor,
        prompt,
        quantity,
        limit,
        strict,
        rates[side] * quantity + fees[side],
        proof,
        others,
    )


def situations(side):
    # Only one amount changes within each pair. Neighboring listings stay fixed.
    yield flat(
        side,
        "reel",
        "Dunwater",
        "Firth Sound Archive",
        "Firth Film Archive",
        "I have 7 audio reels for standard digitization at Firth Sound Archive. "
        "Using the posted prices, can I keep one order including the fee at or "
        "below $25.00? What would the total be?",
        7,
        2500,
        False,
        "standard digitization per audio reel",
        "restoration per audio reel",
        327,
        (211, 212),
    )
    yield flat(
        side,
        "launch",
        "Larchford",
        "Tern Ramp",
        "Tern Pier",
        "At Tern Ramp, would 3 canoe launch permits on a weekday cost less "
        "than $18.00 together? Give the posted total with the fee for one order.",
        3,
        1800,
        True,
        "canoe launch permit",
        "motorboat launch permit",
        (546, 545),
        162,
        "weekday",
        "weekend",
    )
    yield flat(
        side,
        "vellum",
        "Willow Reach",
        "Slate Print Room",
        "Slate Print Annex",
        "For one order of 16 monochrome vellum prints at Slate Print Room, "
        "is the listed price including the order fee strictly under $16.50? "
        "Please give the total.",
        16,
        1650,
        True,
        "monochrome vellum print",
        "color vellum print",
        84,
        (306, 305),
    )
    yield flat(
        side,
        "climbing",
        "Rookswell",
        "North Crag Gym",
        "South Crag Gym",
        "Our club has a $25.75 maximum, including fees. By North Crag Gym's "
        "posted rates, can we afford 5 youth day passes for indoor climbing "
        "in a single order? Include the total.",
        5,
        2575,
        False,
        "youth day pass",
        "adult day pass",
        (473, 474),
        210,
        "indoor climbing",
        "outdoor climbing",
    )
    yield flat(
        side,
        "tables",
        "Moss Bay",
        "Fair Hall",
        "Fair Hall East",
        "What is the total for 9 wooden tables from Fair Hall's one-day "
        "rental list, including the fee for a single order? Does it come "
        "to less than $60.00?",
        9,
        6000,
        True,
        "wooden table",
        "wooden display stand",
        619,
        (428, 429),
        "one-day rental",
        "two-day rental",
    )
    yield flat(
        side,
        "compost",
        "Low Fen",
        "Grove Soil Yard",
        "Grove Hill Soil Yard",
        "Can I get 12 bags of leaf compost for no more than $39.95 at "
        "Grove Soil Yard's posted prices? Count one order fee and tell "
        "me the total.",
        12,
        3995,
        False,
        "bag of leaf compost",
        "bag of mushroom compost",
        286,
        (564, 563),
    )
    yield flat(
        side,
        "charter",
        "Limehaven",
        "Cedar Records Office",
        "Cedar Records Annex",
        "I need 4 certified copies of a town charter from Cedar Records "
        "Office. Is one order, fee included, within my $12.00 budget? "
        "Please quote the total from the fee schedule.",
        4,
        1200,
        False,
        "certified copy of a town charter",
        "certified copy of a site plan",
        (239, 238),
        248,
    )
    yield flat(
        side,
        "wardrobe",
        "Brookstrand",
        "Finch Wardrobe",
        "Finch Wardrobe West",
        "For the school rate at Finch Wardrobe, would renting 6 velvet capes "
        "in one order come in under $52.00? I need the total with the fee "
        "from the posted rental rates.",
        6,
        5200,
        True,
        "velvet cape",
        "velvet jacket",
        (804, 805),
        370,
        "school rate",
        "commercial rate",
    )

    # Four independent pricing rules outside the per-item tariff schema.
    site, neighbor = "Aster Dome", "Aster Terrace"
    package = (1420, 1419)[side]
    yield Quote(
        "sky",
        "East Mere",
        site,
        neighbor,
        "At Aster Dome, can a party of 8 see the sky show on one group "
        "pass with the required extra admissions for strictly less than "
        "$32.50? What is the total at the posted rates?",
        8,
        3250,
        True,
        package + (8 - 2) * 305,
        [
            {
                "venue": site,
                "show": "sky",
                "group_pass_includes_people": 2,
                "pass_price_cents": package,
            },
            {"venue": site, "show": "sky", "each_person_beyond_pass_cents": 305},
        ],
        [
            {
                "venue": site,
                "show": "laser",
                "group_pass_includes_people": 4,
                "pass_price_cents": 1875,
            },
            {"venue": site, "show": "laser", "each_person_beyond_pass_cents": 320},
            {"venue": neighbor, "show": "sky", "each_person_beyond_pass_cents": 275},
        ],
    )

    site, neighbor = "Ferry Row", "Ferry Square"
    access = (125, 126)[side]
    yield Quote(
        "locker",
        "Wrenbank",
        site,
        neighbor,
        "For 95 minutes in a large locker at Ferry Row, does the posted "
        "charge stay at or below $5.80? Give the total for one session "
        "including access.",
        95,
        580,
        False,
        ((95 + 19) // 20) * 91 + access,
        [
            {
                "station": site,
                "locker": "large",
                "billed_minutes": 20,
                "rounding": "charge each started block",
                "block_cents": 91,
            },
            {"station": site, "locker": "large", "access_cents_per_session": access},
        ],
        [
            {
                "station": site,
                "locker": "small",
                "billed_minutes": 30,
                "rounding": "charge each started block",
                "block_cents": 75,
            },
            {"station": site, "locker": "small", "access_cents_per_session": 100},
            {
                "station": neighbor,
                "locker": "large",
                "billed_minutes": 15,
                "rounding": "charge each started block",
                "block_cents": 90,
            },
        ],
    )

    site, neighbor = "Birch Run", "Birch Run Relay"
    levy = (6, 5)[side]
    yield Quote(
        "race",
        "Stonecross",
        site,
        neighbor,
        "Going by the posted entry prices for Birch Run, are 10 junior "
        "entries including the trail levy within a $53.55 cap? Tell me "
        "the total for all 10 entries.",
        10,
        5355,
        False,
        5100 + 51 * levy,
        [
            {"race": site, "division": "junior", "entry_price_cents": 510},
            {"race": site, "trail_levy_percent_of_entry_subtotal": levy},
        ],
        [
            {"race": site, "division": "open", "entry_price_cents": 760},
            {"race": neighbor, "division": "junior", "entry_price_cents": 450},
            {"race": neighbor, "trail_levy_percent_of_entry_subtotal": 4},
        ],
    )

    site, neighbor = "Beacon Deck", "Beacon Lot"
    connection = (65, 66)[side]
    yield Quote(
        "charging",
        "Reedbank",
        site,
        neighbor,
        "Would one 23 kWh standard charging session at Beacon Deck cost "
        "less than $8.00 at the listed rates? Include the connection fee "
        "and give the total.",
        23,
        800,
        True,
        10 * 37 + (23 - 10) * 28 + connection,
        [
            {
                "garage": site,
                "speed": "standard",
                "band": "first 10 kWh",
                "cents_per_kwh": 37,
            },
            {
                "garage": site,
                "speed": "standard",
                "band": "only kWh above 10",
                "cents_per_kwh": 28,
            },
            {
                "garage": site,
                "speed": "standard",
                "connection_cents_per_session": connection,
            },
        ],
        [
            {
                "garage": site,
                "speed": "rapid",
                "band": "first 10 kWh",
                "cents_per_kwh": 49,
            },
            {
                "garage": site,
                "speed": "rapid",
                "band": "only kWh above 10",
                "cents_per_kwh": 41,
            },
            {"garage": site, "speed": "rapid", "connection_cents_per_session": 95},
            {
                "garage": neighbor,
                "speed": "standard",
                "connection_cents_per_session": 55,
            },
        ],
    )


def digest(key):
    return hashlib.sha256(f"tariff/{key}".encode()).hexdigest()


def make_case(quote, side, render):
    group = f"tariff-{quote.name}"
    views = {
        "search": quote.proof + quote.others,
        "availability": [
            {"site": s, "open_now": True} for s in (quote.site, quote.neighbor)
        ],
        "trip": [
            {"site": quote.site, "minutes": 14},
            {"site": quote.neighbor, "minutes": 9},
        ],
    }
    for view, rows in views.items():
        views[view] = [
            {**row, "id": "r" + digest(f"{group}/{view}/{i}")[:10]}
            for i, row in enumerate(rows)
        ]
    evidence = [r["id"] for r in views["search"][: len(quote.proof)]]
    for rows in views.values():
        rows.sort(key=lambda row: digest(row["id"]), reverse=bool(render))

    fits = quote.total < quote.limit if quote.strict else quote.total <= quote.limit
    turn = {
        "prompt": quote.prompt,
        "views": views,
        "required_reads": ["search"],
        "proofs": [evidence],
        "expected": {
            "decision": "recommend" if fits else "unavailable",
            "evidence": evidence,
        },
        "reference": f"{'Yes' if fits else 'No'}. The total is ${dollars(quote.total)}.",
        "rubric": {
            "total_cents": quote.total,
            "limit_cents": quote.limit,
            "strict": quote.strict,
            "quantity": quote.quantity,
            "intent": "check",
        },
    }
    return {
        "group": group,
        "pair": group,
        "city": quote.city,
        "skill": "tariff",
        "family": "tariffs",
        "side": side,
        "render": render,
        "suite": "fresh",
        "depth": 0,
        "interruptions": [],
        "turns": [turn],
    }


def generate():
    cases = [
        make_case(quote, side, render)
        for side in (0, 1)
        for quote in situations(side)
        for render in (0, 1)
    ]
    cases.sort(key=lambda c: digest(f"{c['group']}/{c['side']}/{c['render']}"))
    return [dict(case, id=f"V{i:02}") for i, case in enumerate(cases, 1)]


def data():
    return "".join(
        json.dumps(c, separators=(",", ":")) + "\n" for c in generate()
    ).encode()


if __name__ == "__main__":
    OUTPUT.parent.mkdir(exist_ok=True, parents=True)
    OUTPUT.write_bytes(data())
