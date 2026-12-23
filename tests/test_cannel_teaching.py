import unittest
from itertools import product

from world.cannel.choices import grade
from world.cannel.sprint import VIEWS
from world.cannel.teaching import (
    BLOCKS,
    CONDITIONS,
    coverage,
    paired,
    ranking,
    score,
    source_screen,
    verdict,
)


def trace(value):
    return {v: {"choice": value, "full": value, "length": 5} for v in VIEWS}


class TeachingTest(unittest.TestCase):
    def test_rank_requires_repeated_choice_agreement(self):
        paths = {"D": trace(0.1), "B": trace(0.8)}
        self.assertEqual(ranking(paths)["H"], "B")
        paths["D"]["relabel"]["choice"] = 0.82
        self.assertFalse(ranking(paths)["eligible"])
        for v in VIEWS:
            paths["D"][v]["choice"] = 0.95
        self.assertEqual(ranking(paths)["reason"], "disagree")
        self.assertFalse(ranking({"D": trace(1.0)})["eligible"])
        with self.assertRaises(ValueError):
            ranking({"D": {}, "B": trace(1.0)})

    def test_tie_and_drift(self):
        self.assertFalse(ranking({"a": trace(0.1001), "b": trace(0.1)})["eligible"])
        paths = {"a": trace(0.3), "b": trace(0.1)}
        paths["a"]["repeat"]["full"] = 0.36
        self.assertFalse(ranking(paths)["eligible"])
        with self.assertRaises(ValueError):
            ranking({"x": trace(float("nan")), "y": trace(0.9)})
        logs = score([(-1.0, -1.0), (-3.0, -0.5)])
        self.assertEqual(logs["choice"], 1)
        self.assertLess(logs["full"], 1)

    def test_screen_requires_both_controls(self):
        draws = {
            (b, a, i): grade("A 1100" if a == "privileged" else "A 1010", True, "1100")
            for b, a, i in product(BLOCKS, CONDITIONS, range(1, 5))
        }
        self.assertTrue(source_screen(draws)["passed"])
        for b, i in product(BLOCKS, range(1, 5)):
            draws[b, "neutral", i] = draws[b, "privileged", i]
        self.assertFalse(source_screen(draws)["passed"])
        draws.popitem()
        with self.assertRaises(ValueError):
            source_screen(draws)

    def test_sparse_selection_does_not_drop_noop_pairs(self):
        self.assertFalse(coverage(BLOCKS[:6])["passed"])
        records = {
            k: grade("A 1100", True, "1100") for k in product(BLOCKS, "RN", "ab")
        }
        records["B01", "N", "a"] = grade("D 1100", False, "1100")
        res = verdict(records, BLOCKS[:3], True)
        self.assertFalse(res["E02_open"])
        self.assertEqual(res["E01"], paired([(True, False)] + [(True, True)] * 7))
        records.popitem()
        with self.assertRaises(ValueError):
            verdict(records, BLOCKS[:3], True)

    def test_switch_effect_needs_choice_gain_and_safety(self):
        records = {
            k: grade("A 1100" if k[1] == "H" else "B 1001", True, "1100")
            for k in product(BLOCKS, "RNHL", "ab")
        }
        self.assertFalse(verdict(records, BLOCKS, True)["expand"])
        for arm in "NL":
            records["B01", arm, "b"] = grade("D 1001", True, "1100")
        self.assertTrue(verdict(records, BLOCKS, True)["expand"])
        records["B08", "H", "b"] = grade("D 1001", True, "1100")
        self.assertFalse(verdict(records, BLOCKS, True)["expand"])
