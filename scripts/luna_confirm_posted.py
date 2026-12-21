"""Generate the independent posted-price confirmation cases, offline.

Each price pair is written in side order. The authored rows precede the
presentation shuffle, so a changed price never changes an ID or row position.
"""

import hashlib
import json
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "research/luna-confirm/posted.jsonl"


def usd(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def split(side, site, neighbor, item, other, units, fees, categories=()):
    """Publish one applicable unit price and order charge among related prices."""
    fee = "mandatory fee once per order"

    def rate(place, tariff, price, category=0):
        row = {"site": place, "tariff": tariff, "usd": usd(price)}
        if categories:
            row["category"] = categories[category]
        return row

    rows = {
        "unit": rate(site, item, units[side]),
        "charge": rate(site, fee, fees[side]),
        "other": rate(site, other, units[0] + 95),
        "neighbor": rate(neighbor, item, units[0] - 15),
        "elsewhere": rate(neighbor, fee, fees[0] + 80),
    }
    if categories:
        rows["category"] = rate(site, item, units[0] + 65, 1)
        rows["extra"] = rate(site, fee, fees[0] - 45, 1)
    return site, neighbor, rows


def situations(side):
    """One question per situation, with amounts in integer cents."""
    yield (
        "herbs",
        "Mintwater",
        (
            "I'm budgeting for 7 bunches of fresh basil from Lark Kitchen Garden. "
            "At the posted prices, is one order with the fee under $18.00? "
            "Give me a yes or no and the total."
        ),
        7,
        1800,
        True,
        7 * 235 + (155, 154)[side],
        split(
            side,
            "Lark Kitchen Garden",
            "Lark Market Garden",
            "bunch of fresh basil",
            "bunch of fresh thyme",
            (235, 235),
            (155, 154),
        ),
    )
    yield (
        "soup",
        "Cinder Glen",
        (
            "We have $49.50 to spend, including the order fee. Does that cover "
            "11 bowls of lentil soup in one order from Wicker Cafe? "
            "Use the menu prices and tell me the total along with your yes or no."
        ),
        11,
        4950,
        False,
        11 * (422, 423)[side] + 308,
        split(
            side,
            "Wicker Cafe",
            "Wicker Cafe East",
            "bowl of lentil soup",
            "bowl of squash soup",
            (422, 423),
            (308, 308),
        ),
    )
    yield (
        "mounts",
        "Border Mill",
        (
            "What's the total on the posted price list for 5 ivory mat boards at "
            "Gable Frames, counting the fee for one order? I need a yes or no "
            "on whether that's less than $36.00."
        ),
        5,
        3600,
        True,
        5 * (664, 665)[side] + 275,
        split(
            side,
            "Gable Frames",
            "Gable Frames Outlet",
            "ivory mat board",
            "ivory backing board",
            (664, 665),
            (275, 275),
        ),
    )
    yield (
        "aprons",
        "Linen Cove",
        (
            "Can we keep the total at or below $17.25 for 8 cotton aprons at "
            "Juniper Laundry? Use the posted wash only rate and include the fee for "
            "a single order. Please give the amount and a yes or no."
        ),
        8,
        1725,
        False,
        8 * 180 + (286, 285)[side],
        split(
            side,
            "Juniper Laundry",
            "Juniper Laundry South",
            "cotton apron",
            "canvas apron",
            (180, 180),
            (286, 285),
            ("wash only", "wash and press"),
        ),
    )
    yield (
        "quarry",
        "Flint Dell",
        (
            "At the rates listed by Fossil Bluff, would 3 junior tickets for the "
            "quarry tour cost strictly less than $24.25 in one order, fee included? "
            "Say yes or no and include the total."
        ),
        3,
        2425,
        True,
        3 * (735, 734)[side] + 220,
        split(
            side,
            "Fossil Bluff",
            "Fossil Point",
            "junior ticket",
            "adult ticket",
            (735, 734),
            (220, 220),
            ("quarry tour", "cavern tour"),
        ),
    )
    yield (
        "labels",
        "Barleywick",
        (
            "Rill Nursery lists wooden plant labels. For 18 of those in one "
            "order including the fee, is $12.00 enough? I'd like the total "
            "from the posted rates and a yes or no."
        ),
        18,
        1200,
        False,
        18 * 58 + (156, 157)[side],
        split(
            side,
            "Rill Nursery",
            "Rill Nursery Depot",
            "wooden plant label",
            "metal plant label",
            (58, 58),
            (156, 157),
        ),
    )
    yield (
        "flasks",
        "Swift Falls",
        (
            "Our gear budget tops out at $17.10. Using the day rental price list at "
            "Mallow Outfitters, would 4 vacuum flasks fit that budget in one order "
            "with the fee? Give the total and a yes or no."
        ),
        4,
        1710,
        False,
        4 * (366, 365)[side] + 250,
        split(
            side,
            "Mallow Outfitters",
            "Mallow River Outfitters",
            "vacuum flask",
            "water jug",
            (366, 365),
            (250, 250),
            ("day rental", "weekend rental"),
        ),
    )
    yield (
        "socks",
        "Woolbrook",
        (
            "Going by the posted prices at Heather Knits, can I stay below $57.00 "
            "for a single order of 12 pairs of wool socks? Please answer yes or no "
            "and give the total with the order fee."
        ),
        12,
        5700,
        True,
        12 * 440 + (419, 420)[side],
        split(
            side,
            "Heather Knits",
            "Heather Knits Studio",
            "pair of wool socks",
            "pair of wool gloves",
            (440, 440),
            (419, 420),
        ),
    )
    yield (
        "sharpening",
        "Briar Acres",
        (
            "I'm comparing costs for sharpening 6 mower blades. Does the posted "
            "standard service rate at Bracken Tool Shop put one order at no more "
            "than $31.00 including the fee? Give a yes or no with the total."
        ),
        6,
        3100,
        False,
        6 * 465 + (310, 311)[side],
        split(
            side,
            "Bracken Tool Shop",
            "Bracken Tool Shed",
            "sharpening per mower blade",
            "sharpening per saw blade",
            (465, 465),
            (310, 311),
            ("standard service", "express service"),
        ),
    )

    # These use separate billing rules. Their correct answers are still
    # fully specified by the posted records, just like the simpler questions.
    yield (
        "postcards",
        "Whaler Bay",
        (
            "If I take home 10 lighthouse postcards from Dune Gift Shop in one "
            "purchase, is the total after the posted multi-buy offer under $12.40? "
            "Please tell me yes or no and how much in total."
        ),
        10,
        1240,
        True,
        (10 - 10 // 4) * (154, 155)[side],
        (
            "Dune Gift Shop",
            "Dune Pier Shop",
            {
                "unit": {
                    "shop": "Dune Gift Shop",
                    "card": "lighthouse",
                    "each_cents": (154, 155)[side],
                },
                "charge": {
                    "shop": "Dune Gift Shop",
                    "card": "lighthouse",
                    "offer": "Every fourth card is free in the same purchase",
                },
                "other": {
                    "shop": "Dune Gift Shop",
                    "card": "lifeboat",
                    "each_cents": 130,
                },
                "special": {
                    "shop": "Dune Gift Shop",
                    "card": "lifeboat",
                    "offer": "Every sixth card is free in the same purchase",
                },
                "pier": {
                    "shop": "Dune Pier Shop",
                    "card": "lighthouse",
                    "each_cents": 140,
                },
            },
        ),
    )
    yield (
        "weighing",
        "Windbarrow",
        (
            "At Forge Scales, would a single load of 80 pounds of clean rubble "
            "cost at most $9.50 to drop off? Use the posted disposal rates, including "
            "the minimum charge. I need a yes or no and the total."
        ),
        80,
        950,
        False,
        max(80 * 11, (951, 950)[side]),
        (
            "Forge Scales",
            "Forge Tip",
            {
                "unit": {
                    "yard": "Forge Scales",
                    "load": "clean rubble",
                    "cents_per_pound": 11,
                },
                "charge": {
                    "yard": "Forge Scales",
                    "load": "clean rubble",
                    "minimum_bill_cents_per_load": (951, 950)[side],
                },
                "other": {
                    "yard": "Forge Scales",
                    "load": "mixed rubble",
                    "cents_per_pound": 19,
                },
                "mixed": {
                    "yard": "Forge Scales",
                    "load": "mixed rubble",
                    "minimum_bill_cents_per_load": 1300,
                },
                "tip": {
                    "yard": "Forge Tip",
                    "load": "clean rubble",
                    "minimum_bill_cents_per_load": 740,
                },
            },
        ),
    )
    yield (
        "bottles",
        "Saffron End",
        (
            "For 6 glass bottles of pear juice at Copper Orchard, would the "
            "upfront cost be less than $21.00 before I return any bottles? "
            "Give a yes or no and the total at the listed prices, deposits included."
        ),
        6,
        2100,
        True,
        6 * (225 + (125, 124)[side]),
        (
            "Copper Orchard",
            "Copper Orchard Stall",
            {
                "unit": {
                    "seller": "Copper Orchard",
                    "juice": "pear",
                    "container": "glass",
                    "drink_cents_per_bottle": 225,
                },
                "charge": {
                    "seller": "Copper Orchard",
                    "container": "glass",
                    "refundable_deposit_cents_per_bottle": (125, 124)[side],
                },
                "other": {
                    "seller": "Copper Orchard",
                    "juice": "apple",
                    "container": "glass",
                    "drink_cents_per_bottle": 200,
                },
                "plastic": {
                    "seller": "Copper Orchard",
                    "container": "plastic",
                    "refundable_deposit_cents_per_bottle": 25,
                },
                "stall": {
                    "seller": "Copper Orchard Stall",
                    "container": "glass",
                    "refundable_deposit_cents_per_bottle": 75,
                },
            },
        ),
    )


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def build_turn(spec, render):
    name, _, prompt, quantity, limit, strict, total, (site, neighbor, prices) = spec
    sources = {
        "search": prices,
        "availability": {
            "local": {"site": site, "open_now": True},
            "away": {"site": neighbor, "open_now": True},
        },
        "trip": {
            "local": {"site": site, "minutes": 12},
            "away": {"site": neighbor, "minutes": 8},
        },
    }

    def row_id(view, key):
        return "r" + digest(f"posted/{name}/{view}/{key}")[:10]

    views = {}
    for view, records in sources.items():
        keys = sorted(
            records, key=lambda k: digest(f"{name}/{view}/{k}"), reverse=render == 1
        )
        views[view] = [{**records[k], "id": row_id(view, k)} for k in keys]
    proof = [row_id("search", key) for key in ("unit", "charge")]
    fits = total < limit if strict else total <= limit
    return {
        "prompt": prompt,
        "views": views,
        "required_reads": ["search"],
        "proofs": [proof],
        "expected": {
            "decision": "recommend" if fits else "unavailable",
            "evidence": proof,
        },
        "reference": f"{'Yes' if fits else 'No'}. The total is ${usd(total)}.",
        "rubric": {
            "total_cents": total,
            "limit_cents": limit,
            "strict": strict,
            "quantity": quantity,
            "intent": "check",
        },
    }


def panel():
    cases = []
    for side in (0, 1):
        for spec in situations(side):
            group = "posted-" + spec[0]
            for render in (0, 1):
                cases.append(
                    {
                        "group": group,
                        "pair": group,
                        "city": spec[1],
                        "skill": "tariff",
                        "family": "tariffs",
                        "side": side,
                        "render": render,
                        "suite": "fresh",
                        "depth": 0,
                        "interruptions": [],
                        "turns": [build_turn(spec, render)],
                    }
                )
    cases.sort(key=lambda c: digest(f"{c['group']}/{c['side']}/{c['render']}"))
    return [{**case, "id": f"F{i:02}"} for i, case in enumerate(cases, start=1)]


def serialize():
    return "".join(
        json.dumps(case, ensure_ascii=False, separators=(",", ":")) + "\n"
        for case in panel()
    ).encode()


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    data = serialize()
    OUTPUT.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(), OUTPUT.name, len(data.splitlines()))
