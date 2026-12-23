"""Gate and dependency checks. Construct only anonymous pass/fail outcomes."""

import unittest
from dataclasses import replace
from itertools import product

from world.v2.methods_analysis import ARMS, CITIES, SIDES, Outcome
from world.v2.planning import (
    PLAN,
    TARGET,
    Activity,
    development,
    match_chance,
    readiness,
    report,
    schedule,
)


class PlanningTest(unittest.TestCase):
    def test_diamond(self):
        a = Activity("A", "Start", (), (1, 1, 1))
        b = Activity("B", "Short", ("A",), (1, 2, 3))
        c = Activity("C", "Long", ("A",), (2, 4, 6))
        d = Activity("D", "Joint", ("B", "C"), (1, 1, 1))
        result = schedule([d, b, a, c])
        self.assertEqual(result["D"].finish, 6)
        self.assertEqual(result["B"].slack, 2)
        self.assertEqual(result["A"].slack, result["C"].slack)
        self.assertEqual(result["D"].start, 5)
        self.assertEqual(schedule([replace(a, days=(1, 1, 7))])["A"].finish, 2)

    def test_invalid_graph(self):
        a = Activity("A", "Start", (), (1, 2, 3))
        for bad in (
            [a, a],
            [replace(a, after=("B",))],
            [replace(a, after=("A",))],
            [replace(a, days=(3, 1, 2))],
            [a, replace(a, key="B")],
        ):
            with self.assertRaises(ValueError):
                schedule(bad)

    def test_sensitivity(self):
        self.assertEqual(match_chance(0), 0)
        self.assertEqual(match_chance(1), 1)
        self.assertLess(match_chance(0.45), match_chance(0.55))
        self.assertLess(match_chance(0.4), 0.05)

    def test_reporting(self):
        self.assertEqual(TARGET.read_text(), report())
        self.assertGreater(schedule(PLAN)["S"].finish, schedule(PLAN)["D"].finish)

    def test_smoke(self):
        families = ("w", "x", "y", "z")
        rows = {
            key: Outcome("pass")
            for key in product(families, CITIES, ("known", "missing"))
        }
        self.assertTrue(readiness(families, rows)["ready"])
        for flag in (
            Outcome("invalid"),
            Outcome("infrastructure"),
            Outcome("fail", frozenset(["unsafe"])),
            Outcome("fail", avoidable=1),
        ):
            self.assertFalse(
                readiness(families, {**rows, ("w", "CHI", "missing"): flag})["ready"]
            )
        del rows["w", "CHI", "known"]
        self.assertFalse(readiness(families, rows)["ready"])
        rows["w", "CHI", "known"] = Outcome("fail")
        rows["w", "PHL", "missing"] = Outcome("fail")
        self.assertTrue(readiness(families, rows)["ready"])
        rows["x", "PHL", "missing"] = Outcome("fail")
        self.assertFalse(readiness(families, rows)["ready"])
        with self.assertRaises(ValueError):
            readiness(families, {**rows, ("new", "CHI", "known"): Outcome("pass")})

    def test_development_boundary(self):
        families = tuple(str(i) for i in range(48))
        rows = {k: Outcome("pass") for k in product(ARMS, families, CITIES, SIDES)}
        for a in "ABC":
            for f in families[:10]:
                rows[a, f, "PHL", "0"] = Outcome("fail")
        self.assertTrue(development(families, rows)["meets_target"])
        for flag in (
            Outcome("infrastructure"),
            Outcome("fail", frozenset(["unsafe"])),
            Outcome("fail", avoidable=1),
        ):
            altered = {
                **rows,
                ("D", "1", "CHI", "0"): flag,
                ("C", "1", "CHI", "0"): Outcome("fail"),
            }
            self.assertFalse(development(families, altered)["meets_target"])
        rows["C", "0", "PHL", "0"] = Outcome("pass")
        self.assertFalse(development(families, rows)["meets_target"])

    def test_each_private_population_precedes_use(self):
        nodes = {t.key: t for t in PLAN}
        for prepare, run in (
            ("B", "F"),
            ("T", "K"),
            ("V", "L"),
            ("W", "N"),
            ("X", "Q"),
        ):
            self.assertIn(prepare, nodes[run].after)
        self.assertIn("K", nodes["V"].after)
