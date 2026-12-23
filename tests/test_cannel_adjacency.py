import unittest
from collections import Counter
from itertools import combinations, permutations

from world.cannel import adjacency as a


def panel():
    out = {}
    for start in range(0, 36, 12):
        groups = {"0": [0, 1, 2, 3, 0, 3], "1": [0, 1, 2, 3, 1, 2]}
        for i in range(start, start + 12):
            f = a.FAMILIES[i]
            flags = groups[a.MASK[i]].pop()
            e, h = (1, 53) if flags & 1 else (83, 1)
            l, fixed = (1, 8) if flags & 2 else (11, 1)
            for side in "ab":
                prices = (e, 0, h, -4) if side == "a" else (e, h, 0, -4)
                out[f + side] = [
                    [m, c, (i + j) % 4 + 1]
                    for j, (m, c) in enumerate(
                        zip((-10, 0, l, fixed), prices, strict=True)
                    )
                ]
    return out


def perfect():
    return {
        (t, v): 2 if t[-1] == "a" else "decline"
        for t in a.TASKS
        for v in a.views(t[:3])
    }


class AdjacencyTests(unittest.TestCase):
    def test_single_swap_without_reuse(self):
        count = Counter()
        for f in a.FAMILIES:
            self.assertEqual(len(set(a.views(f))), 8)
            for adj, sep in a.pairs(f):
                self.assertIn(adj[:2], ("ET", "TE"))
                self.assertEqual(adj[0], sep[0])
                j = sep.index(adj[1])
                self.assertIn(j, (2, 3))
                self.assertEqual(adj[j], sep[1])
                self.assertEqual([i for i in range(4) if adj[i] != sep[i]], [1, j])
                count[adj[0], j, sep[1]] += 1
                for v in (adj, sep):
                    for pos, (row, code) in enumerate(a.layout(f, v)):
                        self.assertEqual(row, a.ROLES.index(v[pos]))
                        self.assertEqual(code, a.LABELS[f][row])
                        self.assertEqual(a.decode(f, v, code), row + 1)
                    self.assertEqual(a.decode(f, v, "X"), "decline")
                    self.assertEqual(a.decode(f, v, "?"), "unreadable")
        self.assertEqual(len(count), 8)
        self.assertEqual(set(count.values()), {18})
        for i, j in combinations(range(4), 2):
            self.assertEqual(
                Counter((v[i], v[j]) for v in a.LABELS.values()),
                Counter({k: 3 for k in permutations("ABCD", 2)}),
            )

    def test_all_ties(self):
        result = a.summarize(panel(), perfect())
        self.assertEqual(result["complete"], 36)
        self.assertEqual(result["primary"]["flip_tail"], 2**36)
        self.assertEqual(result["primary"]["p"], 1)
        self.assertFalse(result["primary"]["replicated"])
        self.assertEqual(result["adjacent"]["both"], 144)

    def test_direction_and_route_loss_guard(self):
        rec = perfect()
        for f in a.FAMILIES:
            for adj, sep in a.pairs(f):
                rec[f + "b", sep] = 1
        result = a.summarize(panel(), rec)
        self.assertTrue(result["primary"]["improved_without_route_loss"])
        self.assertEqual(result["primary"]["flip_tail"], 1)
        self.assertEqual(result["primary"]["p"], 1 / 2**36)
        self.assertEqual(result["declines"]["gains"], 144)
        for group in a.breakdown(panel(), rec).values():
            self.assertEqual(group["declines"]["gains"], 72)
        f = a.FAMILIES[0]
        rec[f + "a", a.pairs(f)[0][0]] = "unreadable"
        rec[f + "a", a.pairs(f)[1][1]] = "decline"
        result = a.summarize(panel(), rec)
        self.assertTrue(result["primary"]["replicated"])
        self.assertFalse(result["primary"]["improved_without_route_loss"])
        self.assertEqual(result["choices"]["net"], 0)
        self.assertEqual(result["choices"]["losses"], 1)

    def test_lead_only_cannot_pass(self):
        rec = perfect()
        for f in a.FAMILIES:
            for v in a.views(f):
                if v[0] == "E":
                    rec[f + "b", v] = 1
        out = a.summarize(panel(), rec)
        self.assertEqual(out["primary"]["tied"], 36)
        self.assertEqual(out["declines"]["neither"], 72)
        self.assertFalse(out["primary"]["replicated"])

    def test_family_not_view_as_unit(self):
        rec = perfect()
        for f in a.FAMILIES[:4]:
            for _, sep in a.pairs(f):
                rec[f + "b", sep] = 1
        out = a.summarize(panel(), rec)
        self.assertEqual(out["primary"]["positive"], 4)
        self.assertEqual(out["primary"]["p"], 1 / 16)
        self.assertFalse(out["primary"]["replicated"])
        for f in a.FAMILIES[4:6]:
            rec[f + "b", a.pairs(f)[0][0]] = 1
        out = a.summarize(panel(), rec)
        self.assertEqual(out["primary"]["flip_tail"], 4 * 2**30)
        self.assertEqual(out["primary"]["p"], 22 / 64)
        self.assertEqual(out["declines"]["net"], 14)

    def test_bad_slots_and_unmatched_inputs(self):
        selections = perfect()
        del selections["J01a", "ETLF"]
        with self.assertRaises(ValueError):
            a.summarize(panel(), selections)
        for bad in (0, 5, True, 2.0, None, "X"):
            with self.assertRaises(ValueError):
                a.score(panel(), {**perfect(), ("J36b", "TELF"): bad})
        with self.assertRaises(ValueError):
            a.layout("J23", "LTFE")
        for task in ("J01a", "J19b", "J35a"):
            data = panel()
            data[task][0][1] += 1
            with self.assertRaises(ValueError):
                a.audit_panel(data)
