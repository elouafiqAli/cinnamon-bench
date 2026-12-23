import unittest
from itertools import product

from world.cannel.timing import ARMS, CLOCKS, IMPOSSIBLE, TASKS, timing


def perfect():
    return {
        (t, a): "correct_x" if t in IMPOSSIBLE else "correct_route"
        for t, a in product(TASKS, ARMS)
    }


class TimingTests(unittest.TestCase):
    def test_all_correct(self):
        out = timing(perfect(), IMPOSSIBLE)
        for arm in out["arms"].values():
            self.assertEqual(arm["families"], 16)
            self.assertEqual(arm["correct"]["route"], 22)
            self.assertEqual(arm["correct"]["no_route"], 18)
            self.assertEqual(arm["clock"]["all_three"], 8)
            self.assertEqual(arm["all_affordable"]["all_three"], 4)
        self.assertFalse(any(out["directional_gain"].values()))

    def test_never_abstain(self):
        rows = perfect()
        for t in IMPOSSIBLE:
            rows[t, "A"] = "infeasible"
        out = timing(rows, IMPOSSIBLE)
        self.assertEqual(out["arms"]["A"]["families"], 6)
        self.assertEqual(out["arms"]["A"]["correct"]["route"], 22)
        self.assertEqual(out["arrival_vs"]["O"]["no_route"]["losses"], 18)

    def test_always_abstain(self):
        rows = perfect()
        for t in set(TASKS) - IMPOSSIBLE:
            rows[t, "A"] = "false_x"
        a = timing(rows, IMPOSSIBLE)["arms"]["A"]
        self.assertEqual(a["families"], 0)
        self.assertEqual(a["clock"]["one_late"], 8)
        self.assertEqual(a["clock"]["exact_and_one"], 0)

    def test_near_and_far_need_the_same_family(self):
        rows = perfect()
        for i, f in enumerate(CLOCKS):
            rows[f + ("b" if i < 4 else "c"), "A"] = "infeasible"
        a = timing(rows, IMPOSSIBLE)["arms"]["A"]
        self.assertEqual(a["clock"]["one_only"], 4)
        self.assertEqual(a["clock"]["ten_only"], 4)
        self.assertEqual(a["clock"]["all_three"], 0)
        self.assertEqual(a["all_affordable"]["ten_late"], 4)

    def test_net_and_two_controls(self):
        rows = perfect()
        rows["T01a", "O"] = "unreadable"
        rows["T01b", "N"] = "infeasible"
        rows["T05c", "O"] = "infeasible"
        r = timing(rows, IMPOSSIBLE)
        self.assertTrue(r["directional_gain"]["route"])
        self.assertFalse(r["directional_gain"]["no_route"])
        self.assertEqual(r["arrival_vs"]["N"]["complete"]["net"], 1)
        rows["T02b", "A"] = "infeasible"
        r = timing(rows, IMPOSSIBLE)
        self.assertFalse(r["directional_gain"]["route"])
        self.assertEqual(
            r["arrival_vs"]["N"]["route"],
            {"wins": 1, "ties": 20, "losses": 1, "net": 0},
        )

    def test_fail_closed(self):
        bad = perfect()
        bad.pop(("T10c", "O"))
        for r in (
            bad,
            perfect() | {("T05c", "N"): "false_x"},
            perfect() | {("T03a", "O"): "correct_x"},
            perfect() | {("T07b", "A"): "missing"},
        ):
            with self.assertRaises(ValueError):
                timing(r, IMPOSSIBLE)
        with self.assertRaises(ValueError):
            timing(perfect(), set())
