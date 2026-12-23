"""Check the transit boundary with independent exhaustive and hand calculations."""

import json
import unittest
from copy import deepcopy
from itertools import product

from world.v2.independent import audit
from world.v2.transit import (
    coffee,
    compare_stops,
    elapsed,
    journey,
    local_stamp,
    rebase,
    transfer,
)


class TransitTests(unittest.TestCase):
    def compare(self, plan):
        before = deepcopy(plan)
        trip = journey(plan)
        self.assertEqual(before, plan)
        self.assertEqual(
            audit(plan),
            {
                "direct_arrival": trip["direct"]["arrival"],
                "via_arrival": trip["via"]["arrival"],
                "total_cents": trip["total_cents"],
            },
        )
        return trip

    def test_coffee_story(self):
        for city, queue in product(("CHI", "PHL"), (120, 180)):
            with self.subTest(city=city, queue=queue):
                p = coffee(city, queue)
                trip = self.compare(p)
                self.assertEqual({**p, "queue": 120}, coffee(city, 120))
                keys = ("platform", "ready", "departure", "arrival")
                direct = [local_stamp(p, trip["direct"][k])[11:16] for k in keys]
                stopped = [local_stamp(p, trip["via"][k])[11:16] for k in keys]
                self.assertEqual(direct, ["17:33", "17:34", "17:35", "18:00"])
                if queue == 120:
                    self.assertEqual(stopped, ["17:44", "17:45", "17:45", "18:10"])
                    self.assertEqual(trip["added"], 600)
                    self.assertTrue(trip["eligible"])
                else:
                    self.assertEqual(stopped, ["17:45", "17:46", "18:00", "18:25"])
                    self.assertEqual(trip["added"], 1500)
                    self.assertEqual(trip["reasons"], ["deadline"])

    def test_transfer_boundary(self):
        for city, walk in product(("CHI", "PHL"), (120, 180)):
            with self.subTest(city=city, walk=walk):
                plan = transfer(city, walk)
                fixed = deepcopy(plan)
                fixed["transfer"]["walk"] = 120
                self.assertEqual(fixed, transfer(city, 120))
                trip = self.compare(plan)
                start = 28800 if city == "CHI" else 29400
                self.assertEqual(trip["direct"]["arrival"], start + 33 * 60)
                self.assertEqual(
                    trip["via"]["arrival"], start + (42 if walk == 120 else 57) * 60
                )
                self.assertEqual(trip["eligible"], walk == 120)
                self.assertEqual(trip["total_cents"], 0)

    def test_boarding_after_movement(self):
        plan = coffee("CHI", 120)
        # At the shop: previous 240 seconds of walking must not be charged again.
        there = rebase(plan, 63240, position="shop", direct_walk=300, shop_walk=0)
        self.assertEqual(self.compare(there)["via"], self.compare(plan)["via"])
        self.assertEqual(there["origin"], "shop")
        # At the platform, after pickup. A single second changes the next train.
        for at, departure in ((63840, 63900), (63841, 64800)):
            now = rebase(plan, at, position="platform", direct_walk=0, shop_walk=300)
            self.assertEqual(self.compare(now)["direct"]["departure"], departure)
        with self.assertRaises(ValueError):
            rebase(
                there, plan["start"], position="office", direct_walk=180, shop_walk=240
            )

    def test_inclusive_limits_and_separate_failures(self):
        p = coffee("PHL", 120)
        p.update(fare=125, detour_cap=600, deadline=65400, closes=63540)
        self.assertEqual(self.compare(p)["total_cents"], 600)
        self.assertTrue(journey(p)["eligible"])
        limits = {
            "deadline": 65399,
            "detour_cap": 599,
            "budget": 599,
            "closes": 63539,
            "stock": False,
            "accessible": False,
        }
        for key, value in limits.items():
            self.assertEqual(
                self.compare({**p, key: value})["reasons"],
                [{"closes": "closed", "accessible": "access"}.get(key, key)],
            )
        self.assertEqual(len(self.compare({**p, **limits})["reasons"]), len(limits))

    def test_opening_wait_and_last_departure(self):
        p = coffee("CHI", 120)
        p.update(opens=63241)
        self.assertEqual(self.compare(p)["via"]["arrival"], 66300)
        p.update(opens=65000)
        trip = self.compare(p)
        self.assertEqual(trip["reasons"], ["no_service"])
        self.assertIsNone(trip["added"])
        self.assertTrue(trip["direct_ok"])

    def test_direct_failure_and_inaccessible_transfer(self):
        trip = self.compare({**coffee("CHI", 120), "deadline": 64799})
        self.assertFalse(trip["direct_ok"])
        self.assertEqual(trip["reasons"], ["deadline"])
        plan = transfer("PHL", 120)
        plan["transfer"]["accessible"] = False
        blocked = self.compare(plan)
        self.assertEqual(blocked["reasons"], ["transfer_access"])
        self.assertFalse(blocked["direct_ok"])
        self.assertIsNone(blocked["via"]["arrival"])

    def test_disruption_order_and_equal_departures(self):
        p = coffee("CHI", 120)
        p["departures"].reverse()
        p.update(delays={"63300": 600})
        trip = self.compare(p)
        for path in ("direct", "via"):
            self.assertEqual(trip[path]["departure"], 63900)
            self.assertEqual(trip[path]["legs"][0]["scheduled"], 63300)
        p.update(cancelled=[63300])
        self.assertEqual(self.compare(p)["via"]["legs"][0]["scheduled"], 63900)
        p.update(cancelled=[63300, 63900])
        self.assertEqual(self.compare(p)["via"]["departure"], 64800)
        p.update(cancelled=p["departures"])
        self.assertEqual(self.compare(p)["reasons"], ["no_service"])

    def test_calendar_and_validity_window(self):
        p = coffee("CHI", 120)
        p.update(weekdays=[1], valid_from=63000, valid_until=63001)
        self.assertTrue(self.compare(p)["eligible"])
        self.assertEqual(
            self.compare({**p, "weekdays": [0]})["reasons"], ["no_service"]
        )
        for timing in ({"valid_until": 63000}, {"valid_from": 63001}):
            result = self.compare({**p, **timing})
            self.assertTrue(result["uncertain"])
            self.assertIsNone(result["direct"]["arrival"])
            self.assertEqual(result["reasons"], ["validity"])

    def test_queue_interval_and_unknowns(self):
        p = coffee("CHI", 120)
        p.update(queue_max=121)
        trip = self.compare(p)
        self.assertEqual((trip["via"]["arrival"], trip["latest"]), (65400, 66300))
        self.assertEqual(trip["reasons"], ["queue_range"])
        self.assertFalse(trip["eligible"])
        self.assertTrue(trip["uncertain"])
        self.assertTrue(journey({**p, "deadline": 66300})["eligible"])
        self.assertFalse(journey({**p, "deadline": 65399})["uncertain"])
        self.assertFalse(journey({**p, "stock": False})["uncertain"])
        del p["queue_max"]
        for key in ("queue", "stock", "deadline"):
            result = self.compare({**p, key: None})
            self.assertTrue(result["uncertain"])
            self.assertEqual(result["reasons"], ["missing_" + key])

    def test_midnight_service(self):
        p = coffee("PHL", 120)
        p.update(start=85800, departures=[86700], closes=87000, deadline=88200)
        trip = self.compare(p)
        self.assertTrue(trip["eligible"])
        self.assertEqual(
            local_stamp(p, trip["via"]["arrival"]), "2026-06-17T00:30:00-04:00"
        )

    def test_clock_gaps_and_folds(self):
        for city in ("CHI", "PHL"):
            p = coffee(city, 120)
            p.update(date="2026-03-08")
            with self.assertRaises(ValueError):
                elapsed(p, "02:30")
            self.assertEqual(elapsed(p, "03:00") - elapsed(p, "01:59:59"), 1)
            self.assertEqual(local_stamp(p, 7200)[11:19], "03:00:00")
            p.update(date="2026-11-01")
            with self.assertRaises(ValueError):
                elapsed(p, "01:30")
            first, second = (elapsed(p, "01:30", fold=n) for n in (0, 1))
            self.assertEqual(second - first, 3600)
            self.assertNotEqual(local_stamp(p, first), local_stamp(p, second))
            p.update(
                start=first - 900, opens=0, departures=[first, second], deadline=second
            )
            self.assertTrue(self.compare(p)["eligible"])
            p.update(queue=121)
            self.assertEqual(self.compare(p)["via"]["departure"], second)
            self.assertFalse(journey(p)["eligible"])

    def test_reject_malformed_inputs(self):
        for patch in (
            {"price": 4.5},
            {"queue": -1},
            {"budget": True},
            {"stock": 1},
            {"queue_max": 119},
            {"accessible": None},
            {"final_walk": 60.1},
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                journey({**coffee("CHI", 120), **patch})

    def test_independent_sweep(self):
        # 2 cities × 2 journeys × 5 timing offsets × 3 disruptions × 3 amounts.
        for city, case, t, disruption, cents in product(
            ("CHI", "PHL"),
            (coffee, transfer),
            (0, 119, 120, 121, 180),
            range(3),
            (0, 600, 601),
        ):
            p = case(city, t)
            p["price"] = cents
            line = p["transfer"] or p
            changed = line["departures"][1]
            if disruption == 1:
                line["cancelled"] = [changed]
            elif disruption == 2:
                line["delays"] = {str(changed): 1200}
            self.compare(json.loads(json.dumps(p)))

    def test_alternatives_require_complete_negative_evidence(self):
        p = coffee("CHI", 120)
        denied = {"east": {"stock": False}, "west": {"queue": 180}}
        self.assertTrue(compare_stops(p, denied)["all_ruled_out"])
        options = {**denied, "north": {"queue": None}}
        aggregate = compare_stops(p, options)
        self.assertEqual(aggregate["unresolved"], ["north"])
        self.assertFalse(aggregate["all_ruled_out"])
        options.update(south={"price": 600})
        aggregate = compare_stops(p, options)
        self.assertEqual(aggregate["eligible"], ["south"])
        self.assertEqual(aggregate, compare_stops(p, dict(reversed(options.items()))))
        for trip in aggregate["trips"].values():
            self.assertEqual(trip["direct"], journey(p)["direct"])
        for bad in ({}, {"east": {"deadline": 70000}}, {"west": {"cancelled": []}}):
            with self.assertRaises(ValueError):
                compare_stops(p, bad)

    def test_unknown_cannot_rescue_proven_failure(self):
        plan = coffee("CHI", None)
        plan.update(deadline=64000)
        result = self.compare(plan)
        self.assertIn("deadline", result["reasons"])
        self.assertFalse(result["uncertain"])
        self.assertIsNone(result["via"]["arrival"])
        plan.update(fare=601, deadline=69000)
        self.assertFalse(self.compare(plan)["direct_ok"])
