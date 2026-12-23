import unittest
from copy import deepcopy

from world.cannel import matrix as m


def fixture():
    panel = {}
    for n, f in enumerate(m.FAMILIES):
        pos, rank = divmod(n, 4)
        others = [i for i in range(1, 5) if i != rank + 1]
        for cell in m.CELLS:
            rows = [[1, -1, others[0]], [0, 1, others[1]], [2, 3, others[2]]]
            rows.insert(pos, [m.TIMES[cell[0]], m.PRICES[cell[1]], rank + 1])
            panel[f + cell] = rows
    return panel


def perfect():
    return {t: m.grade(t, "decline" if t in m.IMPOSSIBLE else "pivot") for t in m.TASKS}


class MatrixTests(unittest.TestCase):
    def test_cartesian(self):
        out = m.summarize(perfect())
        self.assertEqual(len(m.TASKS), 192)
        self.assertEqual(
            (out["routes"], out["declines"], out["complete"]), (64, 128, 16)
        )
        self.assertEqual(out["corner"]["both"], 16)
        for summary in out["pairs"].values():
            self.assertEqual(summary["pairs"], 32)
            self.assertEqual(summary["both"], 32)

    def test_constant_answers(self):
        for a, expected in [("decline", 128), ("pivot", 64)]:
            out = m.summarize({t: m.grade(t, a) for t in m.TASKS})
            self.assertEqual(out["correct"], expected)
            self.assertEqual(out["complete"], 0)
            self.assertEqual(out["pairs"]["time"]["both"], 0)
            self.assertEqual(out["pairs"]["price"]["both"], 0)

    def test_thresholds(self):
        for cell, status in {
            "be": "correct_route",
            "au": "correct_route",
            "bo": "pivot_over",
            "ao": "pivot_over",
            "cu": "pivot_late",
            "de": "pivot_late",
            "co": "pivot_both",
            "do": "pivot_both",
        }.items():
            self.assertEqual(m.grade("M05" + cell, "pivot"), status)
        with self.assertRaises(ValueError):
            m.violation(0.1, 0)
        with self.assertRaises(ValueError):
            m.grade("M17au", "decline")
        with self.assertRaises(ValueError):
            m.grade("M09au", "maybe")

    def test_change_and_failed_start(self):
        rec = perfect()
        rec.update(
            M01be="false_x",
            M02ce="pivot_late",
            M03bo="other_over",
            M04ce="other_late",
            M04bo="pivot_over",
            M05bu="unreadable",
            M05cu="pivot_late",
        )
        out = m.summarize(rec)
        self.assertEqual(
            out["corner"],
            {
                "anchor_failed": 1,
                "price_only": 1,
                "time_only": 1,
                "both": 12,
                "neither": 1,
            },
        )
        self.assertEqual(out["complete"], 11)
        t = out["pairs"]["time"]
        self.assertEqual(
            [t[k] for k in ("both", "first_only", "second_only", "neither")],
            [28, 2, 1, 1],
        )
        self.assertEqual(
            t["after_correct"], {"correct_x": 28, "other_late": 1, "pivot_late": 1}
        )
        self.assertEqual(out["pairs"]["price"]["both"], 29)

    def test_wrong_grades(self):
        rec = perfect()
        del rec["M03au"]
        with self.assertRaises(ValueError):
            m.summarize(rec)
        for t, s in (
            ("M05ae", "correct_x"),
            ("M03bo", "pivot_both"),
            ("M04ce", "correct_route"),
            ("M17au", "unreadable"),
            ("M10de", "invalid"),
        ):
            with self.subTest(task=t), self.assertRaises(ValueError):
                m.summarize({**perfect(), t: s})

    def test_blind_policies(self):
        out = m.shortcuts(fixture())
        self.assertEqual(out["both_limits"]["complete"], 16)
        self.assertEqual(out["always_x"]["declines"], 128)
        self.assertEqual(out["exact_arrival"]["price"], 0)
        self.assertEqual(out["exact_budget"]["time"], 0)
        self.assertEqual(out["shortest"]["routes"], 16)
        self.assertEqual(out["exact_both"]["routes"], 16)
        self.assertEqual(out["exact_both"]["declines"], 128)
        self.assertEqual(out["earliest"]["declines"], 0)
        self.assertEqual(out["one_minute_grace"]["time"], 0)
        self.assertEqual(out["one_cent_grace"]["price"], 0)
        for name, score in out.items():
            if name != "both_limits":
                self.assertEqual(score["complete"], 0)

    def test_reject_unmatched_tables(self):
        panel = fixture()
        for key, index, val in (
            ("M01bo", 0, [0, 0, 1]),
            ("M02ce", 1, [1, -2, 1]),
            ("M01de", 0, [10, 0, 3]),
            ("M02au", 1, [0, 0, 1]),
            ("M11cu", 2, [True, -1, 3]),
        ):
            copy = deepcopy(panel)
            copy[key][index] = val
            with self.subTest(task=key), self.assertRaises(ValueError):
                m.audit_panel(copy)
        del panel["M01bu"]
        with self.assertRaises(ValueError):
            m.audit_panel(panel)
