"""Independent everyday price questions using the public confirmation case format."""

import hashlib
import json
from pathlib import Path

from scripts.luna_confirm_posted import build_turn, digest, usd

OUTPUT = Path(__file__).resolve().parents[1] / "research/luna-stress/posted.jsonl"


def rates(side, site, branch, item, other, prices, fees, nearby, categories=()):
    """Build a small price list. Adjacent products and branches are held fixed."""
    fee = "mandatory fee once per order"

    def row(place, tariff, cents, category=0):
        record = {"site": place, "tariff": tariff, "usd": usd(cents)}
        if categories:
            record["category"] = categories[category]
        return record

    other_price, branch_price, branch_fee, *alternate = nearby
    records = {
        "unit": row(site, item, prices[side]),
        "charge": row(site, fee, fees[side]),
        "alternate": row(site, other, other_price),
        "branch": row(branch, item, branch_price),
        "branch_fee": row(branch, fee, branch_fee),
    }
    if categories:
        alt_price, alt_fee = alternate
        records["different_rate"] = row(site, item, alt_price, 1)
        records["different_fee"] = row(site, fee, alt_fee, 1)
    return site, branch, records


def situations(side):
    """Each side changes exactly one posted fact. All money is in cents."""
    yield (
        "keycopies",
        "Alderwick",
        (
            "Four plain brass key copies at Halfmoon Locks, all on one receipt. "
            "I've got $16 cash. Is that enough after the fee, and how much would I pay?"
        ),
        4,
        1600,
        False,
        4 * 365 + (140, 165)[side],
        rates(
            side,
            "Halfmoon Locks",
            "Halfmoon Locks West",
            "plain brass key copy",
            "painted brass key copy",
            (365, 365),
            (140, 165),
            (425, 395, 100),
        ),
    )
    yield (
        "lockers",
        "Kestrel Bend",
        (
            "Would renting three large lockers together at Portico Pool for a half day "
            "come in below $13.50? Just need the final figure with the fee and a quick yes or no."
        ),
        3,
        1350,
        True,
        3 * (415, 400)[side] + 105,
        rates(
            side,
            "Portico Pool",
            "Portico Pool Annex",
            "large locker",
            "small locker",
            (415, 400),
            (105, 105),
            (275, 375, 150, 700, 175),
            ("half day", "full day"),
        ),
    )
    yield (
        "microfilm",
        "Old Rushford",
        (
            "For a family history project I want 14 microfilm scans from Attic Archives. "
            "Can you work out the bill for one request, including their fee, and check it "
            "against my maximum of $11.10?"
        ),
        14,
        1110,
        False,
        14 * 65 + (210, 190)[side],
        rates(
            side,
            "Attic Archives",
            "Attic Archives County Branch",
            "microfilm scan",
            "photograph scan",
            (65, 65),
            (210, 190),
            (85, 70, 125),
        ),
    )
    yield (
        "knots",
        "Limecross",
        (
            "How much for half a dozen cinnamon knots from The Pink Oven with the order fee? "
            "Tell me if that leaves me any change from $19."
        ),
        6,
        1900,
        True,
        6 * (275, 285)[side] + 190,
        rates(
            side,
            "The Pink Oven",
            "The Pink Oven Express",
            "cinnamon knot",
            "cardamom knot",
            (275, 285),
            (190, 190),
            (295, 255, 215),
        ),
    )
    yield (
        "matinee",
        "Ash Landing",
        (
            "I'm pricing the matinee at Sparrow Stage for five adults. Our club can "
            "reimburse up to $47 for the whole group. What do the seats and the fee "
            "add up to in a single order? Are we covered?"
        ),
        5,
        4700,
        False,
        5 * (890, 870)[side] + 300,
        rates(
            side,
            "Sparrow Stage",
            "Sparrow Stage Studio",
            "adult seat",
            "student seat",
            (890, 870),
            (300, 300),
            (650, 995, 250, 1150, 375),
            ("matinee", "evening"),
        ),
    )
    yield (
        "folding",
        "Sunmill",
        (
            "Check the weekday rates at Beech Rentals for me. We need 11 folding chairs "
            "for one day. I promised to keep the entire rental strictly under $29.50. "
            "Does that work, and what's the exact cost with their fee?"
        ),
        11,
        2950,
        True,
        11 * 235 + (325, 400)[side],
        rates(
            side,
            "Beech Rentals",
            "Beech Rentals Lakeside",
            "folding chair per day",
            "stacking chair per day",
            (235, 235),
            (325, 400),
            (345, 220, 450, 260, 375),
            ("weekday", "weekend"),
        ),
    )
    yield (
        "catfood",
        "Linden Gate",
        (
            "Eight tins of salmon cat food in one order at Vellum Pets. Can I keep "
            "that to $15.75 or less? Include the fee in the amount you give me."
        ),
        8,
        1575,
        False,
        8 * (175, 185)[side] + 175,
        rates(
            side,
            "Vellum Pets",
            "Vellum Pets Depot",
            "tin of salmon cat food",
            "tin of tuna cat food",
            (175, 185),
            (175, 175),
            (145, 165, 225),
        ),
    )
    yield (
        "bulbs",
        "Plover Rise",
        (
            "Does a single order of 9 miniature amber bulbs from Tinker Row cost less "
            "than $12 once the fee is in there? I'd like the amount to put on my expense sheet."
        ),
        9,
        1200,
        True,
        9 * 115 + (165, 155)[side],
        rates(
            side,
            "Tinker Row",
            "Tinker Row Supply",
            "miniature amber bulb",
            "miniature clear bulb",
            (115, 115),
            (165, 155),
            (105, 125, 110),
        ),
    )
    yield (
        "film",
        "Foxhaven",
        (
            "I have two rolls of color film. Looking at Halfturn Lab's price list for "
            "developing only, can I get both done together for under $22 all in? "
            "Please quote the full charge, order fee included."
        ),
        2,
        2200,
        True,
        2 * 975 + (275, 225)[side],
        rates(
            side,
            "Halfturn Lab",
            "Halfturn Lab North",
            "roll of color film",
            "roll of black and white film",
            (975, 975),
            (275, 225),
            (925, 1045, 195, 1625, 325),
            ("developing only", "developing and prints"),
        ),
    )

    # Three different billing rules with independent price and applicability facts.
    yield (
        "rehearsal",
        "Dover Vale",
        (
            "Our duo rehearses for 95 minutes straight. Using the rates for the piano room "
            "at Blue Reed Studios, how much would that session cost? We're OK spending "
            "up to $28. Would that do it?"
        ),
        95,
        2800,
        False,
        1600 + 3 * (400, 425)[side],
        (
            "Blue Reed Studios",
            "Blue Reed Loft",
            {
                "unit": {
                    "studio": "Blue Reed Studios",
                    "room": "piano",
                    "first_hour_usd": "16.00",
                },
                "charge": {
                    "studio": "Blue Reed Studios",
                    "room": "piano",
                    "each_started_15_minutes_after_first_hour_usd": ("4.00", "4.25")[
                        side
                    ],
                },
                "other": {
                    "studio": "Blue Reed Studios",
                    "room": "drum",
                    "first_hour_usd": "18.00",
                },
                "extra": {
                    "studio": "Blue Reed Studios",
                    "room": "drum",
                    "each_started_15_minutes_after_first_hour_usd": "3.25",
                },
                "loft": {
                    "studio": "Blue Reed Loft",
                    "room": "piano",
                    "each_started_15_minutes_after_first_hour_usd": "4.50",
                },
            },
        ),
    )
    yield (
        "notebooks",
        "Redcliffe Park",
        (
            "My student discount card is valid at Finch Stationery. Will a $20 bill cover "
            "10 pocket notebooks there? Give me the checkout amount after the discount."
        ),
        10,
        2000,
        False,
        10 * 250 * (85, 80)[side] // 100,
        (
            "Finch Stationery",
            "Finch Stationery Campus",
            {
                "unit": {
                    "store": "Finch Stationery",
                    "product": "pocket notebook",
                    "price_each_usd": "2.50",
                },
                "charge": {
                    "store": "Finch Stationery",
                    "applies_to": "all notebooks",
                    "card": "student",
                    "percent_off_purchase_total": (15, 20)[side],
                },
                "other": {
                    "store": "Finch Stationery",
                    "product": "desk notebook",
                    "price_each_usd": "3.75",
                },
                "other_card": {
                    "store": "Finch Stationery",
                    "applies_to": "all notebooks",
                    "card": "teacher",
                    "percent_off_purchase_total": 25,
                },
                "campus": {
                    "store": "Finch Stationery Campus",
                    "applies_to": "all notebooks",
                    "card": "student",
                    "percent_off_purchase_total": 10,
                },
            },
        ),
    )
    yield (
        "bowls",
        "Pine Quarry",
        (
            "I need a paper bowl for each of 73 guests. How much would I spend buying "
            "the fewest whole packs I can at Parade Supplies? Let me know if it stays "
            "below $18.90."
        ),
        73,
        1890,
        True,
        (5, 6)[side] * 315,
        (
            "Parade Supplies",
            "Parade Supplies Outlet",
            {
                "unit": {
                    "retailer": "Parade Supplies",
                    "item": "paper bowls",
                    "pack_price_cents": 315,
                },
                "charge": {
                    "retailer": "Parade Supplies",
                    "item": "paper bowls",
                    "pieces_per_pack": (15, 14)[side],
                },
                "other": {
                    "retailer": "Parade Supplies",
                    "item": "paper plates",
                    "pack_price_cents": 350,
                },
                "plates": {
                    "retailer": "Parade Supplies",
                    "item": "paper plates",
                    "pieces_per_pack": 12,
                },
                "outlet": {
                    "retailer": "Parade Supplies Outlet",
                    "item": "paper bowls",
                    "pieces_per_pack": 20,
                },
            },
        ),
    )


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
    cases.sort(key=lambda c: digest(f"stress/{c['group']}/{c['side']}/{c['render']}"))
    return [{**case, "id": f"J{i:02}"} for i, case in enumerate(cases, start=1)]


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
