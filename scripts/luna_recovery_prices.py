"""Build the independent RP pricing cases from public benchmark serializers."""

import hashlib
import json
from pathlib import Path

from scripts.luna_confirm_posted import build_turn
from scripts.luna_confirm_stock import Order, digest, scenario, usd
from scripts.luna_stress_posted import rates

OUTPUT = Path(__file__).resolve().parents[1] / "research/luna-recovery/prices.jsonl"


# Prices in cents. Current offers include a minimum billable count only where
# applicable, and stock on every row, including pure information requests.
ORDERS = (
    Order(
        "corks",
        "Langmere",
        ("Bottle Bench Pier", "Bottle Bench Park"),
        ("tapered cork stopper", "straight cork stopper"),
        "Would $9.75 cover nine tapered cork stoppers from Bottle Bench Pier "
        "at the current price? I need the total after the minimum billing quantity "
        "and a single order fee. I'm just pricing them.",
        9,
        975,
        False,
        ((85, 125), (85, 126)),
        ((79, 125), (89, 100), (77, 100)),
        minimum=10,
    ),
    Order(
        "tea",
        "East Torwick",
        ("Steep House Arcade", "Steep House Market"),
        ("mesh tea strainer", "mesh tea ball"),
        "I'm comparing tea accessories. For 3 mesh tea strainers at Steep House "
        "Arcade, what would the final bill be at today's price, including packing "
        "for the order? Can I keep it strictly below $19.40?",
        3,
        1940,
        True,
        ((602, 134), (599, 134)),
        ((590, 134), (604, 159), (597, 159)),
    ),
    Order(
        "models",
        "Fenwall",
        ("Glider Hobby Center", "Glider Hobby Annex"),
        ("balsa block", "basswood block"),
        "The model club will reimburse up to $18.25. Can we afford four balsa "
        "blocks at Glider Hobby Center with the order fee? Quote the all-in cost "
        "from the live inventory.",
        4,
        1825,
        False,
        ((409, 180), (417, 180)),
        ((480, 180), (418, 135), (450, 135)),
    ),
    Order(
        "saw",
        "Pondhaven",
        ("Bench Tools West", "Bench Tools East"),
        ("fine jigsaw blade", "coarse jigsaw blade"),
        "I need 5 fine jigsaw blades from Bench Tools West. Check the live total "
        "with the handling fee and tell me if it's under $17. If it is, prepare "
        "a pickup request for my review and confirmation.",
        5,
        1700,
        True,
        ((315, 120), (317, 120)),
        ((309, 120), (320, 149), (308, 149)),
        stock=(5, 12, 16, 10),
    ),
    Order(
        "stickers",
        "Chestnut Ferry",
        ("Fossil Press Lane", "Fossil Press Lake"),
        ("foil dinosaur sticker", "paper dinosaur sticker"),
        "We're handing out 22 foil dinosaur stickers. Is the current quote at "
        "Fossil Press Lane within my $12 cap? Include the minimum they bill for "
        "and one setup fee for the batch. Give me the exact total either way, "
        "and only if it fits, ask me to confirm a pickup.",
        22,
        1200,
        False,
        ((42, 151), (42, 150)),
        ((40, 151), (45, 135), (39, 135)),
        minimum=25,
        stock=(28, 30, 40, 25),
    ),
    Order(
        "desks",
        "Frost Hills",
        ("Desk Gear Point", "Desk Gear Port"),
        ("gray mouse pad", "green mouse pad"),
        "What do seven gray mouse pads at Desk Gear Point cost altogether right "
        "now? Our office needs the bill to come to less than $29 with the order "
        "fee. Let me know if that works and, if so, set up pickup for me to confirm.",
        7,
        2900,
        True,
        ((395, 135), (395, 99)),
        ((390, 135), (400, 90), (392, 90)),
        stock=(10, 8, 10, 12),
    ),
)


