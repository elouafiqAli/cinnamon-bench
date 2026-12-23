import unittest
from copy import deepcopy
from itertools import permutations, product

from world.cannel import price_swap as s


def fixture():
    panel = {}
    # Four arrivals, exactly two in budget. A change in price ownership
    # changes the intersection without changing either marginal count.
    for f, order in zip(s.FAMILIES, permutations(range(4)), strict=True):
        for side, prices in zip(
            "abcd",
            [(0, 51, 1, -3), (1, 51, 0, -3), (51, 0, 1, -3), (51, 1, 0, -3)],
            strict=True,
        ):
            rows = [
                [m, c, order[i] + 1]
                for i, (m, c) in enumerate(zip((0, -4, 1, 9), prices, strict=True))
            ]
            panel[f + side] = [rows[order.index(i)] for i in range(4)]
    return panel


def perfect():
    return {
        (t, a): "correct_x" if t in s.IMPOSSIBLE else "correct_route"
        for t, a in product(s.TASKS, s.ARMS)
    }


class PriceSwapTests(unittest.TestCase):
    def test_all_assignments_and_responses(self):
        panel = fixture()
        roles = s.audit_panel(panel)
        self.assertEqual(len(set(roles.values())), 24)
        for t, rows in panel.items():
            feasible = t[-1] in "ac"
            self.assertEqual(
                s.grade(rows, "decline"), "false_x" if feasible else "correct_x"
            )
            for illegal in (None, True, 0, 5, "unreadable"):
                self.assertEqual(s.grade(rows, illegal), "unreadable")
            statuses = [s.grade(rows, i + 1) for i in roles[t[:3]]]
            expected = {
                "a": ["correct_route", "over", "both", "late"],
                "b": ["over", "over", "late", "late"],
                "c": ["over", "correct_route", "both", "late"],
                "d": ["over", "over", "late", "late"],
            }
            self.assertEqual(statuses, expected[t[-1]])

    def test_reject_schedule_and_price_drift_even_with_matching_counts(self):
        panel = fixture()
        for task, i, j, x in (
            ("W01b", 0, 0, -3),
            ("W01c", 1, 0, 1),
            ("W01b", 2, 1, -1),
            ("W01a", 0, 1, -3),
            ("W01a", 0, 1, 1),
            ("W01d", 3, 2, True),
        ):
            altered = deepcopy(panel)
            altered[task][i][j] = x
            with self.subTest(task=task, i=i), self.assertRaises(ValueError):
                s.audit_panel(altered)
        for first, second in (("a", "c"), ("d", "b")):
            with self.assertRaises(ValueError):
                s.audit_panel({**panel, "W01" + first: panel["W01" + second]})
        # The same number of passes and same multiset can hide a wrong swap.
        changed = deepcopy(panel)
        rows = changed["W01d"]
        rows[2][1], rows[3][1] = rows[3][1], rows[2][1]
        with self.assertRaises(ValueError):
            s.audit_panel(changed)
        del panel["W01b"]
        with self.assertRaises(ValueError):
            s.audit_panel(panel)

    def test_reject_rank_shortcuts(self):
        panel = fixture()
        altered = deepcopy(panel)
        for side in "abcd":
            for row in altered["W01" + side]:
                if row[1] <= 0:
                    row[1] = -3 - row[1]
        with self.assertRaisesRegex(ValueError, "price order"):
            s.audit_panel(altered)
        altered = deepcopy(panel)
        for side in "abcd":
            rows = altered["W01" + side]
            rows[0][2], rows[3][2] = rows[3][2], rows[0][2]
        with self.assertRaisesRegex(ValueError, "duration"):
            s.audit_panel(altered)
        for side in "abcd":
            panel["W01" + side] = panel["W02" + side]
        with self.assertRaisesRegex(ValueError, "display"):
            s.audit_panel(panel)

    def test_blind_policies(self):
        scores = s.shortcuts(fixture())
        self.assertTrue(scores["both_limits"]["perfect"])
        self.assertEqual(scores["always_x"]["correct"], 48)
        self.assertEqual(scores["always_x"]["stable"], 24)
        self.assertEqual(scores["one_cent_grace"]["declines"], 0)
        self.assertEqual(scores["one_minute_grace"]["declines"], 0)
        for name in ("always_x", "shortest", "time_only", "price_only"):
            self.assertEqual(scores[name]["flips"], 0)
            self.assertEqual(scores[name]["complete"], 0)

    def test_paired_losses_and_gate(self):
        rec = perfect()
        rec["W01b", "A"] = "over"
        rec["W01d", "A"] = "late"
        rec["W02b", "A"] = "unreadable"
        rec["W03c", "A"] = "false_x"
        rec["W04a", "C"] = "both"
        rec["W05b", "C"] = "late"
        out = s.summarize(rec)
        a, c = out["arms"]["A"], out["arms"]["C"]
        self.assertEqual(
            (a["flips"], a["switch"], a["stable"], a["complete"]), (44, 23, 22, 21)
        )
        self.assertFalse(a["strong"])
        self.assertTrue(c["strong"])
        self.assertFalse(c["perfect"])
        cmp = out["comparisons"]["C-A"]
        self.assertEqual(cmp["routes"]["net"], 0)
        self.assertEqual(cmp["declines"]["net"], 2)
        self.assertEqual(
            cmp["complete"],
            {"both": 19, "gains": 3, "losses": 2, "neither": 0, "net": 1},
        )
        self.assertFalse(cmp["improved_without_route_loss"])
        rec["W04a", "C"] = "correct_route"
        self.assertTrue(
            s.summarize(rec)["comparisons"]["C-A"]["improved_without_route_loss"]
        )

    def test_missing_and_incoherent_grades(self):
        rec = perfect()
        self.assertTrue(s.summarize(rec)["arms"]["C"]["perfect"])
        for task, status in (
            ("W01b", "both"),
            ("W01d", "correct_route"),
            ("W02a", "correct_x"),
            ("W02b", "false_x"),
            ("W03c", "unknown"),
            ("W25a", "unreadable"),
        ):
            with self.subTest(task=task), self.assertRaises(ValueError):
                s.summarize({**rec, (task, "A"): status})
        del rec["W12b", "C"]
        with self.assertRaises(ValueError):
            s.summarize(rec)
