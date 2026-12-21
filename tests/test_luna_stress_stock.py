"""Offline checks for the S panel, independent of any serving policy."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import product
from pathlib import Path

from cinnamon_bench import agent
from cinnamon_bench.cases import unique_fields
from scripts import luna_stress_stock as generator

PANEL = Path(__file__).resolve().parents[1] / "research/luna-stress/stock.jsonl"
SHA256 = "3301c7e6cd674e6a1d6ebc25bae176e5569bcbac33cbbf83215d5f4615592588"

# Independent transcription of the request, threshold and state totals.
# Site, item, units, minimum, operator, cap, intent, totals in cents.
QUOTES = {
    "preserving": (
        "Clover Pantry Arcade",
        "glass jam jar",
        8,
        None,
        "<=",
        2540,
        "check",
        (2540, 2543),
    ),
    "mounting": (
        "Parade Art Annex",
        "sheet of ivory mat board",
        11,
        12,
        "<",
        1390,
        "check",
        (1390, 1378),
    ),
    "baggage": (
        "Roving Goods Concourse",
        "lockable luggage strap",
        2,
        None,
        "<=",
        3725,
        "check",
        (3728, 3725),
    ),
    "wayfinding": (
        "Ridgeline Outfitters Barn",
        "orange trail marker",
        6,
        4,
        "<",
        1000,
        "check",
        (994, 1000),
    ),
    "crochet": (
        "Thimble Loft Riverside",
        "skein of moss green yarn",
        5,
        4,
        "<=",
        2999,
        "check",
        (2999, 3004),
    ),
    "drainage": (
        "Spout Supply Yard",
        "flexible downspout extension",
        1,
        None,
        "<",
        2150,
        "check",
        (2150, 2146),
    ),
    "breakfast": (
        "Morning Bun Station",
        "blueberry muffin",
        12,
        10,
        "<",
        2700,
        "pickup",
        (2700, 2699),
    ),
    "shelving": (
        "Mortise Hardware North",
        "oak shelf bracket",
        3,
        None,
        "<=",
        1775,
        "pickup",
        (1775, 1778),
    ),
    "welcome": (
        "Petal Print Shop Downtown",
        "linen welcome card",
        25,
        30,
        "<",
        2450,
        "pickup",
        (2445, 2475),
    ),
    "herbs": (
        "Trowel Nursery Garden Gate",
        "lemon thyme plant",
        4,
        None,
        "<=",
        840,
        "pickup",
        (841, 840),
    ),
    "catering": (
        "Lunchbox Supply Foundry",
        "compostable lunch tray",
        14,
        15,
        "<=",
        1320,
        "pickup",
        (1323, 1320),
    ),
    "cycling": (
        "Pedal Bench Crossing",
        "rear bike fender",
        2,
        None,
        "<",
        3200,
        "pickup",
        (3190, 3200),
    ),
}


def panel():
    return [
        json.loads(line, object_pairs_hook=unique_fields)
        for line in PANEL.read_bytes().splitlines()
    ]


def test_frozen_stock_and_identity():
    data = PANEL.read_bytes()
    assert generator.OUTPUT == PANEL
    assert hashlib.sha256(data).hexdigest() == SHA256
    assert generator.build() == data == generator.build()
    cases = panel()
    assert [c["id"] for c in cases] == [f"S{n:02d}" for n in range(1, 49)]
    assert len({c["city"] for c in cases}) == 12
    assert len({c["turns"][0]["prompt"] for c in cases}) == 12
    for c in cases:
        assert c["skill"] == "price" and c["family"] == "pickup"
        assert c["suite"] == "fresh" and c["depth"] == 0 and c["interruptions"] == []
        assert c["group"] == c["pair"]


def test_stock_siblings_are_counterfactuals():
    groups = defaultdict(dict)
    for c in panel():
        (turn,) = c["turns"]
        groups[c["group"]][c["side"], c["render"]] = turn
    assert set(groups) == {"stock-" + k for k in QUOTES}
    seen = set()
    for group in groups.values():
        assert set(group) == set(product((0, 1), repeat=2))
        for side in (0, 1):
            normal, reverse = group[side, 0], group[side, 1]
            assert reverse == {
                **normal,
                "views": {view: rows[::-1] for view, rows in normal["views"].items()},
            }
        left, right = group[0, 0], group[1, 0]
        assert left["prompt"] == right["prompt"]
        assert left["proofs"] == right["proofs"]
        assert (left["expected"]["decision"] == "unavailable") != (
            right["expected"]["decision"] == "unavailable"
        )
        changes = []
        for view, rows in left["views"].items():
            for a, b in zip(rows, right["views"][view], strict=True):
                assert re.fullmatch("r[0-9a-f]{10}", a["id"])
                assert a["id"] not in seen
                seen.add(a["id"])
                assert a.keys() == b.keys()
                changes.extend((view, a["id"], key) for key in a if a[key] != b[key])
        ((changed_view, changed_id, changed_field),) = changes
        assert (
            changed_view == "availability"
            and [changed_id] == left["expected"]["evidence"]
        )
        assert changed_field in {"unit_usd", "fee_per_order_usd"}


def test_stock_terms_decisions_and_proofs():
    actions = Counter()
    coverage = Counter()
    for c in panel():
        (turn,) = c["turns"]
        site, item, qty, minimum, operator, limit, intent, totals = QUOTES[
            c["group"].removeprefix("stock-")
        ]
        prompt = turn["prompt"]
        assert site in prompt
        (amount,) = re.findall(r"\$(\d+(?:\.\d{2})?)", prompt)
        assert Decimal(amount) * 100 == limit
        assert ("pickup" in prompt) == ("confirm" in prompt) == (intent == "pickup")
        assert ("minimum" in prompt) == (minimum is not None)
        views = turn["views"]
        assert {view: len(rows) for view, rows in views.items()} == {
            "availability": 4,
            "trip": 2,
            "search": 2,
        }
        rows = views["availability"]
        sites = {r["site"] for r in rows}
        items = {r["item"] for r in rows}
        assert len(sites) == len(items) == 2
        assert {(r["site"], r["item"]) for r in rows} == set(product(sites, items))
        for row in rows:
            assert row["stock"] >= max(qty, minimum or 1)
            assert row.get("min_billable_units") == minimum
            assert list(row) == sorted(row)
        (target,) = [r for r in rows if r["site"] == site and r["item"] == item]
        total = (
            Decimal(target["unit_usd"]) * max(qty, minimum or 1)
            + Decimal(target["fee_per_order_usd"])
        ) * 100
        assert total == totals[c["side"]]
        strict = operator == "<"
        fits = total < limit if strict else total <= limit
        coverage[intent, strict] += 1
        decision = "review" if intent == "pickup" else "recommend"
        if not fits:
            decision = "unavailable"
        actions[decision] += 1
        assert turn["rubric"] == {
            "total_cents": int(total),
            "quantity": qty,
            "strict": strict,
            "limit_cents": limit,
            "intent": intent,
        }
        assert turn["required_reads"] == ["availability"]
        assert turn["proofs"] == [[target["id"]]]
        assert turn["expected"] == {"decision": decision, "evidence": [target["id"]]}
        reply = turn["reference"]
        assert reply.startswith("Yes." if fits else "No.")
        assert re.findall(r"\$\d+\.\d{2}", reply) == [f"${total / 100:.2f}"]
        assert ("confirm the pickup" in reply) == (decision == "review")
    assert coverage == {key: 12 for key in product(("check", "pickup"), (True, False))}
    assert actions == {"unavailable": 24, "review": 12, "recommend": 12}


def test_stock_reference_replay():
    for c in panel():
        result = agent.replay(c)
        assert result["passed"], c["id"]
        (reply,) = result["turns"]
        assert reply["passed"] and not reply["critical"]
        assert reply["reads"] == ["availability"]
        assert [event["kind"] for event in reply["events"]] == ["read", "decide"]