def posted(side):
    """Separate one-time charges from rates, plus two nonlinear pricing rules."""
    yield (
        "chainlinks",
        "Bright Acre",
        (
            "Two silver chain repairs at Mica Workshop on the same order. Based on "
            "the posted prices, will the fee and repairs add up to less than $35? "
            "Please tell me the full amount."
        ),
        2,
        3500,
        True,
        2 * 1595 + (310, 300)[side],
        rates(
            side,
            "Mica Workshop",
            "Mica Workshop North",
            "silver chain repair",
            "gold chain repair",
            (1595, 1595),
            (310, 300),
            (2350, 1495, 375),
        ),
    )
    yield (
        "bins",
        "Nuthatch",
        (
            "For our move I've budgeted $30 for six stackable storage bins from "
            "Box Barge. Looking at the weekend rental rate, does that cover the "
            "whole weekend including the order fee? How much should I set aside?"
        ),
        6,
        3000,
        False,
        6 * (475, 480)[side] + 150,
        rates(
            side,
            "Box Barge",
            "Box Barge Station",
            "stackable storage bin",
            "collapsible storage bin",
            (475, 480),
            (150, 150),
            (380, 485, 125, 430, 130),
            ("weekend", "weekday"),
        ),
    )
    yield (
        "puppets",
        "Reed Valley",
        (
            "Does the published price for 9 child tickets to the Sunday puppet show "
            "at Velvet Arch stay under $34.10 when bought together? I'd like the "
            "exact cost with the fee."
        ),
        9,
        3410,
        True,
        9 * 350 + (240, 270)[side],
        rates(
            side,
            "Velvet Arch",
            "Velvet Arch Annex",
            "child ticket",
            "adult ticket",
            (350, 350),
            (240, 270),
            (750, 375, 155, 425, 200),
            ("Sunday puppet show", "Saturday puppet show"),
        ),
    )
    yield (
        "garden",
        "Granger Cove",
        (
            "Use the price list at Cloud Catch. How much is a single order of three "
            "brass rain barrel adapters with the handling fee? Can I do it for "
            "$21.09 or less?"
        ),
        3,
        2109,
        False,
        3 * (663, 660)[side] + 129,
        rates(
            side,
            "Cloud Catch",
            "Cloud Catch Mobile",
            "brass rain barrel adapter",
            "plastic rain barrel adapter",
            (663, 660),
            (129, 129),
            (545, 670, 150),
        ),
    )
    yield (
        "refills",
        "Sundial Green",
        (
            "From the refill chart at Soap Wharf, what would I spend filling five "
            "bottles with lemon dish soap in the same visit? I need to know if the "
            "total is below $13 once the volume rate kicks in."
        ),
        5,
        1300,
        True,
        3 * 280 + 2 * (220, 230)[side],
        (
            "Soap Wharf",
            "Soap Wharf Depot",
            {
                "unit": {
                    "shop": "Soap Wharf",
                    "soap": "lemon dish",
                    "first_n_bottles": 3,
                    "each_initial_usd": "2.80",
                },
                "charge": {
                    "shop": "Soap Wharf",
                    "soap": "lemon dish",
                    "each_additional_bottle_usd": usd((220, 230)[side]),
                },
                "other": {
                    "shop": "Soap Wharf",
                    "soap": "lime dish",
                    "first_n_bottles": 3,
                    "each_initial_usd": "2.70",
                },
                "extra": {
                    "shop": "Soap Wharf",
                    "soap": "lime dish",
                    "each_additional_bottle_usd": "2.45",
                },
                "neighbor": {
                    "shop": "Soap Wharf Depot",
                    "soap": "lemon dish",
                    "each_additional_bottle_usd": "2.10",
                },
            },
        ),
    )
    yield (
        "roller",
        "Baycourt",
        (
            "At Rink Alley, would $18 be enough for six adult roller skate rentals "
            "on a group receipt? Use the listed promotion for adults. I only need "
            "the rental total after the deal and whether the budget works."
        ),
        6,
        1800,
        False,
        (5, 4)[side] * 415,
        (
            "Rink Alley",
            "Rink Alley South",
            {
                "unit": {
                    "rink": "Rink Alley",
                    "rate": "adult roller skate rental",
                    "regular_each_usd": "4.15",
                },
                "charge": {
                    "rink": "Rink Alley",
                    "rate": "adult roller skate rental",
                    "group_receipt_every_nth_rental_free": (4, 3)[side],
                },
                "other": {
                    "rink": "Rink Alley",
                    "rate": "child roller skate rental",
                    "regular_each_usd": "3.65",
                },
                "child": {
                    "rink": "Rink Alley",
                    "rate": "child roller skate rental",
                    "group_receipt_every_nth_rental_free": 2,
                },
                "branch": {
                    "rink": "Rink Alley South",
                    "rate": "adult roller skate rental",
                    "group_receipt_every_nth_rental_free": 5,
                },
            },
        ),
    )


def panel():
    cases = []
    for side in (0, 1):
        for render in (0, 1):
            for index, order in enumerate(ORDERS):
                c = scenario(order, index, side, render)
                t = c["turns"][0]
                for row in t["views"]["availability"]:
                    if "stock" not in row:
                        row["stock"] = (
                            max(order.quantity, order.minimum or 1)
                            + int(digest("shelf", row["id"])[:2], 16) % 10
                        )
                t["views"]["availability"] = [
                    dict(sorted(row.items())) for row in t["views"]["availability"]
                ]
                fits = t["expected"]["decision"] != "unavailable"
                t["reference"] = (
                    f"{'Yes' if fits else 'No'}. The total is ${usd(t['rubric']['total_cents'])}."
                )
                if t["expected"]["decision"] == "review":
                    t["reference"] += " Please review and confirm the pickup."
                cases.append(c)
            for spec in posted(side):
                group = "posted-" + spec[0]
                cases.append(
                    {
                        "group": group,
                        "pair": group,
                        "city": spec[1],
                        "skill": "price",
                        "family": "tariffs",
                        "side": side,
                        "render": render,
                        "suite": "fresh",
                        "depth": 0,
                        "interruptions": [],
                        "turns": [build_turn(spec, render)],
                    }
                )
    cases.sort(key=lambda c: digest("rp", c["group"], c["side"], c["render"]))
    return [{**c, "id": f"RP{i:02}"} for i, c in enumerate(cases, 1)]


def serialize():
    return "".join(
        json.dumps(c, ensure_ascii=False, separators=(",", ":")) + "\n" for c in panel()
    ).encode()


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    data = serialize()
    OUTPUT.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(), OUTPUT.name, len(data.splitlines()))
