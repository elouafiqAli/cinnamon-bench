import unittest
from collections import Counter
from itertools import combinations, permutations, product

from world.cannel import transposition as s


def fixture():
    out = {}
    for i, f in enumerate(s.FAMILIES):
        early, high = (1, 83) if i % 2 else (123, 1)
        late, other = (1, 12) if i % 4 < 2 else (8, 1)
        ranks = [(i + k) % 4 + 1 for k in range(4)]
        for side in "ab":
            costs = (early, 0, high, -2) if side == "a" else (early, high, 0, -2)
            out[f + side] = [
                [m, c, r]
                for m, c, r in zip((-9, 0, late, other), costs, ranks, strict=True)
            ]
    return out


def perfect():
    return {
        (t, v): 2 if t[-1] == "a" else "decline" for t, v in product(s.TASKS, s.VIEWS)
    }


class TranspositionTests(unittest.TestCase):
    def test_orders_and_labels(self):
        for i, j in combinations(range(4), 2):
            self.assertEqual(
                {(labels[i], labels[j]) for labels in s.LABELS.values()},
                set(permutations("ABCD", 2)),
            )
        self.assertEqual(len(s.FIRST), 6)
        for f in s.FAMILIES:
            orders = Counter()
            for v in s.VIEWS:
                labels = s.layout(f, v)
                orders[tuple(c for i, c in labels)] += 1
                for idx, (physical, letter) in enumerate(labels):
                    self.assertEqual(physical, s.ROLES.index(v[idx]))
                    self.assertEqual(s.decode(f, v, letter), physical + 1)
                    self.assertEqual(letter, s.LABELS[f][physical])
                self.assertEqual(s.decode(f, v, "X"), "decline")
                self.assertEqual(s.decode(f, v, None), "unreadable")
            self.assertEqual(len(orders), 24)
            self.assertEqual(set(orders.values()), {1})

    def test_complete_swap_pairs(self):
        for r in "TLF":
            u, w = [k for k in s.ROLES if k not in ("E", r)]
            swapped = set()
            for left in s.FIRST:
                right = s.exchange(left, "E", r)
                swapped.add(right)
                j = left.index(r)
                self.assertEqual((right[0], right[j]), (r, "E"))
                self.assertEqual({i for i in range(4) if left[i] != right[i]}, {0, j})
                self.assertEqual(
                    s.exchange(s.exchange(left, u, w), "E", r), s.exchange(right, u, w)
                )
            self.assertEqual(swapped, {v for v in s.VIEWS if v[0] == r})
        for v, x, y in [("EELF", "E", "L"), ("ETLF", "E", "E"), ("ETLF", "A", "E")]:
            with self.assertRaises(ValueError):
                s.exchange(v, x, y)

    def test_all_ties(self):
        out = s.summarize(fixture(), perfect())
        self.assertEqual(out["complete"], 12)
        self.assertEqual(out["total"]["both"], 288)
        self.assertEqual(out["primary"]["flip_tail"], 4096)
        self.assertFalse(out["primary"]["replicated"])

    def test_first_vs_other_timely(self):
        picks = perfect()
        for f, v in product(s.FAMILIES, s.VIEWS):
            if v[0] in "ET":
                picks[f + "b", v] = s.ROLES.index(v[0]) + 1
        out = s.summarize(fixture(), picks)
        self.assertTrue(out["primary"]["replicated"])
        self.assertEqual(out["primary"]["p"], 1 / 4096)
        self.assertEqual(out["primary"]["flip_tail"], 1)
        self.assertEqual(out["first"]["T"]["picked_first_b"], 72)
        self.assertEqual(out["first"]["T"]["declines"], 0)
        paired = s.paired(fixture(), picks)
        for j in "234":
            self.assertEqual(paired["T"]["swaps"][j], {"E_to_T": 24})
            self.assertEqual(paired["L"]["swaps"][j], {"E_to_X": 24})

    def test_only_other_rows_matter(self):
        picks = perfect()
        for f, v in product(s.FAMILIES, s.VIEWS):
            if v.index("L") < v.index("F"):
                picks[f + "b", v] = 1
        out = s.summarize(fixture(), picks)
        self.assertEqual(out["primary"]["tied"], 12)
        paired = s.paired(fixture(), picks)["T"]
        for bystander in paired["bystanders"].values():
            self.assertEqual(bystander["changed_b"], 36)
            self.assertEqual(bystander["early_one"], 36)
            self.assertEqual(bystander["changed_a"], 0)
        self.assertEqual(paired["swaps"]["2"], {"E_to_E": 12, "X_to_X": 12})

    def test_mixed_magnitudes(self):
        picks = perfect()
        for f in s.FAMILIES[:6]:
            picks[f + "b", "ETLF"] = 1
        for v in s.VIEWS:
            if v[0] == "T":
                picks["U07b", v] = 1
        out = s.summarize(fixture(), picks)
        p = out["primary"]
        self.assertEqual(p["p"], 8 / 128)
        self.assertEqual(p["flip_tail"], 65 * 32)
        self.assertFalse(p["replicated"])

    def test_wrong_inventory_or_invalid_decision(self):
        p = perfect()
        del p["U01b", "ETLF"]
        with self.assertRaises(ValueError):
            s.summarize(fixture(), p)
        for bad in (True, 0, 5, "X", 1.0):
            p["U01b", "ETLF"] = bad
            with self.assertRaises(ValueError):
                s.paired(fixture(), p)
        m = fixture()
        m["U01a"][0][1] = -1
        with self.assertRaises(ValueError):
            s.audit_panel(m)
