import unittest
from collections import Counter
from copy import deepcopy
from itertools import product

from world.cannel import position as p


def panel():
    result = {}
    for i, f in enumerate(p.FAMILIES):
        ranks = [(i + k) % 4 + 1 for k in range(4)]
        money = (1, 52) if i % 2 else (77, 1)
        late = (1, 9) if i % 4 < 2 else (7, 1)
        a = [
            [-6, money[0], ranks[0]],
            [0, 0, ranks[1]],
            [late[0], money[1], ranks[2]],
            [late[1], -8, ranks[3]],
        ]
        b = deepcopy(a)
        b[1][1], b[2][1] = b[2][1], b[1][1]
        result[f + "a"], result[f + "b"] = a, b
    return result


def ideal():
    return {
        (t, v): 2 if t.endswith("a") else "decline"
        for t, v in product(p.TASKS, p.VIEWS)
    }


class PositionTests(unittest.TestCase):
    def test_cross_every_route_independently(self):
        orders = Counter()
        for f in p.FAMILIES:
            seen = [set() for _ in range(4)]
            for v in p.VIEWS:
                layout = p.layout(f, v)
                self.assertEqual(layout[int(v[0]) - 1], (0, v[1]))
                self.assertEqual(sorted(i for i, _ in layout), list(range(4)))
                self.assertEqual(sorted(c for _, c in layout), list(p.LETTERS))
                orders[tuple(c for _, c in layout)] += 1
                for pos, (i, c) in enumerate(layout):
                    seen[i].add((pos, c))
                    self.assertEqual(p.decode(f, v, c), i + 1)
                self.assertEqual(p.decode(f, v, "X"), "decline")
                self.assertEqual(p.decode(f, v, None), "unreadable")
            self.assertEqual([len(x) for x in seen], [16] * 4)
            for l in p.LETTERS:
                self.assertEqual(
                    len({tuple(sorted(p.layout(f, x + l))) for x in p.POSITIONS}), 1
                )
            for x in p.POSITIONS:
                self.assertEqual(
                    len({tuple(i for i, _ in p.layout(f, x + l)) for l in p.LETTERS}), 1
                )
        self.assertEqual(len(orders), 24)
        self.assertEqual(set(orders.values()), {8})

    def test_ideal_and_sign_ties(self):
        result = p.summarize(panel(), ideal())
        self.assertEqual(result["complete"], 12)
        self.assertEqual(result["total"]["both"], 192)
        self.assertEqual(result["primary"]["p"], 1.0)
        self.assertFalse(result["primary"]["replicated"])
        ref = p.position_reference(panel(), ideal())
        self.assertEqual(ref["arrangements"], 4**12)
        self.assertEqual(ref["at_least_observed"], ref["arrangements"])

    def test_position_bias(self):
        picks = ideal()
        for f, l in product(p.FAMILIES, p.LETTERS):
            picks[f + "b", "1" + l] = 1
        result = p.summarize(panel(), picks)
        self.assertEqual(result["primary"]["positive"], 12)
        self.assertEqual(result["primary"]["p"], 1 / 2**12)
        self.assertTrue(result["primary"]["replicated"])
        self.assertEqual(result["total"]["declines"], 144)
        self.assertEqual(result["positions"]["1"]["early_b"], 48)
        self.assertEqual(result["letters"]["C"]["early_b"], 12)
        ref = p.position_reference(panel(), picks)
        self.assertEqual(ref["at_least_observed"], 1)

    def test_letter_only_and_malformed_response(self):
        picks = ideal()
        for f, x in product(p.FAMILIES, p.POSITIONS):
            picks[f + "b", x + "B"] = 1
        picks["R01a", "1D"] = "unreadable"
        result = p.summarize(panel(), picks)
        self.assertEqual(result["primary"]["tied"], 12)
        self.assertEqual(result["letters"]["B"]["early_b"], 48)
        self.assertEqual(result["cells"]["1D"]["unreadable"], 1)
        self.assertEqual(result["total"]["routes"], 191)
        self.assertFalse(result["primary"]["replicated"])

    def test_mixed_signs_no_pseudoreplication(self):
        picks = ideal()
        for f in p.FAMILIES[:7]:
            picks[f + "b", "1A"] = 1
        for f in p.FAMILIES[7:9]:
            picks[f + "b", "2D"] = 1
        primary = p.summarize(panel(), picks)["primary"]
        self.assertEqual(primary["p"], 46 / 512)
        self.assertEqual(primary["tied"], 3)
        self.assertFalse(primary["replicated"])
        self.assertEqual(
            p.position_reference(panel(), picks)["at_least_observed"],
            (36 * 9 + 9 * 3 + 1) * 4**3,
        )

    def test_reject_unmatched_or_invalid(self):
        for task, row, index, value in [
            ("R01a", 0, 0, -1),
            ("R03b", 1, 1, -1),
            ("R04a", 3, 1, 9),
            ("R01b", 0, 2, True),
            ("R03b", 3, 1, -99),
        ]:
            m = panel()
            m[task][row][index] = value
            with self.assertRaises(ValueError):
                p.audit_panel(m)
        for bad in (True, 1.0, 0, 5, None, "X"):
            with self.assertRaises(ValueError):
                p.score(panel(), {**ideal(), ("R03b", "2D"): bad})
        picks = ideal()
        del picks["R01b", "4A"]
        with self.assertRaises(ValueError):
            p.summarize(panel(), picks)
        with self.assertRaises(ValueError):
            p.layout("R02", "5A")
