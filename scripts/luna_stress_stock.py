"""Build the S panel of price questions and pickup requests without model calls.

Run with python -m scripts.luna_stress_stock. The earlier stock serializer
supplies the common case schema and deterministic evidence and row ordering.
"""

import json
from pathlib import Path

from scripts.luna_confirm_stock import Order, digest, scenario

OUTPUT = Path(__file__).resolve().parents[1] / "research/luna-stress/stock.jsonl"

# An Order with no pickup stock specified is a price inquiry. Such inquiries
# also receive stock facts below, so row shape does not signal the right action.
ORDERS = (
    Order(
        "preserving",
        "East Hazelwick",
        ("Clover Pantry Arcade", "Clover Pantry Square"),
        ("glass jam jar", "glass spice jar"),
        "We're making marmalade this weekend. I've got $25.40 left for eight "
        "glass jam jars from Clover Pantry Arcade. Does that cover it, right down "
        "to the last penny? Price check only. I'd like the final figure with "
        "the flat packing fee included.",
        8,
        2540,
        False,
        ((289, 228), (289, 231)),
        ((185, 220), (295, 190), (210, 190)),
    ),
    Order(
        "mounting",
        "Pearhill",
        ("Parade Art Annex", "Parade Art Main"),
        ("sheet of ivory mat board", "sheet of white mat board"),
        "The art club can only reimburse me if the bill comes to less than "
        "$13.90. How much would 11 sheets of ivory mat board cost at Parade Art "
        "Annex today? Factor in the minimum they bill for and the cutting fee "
        "they charge once per order. Let me know if that qualifies.",
        11,
        1390,
        True,
        ((105, 130), (104, 130)),
        ((98, 145), (103, 140), (99, 149)),
        minimum=12,
    ),
    Order(
        "baggage",
        "Carrow Heights",
        ("Roving Goods Concourse", "Roving Goods Terminal"),
        ("lockable luggage strap", "elastic luggage strap"),
        "Quick quote, please. Two lockable luggage straps at Roving Goods "
        "Concourse, plus a single handling charge. Is $37.25 or less realistic "
        "at the current price? What's the exact total?",
        2,
        3725,
        False,
        ((1790, 148), (1790, 145)),
        ((990, 125), (1745, 155), (1030, 140)),
    ),
    Order(
        "wayfinding",
        "South Fenwick",
        ("Ridgeline Outfitters Barn", "Ridgeline Outfitters Shed"),
        ("orange trail marker", "yellow trail marker"),
        "Could you settle a bet? I reckon six orange trail markers at Ridgeline "
        "Outfitters Barn will still come in under $10 even after the order fee. "
        "Check the minimum billing quantity too. Am I right? Show me what the "
        "whole lot would cost.",
        6,
        1000,
        True,
        ((132, 202), (133, 202)),
        ((121, 210), (135, 195), (126, 180)),
        minimum=4,
    ),
    Order(
        "crochet",
        "Whistle Cove",
        ("Thimble Loft Riverside", "Thimble Loft Hillside"),
        ("skein of moss green yarn", "skein of mint green yarn"),
        "I'm pricing a scarf pattern. For 5 skeins of moss green yarn at "
        "Thimble Loft Riverside, can I keep the total to at most $29.99? "
        "Allow for the shop's minimum billable quantity and one winding fee "
        "for the batch. I need the amount to put in my spreadsheet either way.",
        5,
        2999,
        False,
        ((560, 199), (561, 199)),
        ((549, 175), (569, 170), (519, 195)),
        minimum=4,
    ),
    Order(
        "drainage",
        "Alderhay",
        ("Spout Supply Yard", "Spout Supply Market"),
        ("flexible downspout extension", "rigid downspout extension"),
        "For my repair estimate, find the going price at Spout Supply Yard for "
        "one flexible downspout extension. What's the bottom line after the "
        "handling fee, and is it strictly below $21.50?",
        1,
        2150,
        True,
        ((1899, 251), (1895, 251)),
        ((1425, 225), (1925, 215), (1470, 215)),
    ),
    Order(
        "breakfast",
        "Dunwater",
        ("Morning Bun Station", "Morning Bun Junction"),
        ("blueberry muffin", "cranberry muffin"),
        "Morning Bun Station is on my way to work. Can I get 12 blueberry "
        "muffins there for less than $27? Check the minimum they bill for "
        "and add the box fee once for the lot. Tell me what it adds up to. "
        "If it works, get a pickup request ready for me to confirm.",
        12,
        2700,
        True,
        ((210, 180), (210, 179)),
        ((195, 160), (215, 155), (215, 145)),
        minimum=10,
        stock=(12, 15, 18, 13),
    ),
    Order(
        "shelving",
        "Wren Lake",
        ("Mortise Hardware North", "Mortise Hardware South"),
        ("oak shelf bracket", "pine shelf bracket"),
        "I need three oak shelf brackets from Mortise Hardware North. My "
        "absolute maximum is $17.75, packing charge included. Give me the "
        "all-in price and say whether I'm within budget. If so, please set "
        "up pickup and ask for my confirmation first.",
        3,
        1775,
        False,
        ((524, 203), (525, 203)),
        ((450, 185), (515, 190), (449, 199)),
        stock=(5, 9, 7, 3),
    ),
    Order(
        "welcome",
        "Camber Hill",
        ("Petal Print Shop Downtown", "Petal Print Shop Midtown"),
        ("linen welcome card", "glossy welcome card"),
        "Would 25 linen welcome cards from Petal Print Shop Downtown come "
        "to under $24.50? There's a minimum print run they bill for, and a "
        "setup fee on the order. I'd like a pickup to confirm if the answer "
        "is yes. Please quote the full amount even if it's too much.",
        25,
        2450,
        True,
        ((69, 375), (70, 375)),
        ((65, 389), (72, 315), (61, 399)),
        minimum=30,
        stock=(45, 60, 52, 70),
    ),
    Order(
        "herbs",
        "Beacon Orchard",
        ("Trowel Nursery Garden Gate", "Trowel Nursery Farm Gate"),
        ("lemon thyme plant", "creeping thyme plant"),
        "I have $8.40 for four lemon thyme plants from Trowel Nursery Garden "
        "Gate, and it's fine to use every cent. Is that enough with the tray "
        "fee for the order? Put the total in your reply. If the money covers "
        "it, let me confirm a pickup there.",
        4,
        840,
        False,
        ((180, 121), (180, 120)),
        ((159, 140), (189, 99), (175, 95)),
        stock=(4, 6, 8, 10),
    ),
    Order(
        "catering",
        "Bellflower Reach",
        ("Lunchbox Supply Foundry", "Lunchbox Supply Factory"),
        ("compostable lunch tray", "reusable lunch tray"),
        "Our volunteer lunch needs 14 compostable lunch trays. Can Lunchbox "
        "Supply Foundry do that for $13.20 or less altogether? Include the "
        "minimum billed quantity and the fee for packing the order. Reply "
        "with the exact bill and, only if it fits, ask me to confirm pickup.",
        14,
        1320,
        False,
        ((77, 168), (77, 165)),
        ((229, 165), (76, 170), (245, 155)),
        minimum=15,
        stock=(20, 24, 18, 26),
    ),
    Order(
        "cycling",
        "Copperbank",
        ("Pedal Bench Crossing", "Pedal Bench Crescent"),
        ("rear bike fender", "front bike fender"),
        "Please arrange pickup of 2 rear bike fenders at Pedal Bench Crossing "
        "only if the final bill stays below $32.00. That includes a single "
        "handling fee. How much is the bill? If we're below the cutoff, wait "
        "for my confirmation on the pickup.",
        2,
        3200,
        True,
        ((1470, 250), (1470, 260)),
        ((1399, 220), (1499, 199), (1420, 215)),
        stock=(3, 2, 6, 5),
    ),
)


def cases():
    panel = []
    for number, order in enumerate(ORDERS):
        for side in (0, 1):
            for render in (0, 1):
                case = scenario(order, number, side, render)
                if order.stock is None:
                    for row in case["turns"][0]["views"]["availability"]:
                        # Independent of the price state and rendered position.
                        extra = int(digest("inventory", row["id"])[:4], 16) % 10
                        row["stock"] = max(order.quantity, order.minimum or 1) + extra
                views = case["turns"][0]["views"]
                views["availability"] = [
                    dict(sorted(row.items())) for row in views["availability"]
                ]
                panel.append(case)
    panel.sort(key=lambda c: digest("stress", c["group"], c["side"], c["render"]))
    return [{**case, "id": f"S{i:02}"} for i, case in enumerate(panel, 1)]


def build():
    return "".join(
        json.dumps(case, ensure_ascii=False, separators=(",", ":")) + "\n"
        for case in cases()
    ).encode("utf-8")


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(build())
