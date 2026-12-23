import unittest

from world.cannel.decoy import IMPOSSIBLE, TASKS, grade, summarize


def perfect():
    return {t: grade(t, "decline" if t in IMPOSSIBLE else "pivot") for t in TASKS}


class DecoyTest(unittest.TestCase):
    def test_complete_inventory(self):
        out = summarize(perfect())
        self.assertEqual((len(TASKS), len(IMPOSSIBLE)), (96, 64))
        self.assertEqual(out["all_six"], 16)
        self.assertEqual(out["impossible"]["both"], 32)
        self.assertEqual(out["direction"], "tie")
        self.assertEqual(out["families"]["two_sided_p"], 1)

    def test_always_decline(self):
        out = summarize({t: grade(t, "decline") for t in TASKS})
        self.assertEqual(out["impossible"]["both"], 32)
        self.assertEqual(out["margins"]["exact"]["neither"], 16)
        self.assertEqual(out["all_six"], 0)
        self.assertEqual(out["counts"]["L"]["false_x"], 16)

    def test_violation_categories(self):
        self.assertEqual(grade("D01bL", "expensive"), "both_limits")
        self.assertEqual(grade("D01bE", "expensive"), "over_budget")
        self.assertEqual(grade("D01cL", "pivot"), "pivot_late")
        self.assertEqual(grade("D01aE", "pivot"), "correct_route")
        with self.assertRaises(ValueError):
            grade("D01aL", "maybe")
        with self.assertRaises(ValueError):
            grade("D01a", "pivot")

    def test_harm_and_substitution(self):
        rec = perfect()
        rec.update(
            D01bE="over_budget",
            D02bE="pivot_late",
            D03bL="unreadable",
            D04bL="pivot_late",
            D04bE="over_budget",
            D05aE="over_budget",
        )
        out = summarize(rec)
        pairs = out["impossible"]
        self.assertEqual(
            [pairs[k] for k in ("lost", "recovered", "both", "neither")], [2, 1, 28, 1]
        )
        self.assertEqual(pairs["lost_to_expensive"], 1)
        self.assertEqual(pairs["transitions"]["pivot_late>over_budget"], 1)
        self.assertEqual(out["direction"], "harm")
        self.assertEqual(out["all_six"], 11)
        self.assertEqual(out["triples"], {"L": 14, "E": 12})
        self.assertEqual(out["margins"]["exact"]["lost"], 1)

    def test_correlated_pairs_count_once(self):
        rec = perfect()
        for t in IMPOSSIBLE:
            if t.endswith("L"):
                rec[t] = "other_late"
        out = summarize(rec)
        self.assertEqual(out["direction"], "improvement")
        self.assertEqual(out["impossible"]["net_lost"], -32)
        self.assertEqual(out["families"]["better"], 16)
        self.assertEqual(out["families"]["two_sided_p"], 2 / 2**16)
        rec = perfect()
        rec.update(D01bL="pivot_late", D01cE="unreadable")
        self.assertEqual(summarize(rec)["families"]["tied"], 16)

    def test_reject_missing_extra_and_contradictory_grades(self):
        rec = perfect()
        del rec["D12aE"]
        with self.assertRaises(ValueError):
            summarize(rec)
        for key, value in [
            ("D17aE", "correct_route"),
            ("D11bE", "both_limits"),
            ("D05aE", "correct_x"),
            ("D05aL", "pivot_late"),
            ("D05bL", "over_budget"),
            ("D01cE", "false_x"),
            ("D04cE", "correct_route"),
            ("D01bL", "unknown"),
        ]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                summarize({**perfect(), key: value})
