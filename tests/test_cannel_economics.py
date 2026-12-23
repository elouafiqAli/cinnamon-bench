"""Synthetic ledger arithmetic, never model calls."""

import unittest
from dataclasses import replace
from fractions import Fraction

from world.cannel.economics import Limits, Receipt, Run, compare


class CostTest(unittest.TestCase):
    def setUp(self):
        self.limits = Limits(
            "load", ("x", "y"), "new", ("ref",), (10, 100), 1, 50, 8, 14
        )
        self.x = Receipt("x", "pass", False, 0, 10, (2,))
        self.y = Receipt("y", "fail", False, 0, 50, (1, 3))
        self.new = Run("new", "load", 4, 3, 3, 6, (self.x, self.y))
        self.ref = Run(
            "ref", "load", 0, 0, 0, 8, (self.y, replace(self.x, attempts_nusd=(4,)))
        )

    def test_retries_failures_fixed_costs_and_exact_ties(self):
        result = compare(self.limits, (self.new, self.ref))
        self.assertTrue(result["meets_limits"])
        metrics = result["models"]["new"]
        self.assertEqual(metrics["per_pass_nusd"], {10: 8, 100: Fraction(31, 5)})
        self.assertEqual(metrics["p95_ms"], 50)
        # One extra unit of maintenance breaks the comparison only at low volume.
        run = replace(self.new, maintenance_nusd=4)
        self.assertFalse(compare(self.limits, (run, self.ref))["meets_limits"])
        high = replace(self.limits, volumes=(100,))
        self.assertTrue(compare(high, (run, self.ref))["meets_limits"])

    def test_enforce_each_limit(self):
        for changes in (
            {"min_passes": 2},
            {"max_p95_ms": 49},
            {"max_nusd_per_pass": 7},
            {"max_test_nusd": 13},
        ):
            with self.subTest(changes=changes):
                limits = replace(self.limits, **changes)
                self.assertFalse(compare(limits, (self.new, self.ref))["meets_limits"])
        for change in ({"critical": True}, {"status": "invalid"}, {"avoidable": 1}):
            with self.subTest(change=change):
                run = replace(self.new, rows=(self.x, replace(self.y, **change)))
                self.assertFalse(compare(self.limits, (run, self.ref))["meets_limits"])

    def test_require_each_reference_and_its_successes(self):
        limits = replace(self.limits, references=("ref", "other"), max_test_nusd=30)
        for rows, blocker in (
            ((self.x, replace(self.y, status="pass")), "fewer passes than other"),
            (
                (replace(self.x, status="fail"), self.y),
                "cannot match other unit cost at 10",
            ),
        ):
            other = replace(self.new, revision="other", rows=rows)
            result = compare(limits, (self.new, self.ref, other))
            self.assertFalse(result["meets_limits"])
            self.assertIn(blocker, result["blockers"])
        with self.assertRaises(ValueError):
            compare(limits, (self.new, self.ref))

    def test_no_credit_for_incomparable_results(self):
        for bad in (
            replace(self.new, workload="other"),
            replace(self.new, revision="ref"),
            replace(self.new, training_nusd=-1),
            replace(self.new, settled_nusd=5),
            replace(self.new, rows=(self.x,)),
            replace(self.new, rows=(self.x, self.x)),
            replace(self.new, rows=(self.x, replace(self.y, task="z"))),
            replace(self.new, rows=(self.x, replace(self.y, status="unknown"))),
            replace(self.new, rows=(self.x, replace(self.y, attempts_nusd=()))),
            replace(self.new, rows=(replace(self.x, critical=True), self.y)),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare(self.limits, (bad, self.ref))
        for bad in (
            {"references": ()},
            {"references": ("new",)},
            {"tasks": ("x", "x")},
            {"volumes": (0,)},
            {"max_p95_ms": True},
            {"max_test_nusd": float("nan")},
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare(replace(self.limits, **bad), (self.new, self.ref))
