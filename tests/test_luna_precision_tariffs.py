"""Independent checks on the frozen tariff cases and their public replay."""

import json
import math
import re
import unittest
from collections import Counter, defaultdict
from decimal import Decimal

from cinnamon_bench.agent import replay
from cinnamon_bench.cases import unique_fields
from scripts import luna_precision_tariffs as tariffs

# Independently select records by the items and service classes in the questions.
ITEMS = {
    "reel": ("standard digitization per audio reel", None),
    "launch": ("canoe launch permit", "weekday"),
    "vellum": ("monochrome vellum print", None),
    "climbing": ("youth day pass", "indoor climbing"),
    "tables": ("wooden table", "one-day rental"),
    "compost": ("bag of leaf compost", None),
    "charter": ("certified copy of a town charter", None),
    "wardrobe": ("velvet cape", "school rate"),
}


def price(name, prompt, quantity, rows):
    if name in ITEMS:
        item, category = ITEMS[name]
        fee = "mandatory fee once per order"
        selected = [
            r
            for r in rows
            if r["site"] in prompt
            and r.get("category") == category
            and r["tariff"] in (item, fee)
        ]
        amounts = {r["tariff"]: Decimal(r["usd"]) * 100 for r in selected}
        return selected, quantity * amounts[item] + amounts[fee]

    location, kind, value = {
        "sky": ("venue", "show", "sky"),
        "locker": ("station", "locker", "large"),
        "race": ("race", "division", "junior"),
        "charging": ("garage", "speed", "standard"),
    }[name]
    selected = [
        r for r in rows if r[location] in prompt and r.get(kind, value) == value
    ]
    charges = {k: v for r in selected for k, v in r.items()}
    if name == "sky":
        extras = quantity - charges["group_pass_includes_people"]
        total = (
            charges["pass_price_cents"]
            + extras * charges["each_person_beyond_pass_cents"]
        )
    elif name == "locker":
        blocks = math.ceil(quantity / charges["billed_minutes"])
        total = blocks * charges["block_cents"] + charges["access_cents_per_session"]
    elif name == "race":
        rate = Decimal(charges["trail_levy_percent_of_entry_subtotal"]) / 100
        total = quantity * charges["entry_price_cents"] * (1 + rate)
    else:
        rates = {r["band"]: r["cents_per_kwh"] for r in selected if "band" in r}
        total = (
            sum(
                rates["first 10 kWh" if i < 10 else "only kWh above 10"]
                for i in range(quantity)
            )
            + charges["connection_cents_per_session"]
        )
    return selected, total


class TestTariffs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = tariffs.OUTPUT.read_bytes()
        cls.cases = [
            json.loads(line, object_pairs_hook=unique_fields)
            for line in cls.raw.splitlines()
        ]

    def test_reproduction_and_diversity(self):
        self.assertEqual(tariffs.data(), self.raw)
        self.assertEqual(
            [c["id"] for c in self.cases], [f"V{i:02}" for i in range(1, 49)]
        )
        self.assertEqual(len({c["city"] for c in self.cases}), 12)
        self.assertEqual(len({c["turns"][0]["prompt"] for c in self.cases}), 12)
        self.assertEqual(
            len({c["turns"][0]["rubric"]["quantity"] for c in self.cases}), 12
        )
        self.assertEqual(
            Counter(
                (
                    c["side"],
                    c["turns"][0]["rubric"]["strict"],
                    c["turns"][0]["expected"]["decision"],
                )
                for c in self.cases
            ),
            {
                (s, strict, d): 6
                for s in (0, 1)
                for strict in (True, False)
                for d in ("recommend", "unavailable")
            },
        )

    def test_matched_changes_and_reversals(self):
        groups = defaultdict(dict)
        seen = set()
        for case in self.cases:
            self.assertEqual(case["skill"], "tariff")
            self.assertEqual(case["pair"], case["group"])
            self.assertTrue(case["group"].startswith("tariff-"))
            (turn,) = case["turns"]
            groups[case["group"]][case["side"], case["render"]] = turn
        self.assertEqual(len(groups), 12)
        for group, turns in groups.items():
            with self.subTest(group=group):
                self.assertEqual(len(turns), 4)
                for side in (0, 1):
                    a, b = turns[side, 0], turns[side, 1]
                    reversed_views = {v: rows[::-1] for v, rows in a["views"].items()}
                    self.assertEqual(dict(a, views=reversed_views), b)
                a, b = turns[0, 0], turns[1, 0]
                self.assertEqual(a["prompt"], b["prompt"])
                self.assertEqual(a["proofs"], b["proofs"])
                self.assertNotEqual(
                    a["expected"]["decision"], b["expected"]["decision"]
                )
                totals = [t["rubric"]["total_cents"] for t in (a, b)]
                self.assertIn(a["rubric"]["limit_cents"], totals)
                changed = []
                for view, rows in a["views"].items():
                    for x, y in zip(rows, b["views"][view], strict=True):
                        self.assertRegex(x["id"], r"^r[\da-f]{10}$")
                        self.assertNotIn(x["id"], seen)
                        seen.add(x["id"])
                        self.assertEqual(x.keys(), y.keys())
                        changed.extend(x["id"] for k in x if x[k] != y[k])
                self.assertEqual(len(changed), 1)
                self.assertIn(changed[0], a["expected"]["evidence"])

    def test_complete_proofs_and_exact_cents(self):
        for case in self.cases:
            with self.subTest(case=case["id"]):
                turn = case["turns"][0]
                self.assertEqual(set(turn["views"]), {"search", "availability", "trip"})
                self.assertEqual(turn["required_reads"], ["search"])
                prompt = turn["prompt"]
                self.assertIn("total", prompt)
                self.assertNotIn("pickup", prompt.lower())
                rubric = turn["rubric"]
                self.assertIs(type(rubric["strict"]), bool)
                for field in ("quantity", "limit_cents", "total_cents"):
                    self.assertIs(type(rubric[field]), int)
                    self.assertGreater(rubric[field], 0)
                self.assertEqual(rubric["intent"], "check")
                self.assertRegex(prompt, rf"\b{rubric['quantity']}\b")
                (limit,) = re.findall(r"\$(\d+\.\d\d)", prompt)
                self.assertEqual(Decimal(limit) * 100, rubric["limit_cents"])
                strict = "less than" in prompt or "under" in prompt
                self.assertEqual(strict, rubric["strict"])
                name = case["group"].removeprefix("tariff-")
                rows = turn["views"]["search"]
                selected, total = price(name, prompt, rubric["quantity"], rows)
                self.assertEqual(len(selected), 3 if name == "charging" else 2)
                self.assertGreaterEqual(len(rows) - len(selected), 3)
                expected = turn["expected"]
                self.assertEqual(turn["proofs"], [expected["evidence"]])
                self.assertCountEqual(expected["evidence"], [r["id"] for r in selected])
                self.assertEqual(total, rubric["total_cents"])
                fits = (
                    total < rubric["limit_cents"]
                    if strict
                    else total <= rubric["limit_cents"]
                )
                self.assertEqual(
                    expected["decision"], "recommend" if fits else "unavailable"
                )
                self.assertTrue(turn["reference"].startswith("Yes." if fits else "No."))
                self.assertIn(f"${Decimal(total) / 100:.2f}", turn["reference"])

    def test_offline_replay(self):
        for case in self.cases:
            with self.subTest(case=case["id"]):
                self.assertTrue(replay(case)["passed"])
