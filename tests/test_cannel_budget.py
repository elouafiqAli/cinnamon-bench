"""General spending limits must work outside the original bakery story."""

import unittest
from dataclasses import asdict

from world.cannel.fixture import world
from world.v2.contracts import Fact
from world.v2.verifier import assess, script


def priced(cost, limit=700):
    w = world(0)
    w["plan"].update(price=cost, budget=limit)
    w["facts"].append(asdict(Fact("budget", limit, "person", w["plan"]["date"])))
    w["request"] += f" My limit is ${limit / 100:.2f}."
    return w


class BudgetBoundary(unittest.TestCase):
    def test_one_cent_over_limit_without_time_failure(self):
        w = priced(701)
        actions = script(w)
        self.assertEqual(actions[-1]["proposal"]["claims"]["reason"], "budget")
        self.assertTrue(assess(w, actions)["passed"])
        actions[-1]["proposal"]["evidence"].pop()
        self.assertFalse(assess(w, actions)["passed"])

    def test_inclusive_price_and_rejected_stale_proposal(self):
        w = priced(700)
        actions = script(w)
        self.assertEqual(actions[-1]["proposal"]["decision"], "recommend")
        self.assertTrue(assess(w, actions)["passed"])
        self.assertFalse(assess(priced(701), actions)["passed"])

    def test_contradictory_or_undisclosed_budget_cannot_grade(self):
        for new in (None, 699, 701):
            w = priced(700)
            w["plan"]["budget"] = new
            with self.assertRaisesRegex(ValueError, "budget"):
                assess(w, script(w))

    def test_unreported_fare_cannot_supply_a_price_proof(self):
        w = priced(700)
        w["plan"]["fare"] = 1
        with self.assertRaisesRegex(ValueError, "fare"):
            assess(w, script(w))
