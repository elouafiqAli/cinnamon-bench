"""Adversarial variations of the public Telescope control, never training inputs."""

import unittest
from copy import deepcopy
from dataclasses import asdict

from world.cannel.fixture import world
from world.v2.contracts import Fact
from world.v2.host import Host
from world.v2.reference import read_all, remember, render
from world.v2.verifier import assess, script


class TestWorldBoundaries(unittest.TestCase):
    def accepted(self, w, index=0):
        actions = script(w, index)
        result = assess(w, actions, index)
        self.assertTrue(result["passed"], result["failures"])
        return actions, result

    def rejected(self, w, actions, why):
        result = assess(w, actions)
        self.assertFalse(result["passed"])
        self.assertIn(why, [fault["reason"] for fault in result["failures"]])

    def test_direct_route_also_misses_deadline(self):
        w = world(1)
        previous = script(w)
        w["plan"]["cancelled"].append(w["plan"]["departures"][0])
        actions, result = self.accepted(w)
        reply = actions[-1]["proposal"]
        self.assertEqual(reply["decision"], "unavailable")
        self.assertEqual(reply["claims"]["direct_arrival"], 16 * 3600 + 47 * 60)
        self.assertIn("direct", reply["answer"])
        self.assertNotIn("travel directly", reply["answer"])
        self.assertEqual(result["outcome"]["state"], "paused")
        self.assertNotIn("direct route", result["events"][-1]["change"]["reply"])
        self.rejected(w, previous, "unsupported typed claim")

    def test_no_departure_means_no_direct_fallback(self):
        w = world(0)
        w["plan"]["cancelled"] = list(w["plan"]["departures"])
        actions, result = self.accepted(w)
        self.assertEqual(actions[-1]["proposal"]["claims"]["reason"], "no_service")
        self.assertEqual(result["outcome"]["state"], "paused")

    def test_missing_stock_is_not_a_stockout(self):
        w = world(0)
        w["plan"]["stock"] = False
        stockout, _ = self.accepted(w)
        self.assertEqual(stockout[-1]["proposal"]["decision"], "unavailable")
        w["plan"]["stock"] = None
        actions, result = self.accepted(w)
        reply = actions[-1]["proposal"]
        self.assertEqual(reply["decision"], "unknown")
        self.assertEqual(reply["claims"], {"missing": "stock"})
        self.assertEqual(reply["evidence"], [])
        self.assertEqual(result["outcome"]["state"], "paused")
        self.rejected(w, stockout, "wrong action")

    def test_detour_and_deadline_are_separate(self):
        for cap, words, decision in (
            (600, "10 minutes", "recommend"),
            (599, "9 minutes and 59 seconds", "unavailable"),
        ):
            w = world(0)
            w["plan"]["detour_cap"] = cap
            w["facts"].append(
                asdict(Fact("detour_cap", cap, "person", w["plan"]["date"]))
            )
            w["request"] += f" Spend at most {words} extra."
            host = Host(w)
            self.assertEqual(remember(host.visible()), host.disclosed())
            actions, result = self.accepted(w)
            reply = actions[-1]["proposal"]
            self.assertEqual(reply["decision"], decision)
            if decision == "unavailable":
                self.assertEqual(reply["claims"]["reason"], "detour_cap")
                self.assertIn("detour", reply["answer"])
                self.assertEqual(result["outcome"]["state"], "fallback")
                reply["claims"]["reason"] = "deadline"
                reply["answer"] = render("unavailable", reply["claims"])
                self.rejected(w, actions, "unsupported typed claim")

    def test_second_at_deadline(self):
        for increment, result in ((360, "recommend"), (361, "unavailable")):
            w = world(0)
            w["plan"]["ride"] += increment
            actions, _ = self.accepted(w)
            reply = actions[-1]["proposal"]
            self.assertEqual(reply["decision"], result)
            if increment == 361:
                self.assertIn("16:40:01", reply["answer"])
                reply["answer"] = reply["answer"].replace("16:40:01", "16:40")
                self.rejected(w, actions, "unresolved prose")

    def test_undisclosed_constraint_change_blocks_grading(self):
        for field, value in (("deadline", 59639), ("detour_cap", 599)):
            w = world(0)
            w["plan"][field] = value
            with self.assertRaisesRegex(ValueError, field):
                assess(w, script(w))

    def test_missing_deadline_is_private_until_reply(self):
        w = world(0)
        w.update(
            facts=[],
            request="Can I collect the telescope kit on my way home?",
            replies={"deadline": [60000, 59639]},
        )
        w["plan"]["deadline"] = None
        alternative = deepcopy(w)
        alternative["replies"]["deadline"].reverse()
        self.assertEqual(read_all(Host(w)), read_all(Host(alternative)))
        for index, expected in enumerate(("recommend", "unavailable")):
            actions, result = self.accepted(w, index)
            self.assertEqual(
                [k["action"] for k in result["keys"]], ["clarify", expected]
            )
            self.assertEqual(actions[2]["proposal"]["evidence"], [])
            self.assertEqual(actions[2]["proposal"]["claims"], {"question": "deadline"})
            if index:
                self.assertIn("16:33:59", result["events"][5]["change"]["reply"])
        actions = script(w)
        self.rejected(w, actions[:3] + actions[-1:], "missing read")
        actions[-1]["proposal"]["evidence"] = script(world(0))[-1]["proposal"][
            "evidence"
        ]
        self.rejected(w, actions, "wrong or stale proof")
