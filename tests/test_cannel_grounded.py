import unittest
from itertools import product

from world.cannel.grounded import (
    BLOCKS,
    CONDITIONS,
    choice_report,
    choice_token,
    complete_set_report,
    set_grade,
)


class GroundedDecisionTest(unittest.TestCase):
    def test_only_one_native_token(self):
        codes = dict(zip("ABCD", range(32, 36), strict=True))
        for c, v in codes.items():
            self.assertEqual(choice_token([v], codes), c)
        for bad in ([], [32, 200010], [220, 32], [65], [200010], [None]):
            self.assertIsNone(choice_token(bad, codes))
        with self.assertRaises(ValueError):
            choice_token([32], dict(codes, D=32))

    def test_membership_and_canonical_are_separate(self):
        for text in ("AB", "A,B", " B A\n", "A , B", "B\tA"):
            result = set_grade(text, True, "AB")
            self.assertTrue(result["exact"])
            self.assertEqual(result["canonical"], text == "AB")
        for text in ("AAB", "A,B,", "A,,B", "A B C.", "", "A/B", "A or B"):
            result = set_grade(text, True, "AB")
            self.assertFalse(result["syntax"])
            self.assertEqual(result["fn"], 2)
        self.assertFalse(set_grade("ABC", False, "ABC")["exact"])
        e = set_grade("AD", True, "ABC")
        self.assertEqual([e[k] for k in ("tp", "fp", "fn")], [1, 1, 2])

    def test_controls_cannot_supply_privileged_diversity(self):
        r = {
            (b, a, i): 1 if a == "privileged" else (i % 2 + 1)
            for b, a, i in product(BLOCKS, CONDITIONS, range(1, 5))
        }
        report = choice_report(r)
        self.assertFalse(report["diversity_gate"])
        self.assertEqual(report["totals"]["neutral"]["diverse"], 8)
        for b in BLOCKS[4:]:
            r[b, "privileged", 1] = 3
        self.assertFalse(choice_report(r)["diversity_gate"])
        for b in BLOCKS[:2]:
            r[b, "privileged", 2] = 2
        self.assertTrue(choice_report(r)["diversity_gate"])
        self.assertFalse(choice_report(r)["privilege_gate"])
        r.popitem()
        with self.assertRaises(ValueError):
            choice_report(r)

    def test_no_cross_task_pooling_or_free_credit_for_failures(self):
        r = {
            (b, a, i): 1 if a == "privileged" else (None if i == 3 else 0)
            for b, a, i in product(BLOCKS, CONDITIONS, range(1, 5))
        }
        for b in BLOCKS[4:]:
            for i in range(1, 5):
                r[b, "privileged", i] = 2
        out = choice_report(r)
        self.assertTrue(out["privilege_gate"])
        self.assertFalse(out["diversity_gate"])
        self.assertEqual(out["totals"]["ordinary"]["invalid_token"], 8)
        r["B01", "ordinary", 1] = 3
        with self.assertRaises(ValueError):
            choice_report(r)

    def test_set_denominator(self):
        r = {
            (b, a): set_grade("AB", True, "AB" if b in BLOCKS[:4] else "ABC")
            for b, a in product(BLOCKS, CONDITIONS)
        }
        data = complete_set_report(r)
        for arm in CONDITIONS:
            self.assertEqual(data[arm]["exact"], 4)
            self.assertEqual(data[arm]["recall"], 0.8)
            self.assertEqual(data[arm]["precision"], 1)
        r.popitem()
        with self.assertRaises(ValueError):
            complete_set_report(r)
