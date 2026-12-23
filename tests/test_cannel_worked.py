import unittest
from itertools import product

from world.cannel.worked import (
    ARMS,
    FAMILIES,
    LABELS,
    TASKS,
    ceiling,
    decision,
    transfer,
)

EMPTY = {"T05b", "T06a"}


def grades(counts):
    out = {}
    for t, arm in product(TASKS, ARMS):
        if t[:3] in counts[arm]:
            out[t, arm] = "correct_x" if t in EMPTY else "correct_route"
        else:
            out[t, arm] = "infeasible"
    return out


class WorkedTests(unittest.TestCase):
    def test_native_grade(self):
        v = dict(zip(LABELS, range(1, 6), strict=True))
        for c in LABELS:
            self.assertEqual(
                decision([v[c]], v, c), "correct_x" if c == "X" else "correct_route"
            )
        self.assertEqual(decision([1], v, "X"), "infeasible")
        self.assertEqual(decision([5], v, "D"), "false_x")
        for bad in [[0, 1], [0], [True], [], [1, 2]]:
            self.assertEqual(decision(bad, v, "A"), "unreadable")
        with self.assertRaises(ValueError):
            decision([1], dict(v, X=1), "A")

    def test_answer_on_one_side_cannot_win_family(self):
        r = grades(dict.fromkeys(ARMS, FAMILIES))
        r["T01a", "C"] = "infeasible"
        r["T01b", "F"] = "false_x"
        out = transfer(r, EMPTY)
        self.assertEqual(out["ceiling"]["union"], 7)
        self.assertEqual(out["uniform"]["complete"], 7)
        self.assertFalse(out["transfer_signal"])

    def test_selector_headroom(self):
        all_f = set(FAMILIES)
        for n in range(9):
            set_a = set(FAMILIES[:n])
            for f in (all_f, all_f - set_a, set(FAMILIES[1:6])):
                m = ceiling(set_a, f)
                self.assertEqual(m["over_fixed"], len(set_a | f) - max(n, len(f)))
                self.assertEqual(m["over_uniform"], len(set_a | f) - (n + len(f)) / 2)

    def test_selection_and_transfer_are_different(self):
        r = grades(
            dict.fromkeys(ARMS[:2], FAMILIES[4:])
            | {"C": FAMILIES[2:], "F": FAMILIES[:2] + FAMILIES[4:]}
        )
        self.assertTrue(transfer(r, EMPTY)["selection_potential"])
        self.assertTrue(transfer(r, EMPTY)["transfer_signal"])
        r["T05b", "C"] = "infeasible"
        self.assertFalse(transfer(r, EMPTY)["transfer_signal"])
        r = grades(
            dict.fromkeys(ARMS[:2], FAMILIES[4:]) | dict.fromkeys(ARMS[2:], FAMILIES)
        )
        self.assertFalse(transfer(r, EMPTY)["selection_potential"])
        self.assertTrue(transfer(r, EMPTY)["transfer_signal"])

    def test_fail_closed(self):
        r = grades(dict.fromkeys(ARMS, FAMILIES))
        for bad in (
            {},
            dict(list(r.items())[1:]),
            r | {("T05b", "C"): "correct_route"},
        ):
            with self.assertRaises(ValueError):
                transfer(bad, EMPTY)
        with self.assertRaises(ValueError):
            transfer(r, {"T05a", "T05b"})

    def test_separate_guards(self):
        r = grades(
            dict.fromkeys(ARMS[:2], FAMILIES[6:]) | dict.fromkeys(ARMS[2:], FAMILIES)
        )
        r["T07a", "F"] = "false_x"
        out = transfer(r, EMPTY)
        self.assertTrue(out["transfer_checks"]["two_net"])
        self.assertFalse(out["transfer_checks"]["preserve"])
        self.assertFalse(out["transfer_signal"])
