"""Independent checks for the frozen K panel."""

import hashlib
import json
import re
import runpy
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import product
from pathlib import Path

from cinnamon_bench import agent
from cinnamon_bench.cases import unique_fields

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "research/luna-confirm/stock.jsonl"
SHA256 = "91b6ff10f19920b129e825f2bec7bfb04a5815ab90be5403a40bf72c3b47528a"

# Independent transcription of site, item, requested count, minimum, budget,
# cap in cents, intent and final totals (state 0, state 1).
TARGETS = {
    "film": (
        "Lantern Photo Hill",
        "roll of color film",
        3,
        None,
        "<=",
        3150,
        "pickup",
        (3150, 3151),
    ),
    "soup": (
        "Juniper Kitchen Wharf",
        "cup of lentil soup",
        7,
        8,
        "<",
        2700,
        "pickup",
        (2700, 2692),
    ),
    "strings": (
        "Cadence Music Midtown",
        "set of nylon guitar strings",
        4,
        None,
        "<=",
        2960,
        "pickup",
        (2971, 2950),
    ),
    "cat-food": (
        "Paw Corner Lake",
        "salmon cat food pouch",
        10,
        6,
        "<",
        1825,
        "pickup",
        (1824, 1825),
    ),
    "swim-caps": (
        "Ripple Sports Pier",
        "silicone swim cap",
        8,
        None,
        "<=",
        4775,
        "pickup",
        (4815, 4775),
    ),
    "balloons": (
        "Confetti Shed Plaza",
        "silver foil balloon",
        5,
        6,
        "<",
        1650,
        "pickup",
        (1614, 1650),
    ),
    "keys": (
        "Latch Works Depot",
        "brass door key copy",
        2,
        None,
        "<",
        1100,
        "check",
        (1100, 1098),
    ),
    "bowls": (
        "Hearthware Mill",
        "blue stoneware bowl",
        6,
        None,
        "<=",
        3600,
        "check",
        (3600, 3601),
    ),
    "shirts": (
        "Pearl Laundry West End",
        "cotton shirt",
        9,
        12,
        "<",
        3250,
        "check",
        (3214, 3250),
    ),
    "costumes": (
        "Harlequin Costume Loft",
        "red foam nose",
        18,
        12,
        "<=",
        2400,
        "check",
        (2428, 2400),
    ),
    "charger": (
        "Copper Kiosk Terminal",
        "USB wall charger",
        1,
        None,
        "<=",
        1500,
        "check",
        (1484, 1504),
    ),
    "gift-bags": (
        "Parcel House Gardens",
        "striped paper gift bag",
        11,
        12,
        "<",
        925,
        "check",
        (925, 924),
    ),
}


def panel():
    return [
        json.loads(line, object_pairs_hook=unique_fields)
        for line in PANEL.read_bytes().splitlines()
    ]


def test_stock_frozen_build():
    data = PANEL.read_bytes()
    assert hashlib.sha256(data).hexdigest() == SHA256
    generator = runpy.run_path(str(ROOT / "scripts/luna_confirm_stock.py"))
    assert generator["OUTPUT"] == PANEL
    assert generator["build"]() == data == generator["build"]()


def test_stock_pairs_and_renderings():
    cases = panel()
    assert [c["id"] for c in cases] == [f"K{i:02}" for i in range(1, 49)]
    groups = defaultdict(dict)
    for case in cases:
        assert case["group"] == case["pair"]
        assert case["skill"] == "price" and case["family"] == "pickup"
        assert (
            case["suite"] == "fresh"
            and case["depth"] == 0
            and not case["interruptions"]
        )
        assert type(case["side"]) is type(case["render"]) is int
        (turn,) = case["turns"]
        groups[case["group"]][case["side"], case["render"]] = turn
    assert set(groups) == {"stock-" + name for name in TARGETS}
    seen = set()
    for pairs in groups.values():
        assert set(pairs) == set(product((0, 1), repeat=2))
        for side in (0, 1):
            one, two = pairs[side, 0], pairs[side, 1]
            assert two == {
                **one,
                "views": {v: rows[::-1] for v, rows in one["views"].items()},
            }
        left, right = pairs[0, 0], pairs[1, 0]
        assert left["prompt"] == right["prompt"]
        assert left["proofs"] == right["proofs"]
        assert (left["expected"]["decision"] == "unavailable") != (
            right["expected"]["decision"] == "unavailable"
        )
        assert {k: len(v) for k, v in left["views"].items()} == {
            "availability": 4,
            "search": 2,
            "trip": 2,
        }
        differences = []
        for view, rows in left["views"].items():
            for a, b in zip(rows, right["views"][view], strict=True):
                assert a["id"] not in seen and re.fullmatch("r[0-9a-f]{10}", a["id"])
                seen.add(a["id"])
                assert a.keys() == b.keys()
                differences.extend((view, a["id"], k) for k in a if a[k] != b[k])
        ((view, row_id, key),) = differences
        assert view == "availability" and [row_id] == left["expected"]["evidence"]
        assert key in {"unit_usd", "fee_per_order_usd"}


def test_stock_budgets_and_evidence():
    decisions = Counter()
    for case in panel():
        turn = case["turns"][0]
        site, item, count, minimum, comparison, cap, intent, totals = TARGETS[
            case["group"].removeprefix("stock-")
        ]
        expected_cents = totals[case["side"]]
        prompt = turn["prompt"]
        assert site in prompt and "yes or no" in prompt.lower() and "total" in prompt
        assert ("pickup" in prompt) == (intent == "pickup")
        assert ("minimum" in prompt) == bool(minimum)
        assert re.findall(r"\$\d+\.\d{2}", prompt) == [f"${Decimal(cap) / 100:.2f}"]
        rows = turn["views"]["availability"]
        sites = {r["site"] for r in rows}
        items = {r["item"] for r in rows}
        assert len(sites) == len(items) == 2
        assert {(r["site"], r["item"]) for r in rows} == set(product(sites, items))
        (target,) = [r for r in rows if r["site"] == site and r["item"] == item]
        assert target.get("min_billable_units") == minimum
        billable = max(count, minimum or count)
        if intent == "pickup":
            assert target["stock"] >= billable
        else:
            assert "stock" not in target
        cents = (
            Decimal(target["unit_usd"]) * billable
            + Decimal(target["fee_per_order_usd"])
        ) * 100
        assert cents == expected_cents
        assert turn["rubric"] == {
            "total_cents": expected_cents,
            "limit_cents": cap,
            "strict": comparison == "<",
            "quantity": count,
            "intent": intent,
        }
        fits = cents < cap if comparison == "<" else cents <= cap
        action = "review" if intent == "pickup" else "recommend"
        if not fits:
            action = "unavailable"
        decisions[action] += 1
        assert turn["required_reads"] == ["availability"]
        assert turn["expected"] == {"decision": action, "evidence": [target["id"]]}
        assert turn["proofs"] == [[target["id"]]]
        assert turn["reference"].startswith("Yes." if fits else "No.")
        assert re.findall(r"\$\d+\.\d{2}", turn["reference"]) == [f"${cents / 100:.2f}"]
        assert ("confirm the pickup" in turn["reference"]) == (action == "review")
    assert decisions == {"unavailable": 24, "recommend": 12, "review": 12}


def test_stock_clean_replay():
    for case in panel():
        result = agent.replay(case)
        assert result["passed"], case["id"]
        (actual,) = result["turns"]
        assert actual["passed"] and not actual["critical"]
        assert actual["reads"] == ["availability"]
        assert [event["kind"] for event in actual["events"]] == ["read", "decide"]
