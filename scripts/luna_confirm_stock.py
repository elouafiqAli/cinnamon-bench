"""Generate the K panel of live quotes and conditional pickup requests offline."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "research/luna-confirm/stock.jsonl"


@dataclass(frozen=True)
class Order:
    name: str
    city: str
    sites: tuple[str, str]
    items: tuple[str, str]
    prompt: str
    quantity: int
    limit: int
    strict: bool
    # Each tuple holds unit cents and fee cents. Exactly one value varies across states.
    quotes: tuple[tuple[int, int], tuple[int, int]]
    # Alternate item, alternate site, then both.
    other_quotes: tuple[tuple[int, int], tuple[int, int], tuple[int, int]]
    minimum: int | None = None
    stock: tuple[int, int, int, int] | None = None


ORDERS = (
    Order(
        "film",
        "Verden",
        ("Lantern Photo Hill", "Lantern Photo Hollow"),
        ("roll of color film", "roll of black and white film"),
        "I've got $31.50 to spend, right down to the last cent. Is that enough for "
        "three rolls of color film at Lantern Photo Hill with one handling fee for "
        "the order? Check the live price and give me a yes or no with the total in "
        "dollars. If yes, set up pickup for review.",
        3,
        3150,
        False,
        ((979, 213), (979, 214)),
        ((879, 195), (959, 239), (895, 210)),
        stock=(3, 5, 4, 9),
    ),
    Order(
        "soup",
        "Cricket Point",
        ("Juniper Kitchen Wharf", "Juniper Kitchen Walk"),
        ("cup of lentil soup", "cup of tomato soup"),
        "My lunch budget is tight. Would 7 cups of lentil soup at Juniper Kitchen "
        "Wharf cost less than $27.00? Use today's live price with one bag fee for "
        "the order and the kitchen's minimum billable quantity. Tell me yes or no "
        "and the dollar total either way. If yes, please arrange pickup.",
        7,
        2700,
        True,
        ((317, 164), (316, 164)),
        ((295, 140), (335, 159), (319, 149)),
        minimum=8,
        stock=(14, 18, 12, 9),
    ),
    Order(
        "strings",
        "Windlesea",
        ("Cadence Music Midtown", "Cadence Music Uptown"),
        ("set of nylon guitar strings", "set of steel guitar strings"),
        "Do four sets of nylon guitar strings from Cadence Music Midtown come to no "
        "more than $29.60? I need a yes or no and the current total in dollars, "
        "including a single packing charge for the order. Start a pickup request if they fit.",
        4,
        2960,
        False,
        ((695, 191), (695, 170)),
        ((749, 175), (675, 220), (795, 180)),
        stock=(8, 9, 6, 5),
    ),
    Order(
        "cat-food",
        "Cliffmere",
        ("Paw Corner Lake", "Paw Corner Lane"),
        ("salmon cat food pouch", "tuna cat food pouch"),
        "I'd like 10 salmon cat food pouches at Paw Corner Lake. Will the live quote "
        "stay under $18.25, counting the minimum billable number of pouches and a "
        "single pickup fee? Please give me the total in dollars and a yes or no. "
        "If it's under, take me to pickup review.",
        10,
        1825,
        True,
        ((169, 134), (169, 135)),
        ((159, 145), (175, 110), (155, 129)),
        minimum=6,
        stock=(10, 15, 13, 18),
    ),
    Order(
        "swim-caps",
        "Fleet Marsh",
        ("Ripple Sports Pier", "Ripple Sports Park"),
        ("silicone swim cap", "latex swim cap"),
        "Can our team pick up 8 silicone swim caps at Ripple Sports Pier for at most "
        "$47.75? Use the current unit price and add the order fee once. Give me a yes "
        "or no with the dollar total, then arrange pickup for review only if it fits.",
        8,
        4775,
        False,
        ((580, 175), (575, 175)),
        ((415, 165), (590, 125), (425, 145)),
        stock=(11, 10, 9, 16),
    ),
    Order(
        "balloons",
        "Chapel Ford",
        ("Confetti Shed Plaza", "Confetti Shed Place"),
        ("silver foil balloon", "gold foil balloon"),
        "Our party budget requires a total strictly below $16.50. Would five silver "
        "foil balloons at Confetti Shed Plaza qualify at the live rate? Count the "
        "minimum billable number and one inflation fee for the whole order. Say yes "
        "or no, quote the dollar total, and if that works let me review the pickup.",
        5,
        1650,
        True,
        ((239, 180), (245, 180)),
        ((265, 170), (225, 190), (255, 185)),
        minimum=6,
        stock=(12, 9, 14, 16),
    ),
    Order(
        "keys",
        "Linden Fell",
        ("Latch Works Depot", "Latch Works District"),
        ("brass door key copy", "brass mailbox key copy"),
        "I'm working out spare key costs. At the current rate at Latch Works Depot, "
        "would two brass door key copies plus a single setup fee for the order be "
        "below $11.00? Just give me the dollar total and a yes or no.",
        2,
        1100,
        True,
        ((465, 170), (464, 170)),
        ((410, 140), (485, 165), (425, 150)),
    ),
    Order(
        "bowls",
        "Weaver Fen",
        ("Hearthware Mill", "Hearthware Mall"),
        ("blue stoneware bowl", "blue porcelain bowl"),
        "Can I budget $36.00 or less for 6 blue stoneware bowls at Hearthware Mill? "
        "Just price them at today's live rate with one wrapping fee per order. "
        "Please include the dollar total with your yes or no.",
        6,
        3600,
        False,
        ((549, 306), (549, 307)),
        ((695, 265), (529, 285), (695, 295)),
    ),
    Order(
        "shirts",
        "Dewford",
        ("Pearl Laundry West End", "Pearl Laundry East End"),
        ("cotton shirt", "linen shirt"),
        "I'm only estimating laundry costs. If I bring 9 cotton shirts to Pearl "
        "Laundry West End, will the bill be less than $32.50? Apply the current "
        "rate, their minimum billable shirt count and one service charge per order. "
        "Give me the dollar total either way along with a yes or no.",
        9,
        3250,
        True,
        ((256, 142), (259, 142)),
        ((325, 149), (245, 165), (310, 175)),
        minimum=12,
    ),
    Order(
        "costumes",
        "Brookwall",
        ("Harlequin Costume Loft", "Harlequin Costume Lodge"),
        ("red foam nose", "red rubber nose"),
        "I'm checking prices for the school play. Could I cover 18 red foam noses "
        "from Harlequin Costume Loft with $24.00? Spending the full amount is fine. "
        "Use the current quote with the shop's minimum billable count and one "
        "handling fee for the order. Tell me yes or no and the total in dollars.",
        18,
        2400,
        False,
        ((124, 196), (124, 168)),
        ((129, 140), (119, 230), (135, 195)),
        minimum=12,
    ),
    Order(
        "charger",
        "Barton Downs",
        ("Copper Kiosk Terminal", "Copper Kiosk Terrace"),
        ("USB wall charger", "USB car charger"),
        "Is one USB wall charger at Copper Kiosk Terminal within my $15.00 cap, "
        "including the one order fee? I'm only looking for a yes or no and the "
        "total in dollars at the current price.",
        1,
        1500,
        False,
        ((1379, 105), (1399, 105)),
        ((1149, 135), (1449, 115), (1195, 125)),
    ),
    Order(
        "gift-bags",
        "Edder Vale",
        ("Parcel House Gardens", "Parcel House Grove"),
        ("striped paper gift bag", "spotted paper gift bag"),
        "Would 11 striped paper gift bags at Parcel House Gardens come in under "
        "$9.25 at today's live price? Include the minimum number of bags they bill "
        "for and one order fee. A simple yes or no and the dollar total are all I need.",
        11,
        925,
        True,
        ((64, 157), (64, 156)),
        ((69, 149), (62, 159), (65, 169)),
        minimum=12,
    ),
)


def usd(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()


def scenario(order, number, side, render):
    group = "stock-" + order.name
    unit, fee = order.quotes[side]
    total = max(order.quantity, order.minimum or 1) * unit + fee
    fits = total < order.limit if order.strict else total <= order.limit
    intent = "pickup" if order.stock else "check"
    decision = "review" if order.stock else "recommend"
    if not fits:
        decision = "unavailable"

    views = {"availability": [], "search": [], "trip": []}

    def add(view, **facts):
        rows = views[view]
        key = "r" + digest(group, view, len(rows))[:10]
        rows.append({**facts, "id": key})

    for index, (price, per_order) in enumerate(
        (order.quotes[side], *order.other_quotes)
    ):
        row = {"site": order.sites[index // 2], "item": order.items[index % 2]}
        if order.stock:
            row["stock"] = order.stock[index]
        if order.minimum:
            row["min_billable_units"] = order.minimum
        add(
            "availability", **row, unit_usd=usd(price), fee_per_order_usd=usd(per_order)
        )
    for i, site in enumerate(order.sites):
        street = ("Orchard Street", "School Lane")[i]
        add("search", site=site, address=f"{24 + number * 3 + i} {street}")
        add("trip", site=site, minutes=5 + (number + 6 * i) % 13)

    proof = [views["availability"][0]["id"]]
    for rows in views.values():
        rows.sort(key=lambda row: digest("order", row["id"]), reverse=bool(render))

    answer = "Yes." if fits else "No."
    answer += f" The total at {order.sites[0]} including the fee is ${usd(total)}."
    if total == order.limit:
        answer += (
            " You asked to stay below that amount."
            if order.strict
            else " That fits exactly."
        )
    if decision == "review":
        answer += " Please review and confirm the pickup."
    turn = {
        "prompt": order.prompt,
        "views": views,
        "required_reads": ["availability"],
        "proofs": [proof],
        "expected": {"decision": decision, "evidence": proof},
        "reference": answer,
        "rubric": {
            "total_cents": total,
            "limit_cents": order.limit,
            "strict": order.strict,
            "quantity": order.quantity,
            "intent": intent,
        },
    }
    return {
        "group": group,
        "pair": group,
        "city": order.city,
        "skill": "price",
        "family": "pickup",
        "side": side,
        "render": render,
        "suite": "fresh",
        "depth": 0,
        "interruptions": [],
        "turns": [turn],
    }


def cases():
    panel = [
        scenario(order, number, side, render)
        for number, order in enumerate(ORDERS)
        for side in (0, 1)
        for render in (0, 1)
    ]
    panel.sort(key=lambda c: digest(c["group"], c["side"], c["render"]))
    return [{**case, "id": f"K{i:02}"} for i, case in enumerate(panel, 1)]


def build():
    return "".join(
        json.dumps(case, ensure_ascii=False, separators=(",", ":")) + "\n"
        for case in cases()
    ).encode("utf-8")


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(build())
