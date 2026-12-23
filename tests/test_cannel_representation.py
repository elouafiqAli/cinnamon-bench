import unittest
from copy import deepcopy
from itertools import product

from world.cannel import representation as r


def fixture():
    panel = {}
    for n, f in enumerate(r.FAMILIES):
        pos, rank = divmod(n, 4)
        ranks = [i for i in range(1, 5) if i != rank + 1]
        versions = [
            (0 if n < 8 else -3, -7),
            (1 if n < 12 else 7, -7),
            (-4, 0 if n % 2 == 0 else -6),
            (-4, 50 if n % 4 == 3 else 1),
        ]
        for side, (m, c) in zip("abcd", versions, strict=True):
            rows = [[1, -5, ranks[0]], [-2, 1, ranks[1]], [5, 8, ranks[2]]]
            rows.insert(pos, [m, c, rank + 1])
            panel[f + side] = rows
    return panel


def perfect():
    return {
        (t, a): "correct_x" if t in r.IMPOSSIBLE else "correct_route"
        for t, a in product(r.TASKS, r.ARMS)
    }


class RepresentationTests(unittest.TestCase):
    def test_render_signed_slack_and_independent_checks(self):
        self.assertEqual(r.supplement("A", 0, 1), "")
        self.assertEqual(
            r.supplement("B", -2, 1), " | time left +2 min | budget left -1 cents"
        )
        self.assertEqual(
            r.supplement("B", 1, 0), " | time left -1 min | budget left +0 cents"
        )
        for m, c in product([-1, 0, 1], repeat=2):
            time = "PASS" if m <= 0 else "FAIL"
            cost = "PASS" if c <= 0 else "FAIL"
            self.assertEqual(r.supplement("C", m, c), f" | time {time} | budget {cost}")
        for values in (("D", 1, 2), ("B", False, 2), ("C", 1, 0.5)):
            with self.assertRaises(ValueError):
                r.supplement(*values)

    def test_strict_actions_against_all_four_rows(self):
        panel = fixture()
        for task, rows in panel.items():
            pivot = r.audit_panel(panel)[task[:3]]
            valid = task[-1] in "ac"
            self.assertEqual(
                r.grade(rows, "decline", pivot), "false_x" if valid else "correct_x"
            )
            self.assertEqual(r.grade(rows, "unreadable", pivot), "unreadable")
            self.assertEqual(r.grade(rows, True, pivot), "unreadable")
            for pos in range(4):
                if pos == pivot:
                    expected = {"b": "pivot_late", "d": "pivot_over"}.get(
                        task[-1], "correct_route"
                    )
                else:
                    expected = ("other_late", "other_over", "other_both")[
                        pos - (pos > pivot)
                    ]
                self.assertEqual(r.grade(rows, pos + 1, pivot), expected)

    def test_panel_controls(self):
        panel = fixture()
        scores = r.shortcuts(panel)
        self.assertEqual(scores["both_limits"]["complete"], 16)
        self.assertEqual(scores["always_x"]["declines"], 32)
        self.assertEqual(scores["time_only"]["price"], 0)
        self.assertEqual(scores["price_only"]["time"], 0)
        self.assertEqual(scores["shortest"]["routes"], 8)
        for task, i, row in (
            ("V01a", 0, [-1, -7, 1]),  # wrong mix
            ("V01b", 0, [1, -6, 1]),  # price drift
            ("V01d", 0, [-5, 1, 1]),  # time drift
            ("V01a", 1, [-1, -1, 2]),  # second feasible row
            ("V01d", 2, [-2, 0, 3]),  # solvable
            ("V01c", 2, [-2, 2, 3]),  # competitor drift
            ("V13b", 3, [6, -7, 1]),  # undersized miss
            ("V04d", 0, [-4, 49, 4]),
        ):
            changed = deepcopy(panel)
            changed[task][i] = row
            with self.subTest(task=task), self.assertRaises(ValueError):
                r.audit_panel(changed)
        del panel["V16a"]
        with self.assertRaises(ValueError):
            r.audit_panel(panel)

    def test_no_netting_a_lost_route(self):
        rec = perfect()
        rec["V01a", "A"] = "false_x"
        rec["V01b", "A"] = "pivot_late"
        rec["V02d", "A"] = "other_late"
        rec["V02a", "B"] = "unreadable"
        rec["V03d", "B"] = "pivot_over"
        out = r.summarize(rec)
        self.assertEqual(out["arms"]["A"]["complete"], 14)
        self.assertEqual(out["arms"]["A"]["time"], 15)
        self.assertEqual(out["arms"]["A"]["price"], 15)
        self.assertTrue(out["arms"]["C"]["perfect"])
        b = out["comparisons"]["B-A"]
        self.assertEqual(
            b["declines"], {"both": 29, "gains": 2, "losses": 1, "neither": 0, "net": 1}
        )
        self.assertEqual(
            b["routes"], {"both": 30, "gains": 1, "losses": 1, "neither": 0, "net": 0}
        )
        self.assertFalse(b["improved_without_route_loss"])
        self.assertTrue(out["comparisons"]["C-A"]["improved_without_route_loss"])
        self.assertEqual(out["comparisons"]["C-B"]["routes"]["gains"], 1)

    def test_tie_and_incomplete_recovery(self):
        rec = perfect()
        rec["V01d", "A"] = "other_over"
        rec["V01d", "B"] = "other_both"
        rec["V01b", "A"] = "other_late"
        rec["V02d", "C"] = "pivot_over"
        rec["V02b", "C"] = "unreadable"
        out = r.summarize(rec)
        self.assertTrue(out["comparisons"]["B-A"]["improved_without_route_loss"])
        self.assertFalse(out["arms"]["B"]["perfect"])
        self.assertFalse(out["comparisons"]["C-A"]["improved_without_route_loss"])

    def test_reject_partial_or_impossible_grades(self):
        rec = perfect()
        del rec["V02c", "A"]
        with self.assertRaises(ValueError):
            r.summarize(rec)
        for task, status in (
            ("V01b", "false_x"),
            ("V01a", "correct_x"),
            ("V01c", "pivot_over"),
            ("V02b", "pivot_over"),
            ("V02d", "correct_route"),
            ("V03d", "invalid"),
            ("V17d", "correct_x"),
        ):
            with self.subTest(task=task), self.assertRaises(ValueError):
                r.summarize({**perfect(), (task, "C"): status})

    def test_count_controls_distinguish_conjunction_from_counts(self):
        panel = fixture()
        # In V02, each fixed alternative passes exactly one test.
        for side in "abcd":
            panel["V02" + side][-1][0] = -2
        rec = perfect()
        rec["V01a", "C"] = "false_x"
        rec["V02b", "C"] = "other_late"
        out = r.count_controls(panel, rec)
        self.assertEqual(out["four_passes"]["totals"], {"routes": 30, "declines": 2})
        self.assertEqual(out["two_each"]["totals"], {"routes": 30, "declines": 1})
        self.assertEqual(out["two_each"]["arms"]["C"], {"routes": 29, "declines": 0})
