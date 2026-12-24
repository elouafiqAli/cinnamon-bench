import unittest
from collections import Counter
from itertools import permutations

from world.cannel import feasibility as s


def panel():
    p = {}
    for i, f in enumerate(s.FAMILIES):
        for case in s.SIDES:
            a = 0 if case in "eb" else 1
            b = -39 if case in "tb" else 83
            c = -30 if i & 1 else 49
            d = -53 if i & 2 else 133
            p[f + case] = [[-11, a, 3], [0, b, 4], [1, c, 1], [9, d, 2]]
    return p


def perfect(both=1):
    ok = {"n": "decline", "e": 1, "t": 2, "b": both}
    return {(t, v): ok[t[-1]] for t in s.TASKS for v in s.views(t[:3])}


class FeasibilityTests(unittest.TestCase):
    def test_views_and_joint_masks(self):
        p = panel()
        masks = Counter()
        for f in s.FAMILIES:
            self.assertEqual(
                {s.positions(v) for v in s.views(f)},
                {"12", "13", "14", "23", "24", "34"},
            )
            for v in s.views(f):
                for pos, (k, c) in enumerate(s.layout(f, v)):
                    self.assertEqual(s.ROLES[k], v[pos])
                    self.assertEqual(c, s.LABELS[f][k])
                    self.assertEqual(s.decode(f, v, c), k + 1)
                self.assertEqual(s.decode(f, v, "X"), "decline")
                self.assertEqual(s.decode(f, v, "?"), "unreadable")
                for side in s.SIDES:
                    masks[
                        s.positions(v),
                        tuple(p[f + side][s.ROLES.index(k)][1] <= 0 for k in v),
                    ] += 1
        self.assertEqual(len(masks), 96)
        self.assertEqual(set(masks.values()), {12})
        self.assertEqual(
            Counter(s.LABELS.values()),
            Counter({"".join(x): 2 for x in permutations("ABCD")}),
        )

    def test_no_shortcut_perfection(self):
        out = s.baselines(panel())
        self.assertEqual(out["s13_correct"], 504)
        self.assertEqual(out["s13_by_case"], {"n": 72, "e": 0, "t": 216, "b": 216})
        self.assertEqual(out["s13_complete_quartets"], 0)
        self.assertEqual(out["affordable_count_ceiling"], 720)

    def test_dual_solution_acceptance(self):
        for pick in (1, 2):
            out = s.summarize(panel(), perfect(pick))
            self.assertEqual(out["correct"], 1152)
            self.assertEqual(out["quartets"], 288)
            self.assertEqual(out["complete"], 48)
            self.assertEqual(out["both_picks"], {s.ROLES[pick - 1]: 288})
            self.assertTrue(out["passed"])
        p = panel()
        self.assertEqual(s.grade(p["M01b"], "decline"), "false_x")
        self.assertEqual(s.grade(p["M01b"], 3), "both")
        self.assertEqual(s.grade(p["M02b"], 3), "late")
        self.assertEqual(s.grade(p["M01n"], 1), "over")

    def test_switch_and_complete_are_separate(self):
        rec = perfect()
        rec["M01e", "ETLF"] = 2
        rec["M02b", "ETLF"] = "unreadable"
        rec["M03n", "ETLF"] = 1
        out = s.summarize(panel(), rec)
        self.assertEqual(
            (out["switches"], out["quartets"], out["complete"]), (287, 285, 45)
        )
        self.assertEqual(out["all_six_switches"], 47)
        self.assertEqual(out["unreadable"], 1)
        self.assertEqual(out["by_case"]["n"], {"all_six": 47, "correct": 287})

    def test_engineering_threshold(self):
        rec = perfect()
        for i, f in enumerate(s.FAMILIES[:5], 1):
            rec[f + "t", s.views(f)[0]] = "decline"
            out = s.summarize(panel(), rec)
            self.assertEqual(out["complete"], 48 - i)
            self.assertEqual(out["passed"], i <= 4)

    def test_layout_effects_are_paired(self):
        rec = perfect()
        rec["M01t", "ELTF"] = 1
        rec["M02e", "ETLF"] = 2
        counts = s.breakdown(panel(), rec)
        self.assertEqual(
            counts["paired_layouts"]["13_to_12"], {"both": 190, "gain": 1, "loss": 1}
        )
        for key in ("apart", "grouped"):
            self.assertEqual(counts["slices"][key]["total"], 576)
            self.assertEqual(counts["slices"][key]["correct"], 575)
        self.assertEqual(counts["slices"]["affordable_2"]["total"], 432)

    def test_drift_and_inventory_rejected(self):
        for t, k, j in [("M01t", 2, 1), ("M02e", 0, 1), ("M03n", 0, 0), ("M48b", 1, 1)]:
            p = panel()
            p[t][k][j] += 1
            with self.assertRaises(ValueError):
                s.audit_panel(p)
        with self.assertRaises(ValueError):
            s.layout("M01", "TLEF")
        rec = perfect()
        del rec["M01n", "LEFT"]
        with self.assertRaises(ValueError):
            s.score(panel(), rec)
        for bad in (False, None, 1.0, 0, 5, "X"):
            with self.assertRaises(ValueError):
                s.score(panel(), {**rec, ("M01n", "LEFT"): bad})
