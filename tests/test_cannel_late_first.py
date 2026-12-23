import unittest
from collections import Counter
from itertools import combinations, permutations

from world.cannel import late_first as s


def panel():
    result = {}
    for i, f in enumerate(s.FAMILIES):
        e, h = (1, 67) if i & 1 else (56, 1)
        late, other = (8, 1) if i & 2 else (1, 13)
        for side in "ab":
            prices = (e, 0, h, -6) if side == "a" else (e, h, 0, -6)
            result[f + side] = [
                [m, c, (i + j) % 4 + 1]
                for j, (m, c) in enumerate(
                    zip((-7, 0, late, other), prices, strict=True)
                )
            ]
    return result


def perfect():
    return {
        (t, v): 2 if t[-1] == "a" else "decline"
        for t in s.TASKS
        for v in s.views(t[:3])
    }


def fail_baseline(count):
    picks = perfect()
    for f in s.FAMILIES[:count]:
        for base, _, _ in s.triples(f):
            picks[f + "b", base] = s.ROLES.index(base[0]) + 1
    return picks


class LateFirstTests(unittest.TestCase):
    def test_all_late_first_orders_and_exact_swaps(self):
        expected = {"".join(v) for v in permutations("ETLF") if v[0] in "LF"}
        for f in s.FAMILIES:
            self.assertEqual(len(s.views(f)), 12)
            self.assertEqual(set(s.views(f)), expected)
            for base, middle, end in s.triples(f):
                self.assertEqual(middle, base[:2] + base[3] + base[2])
                self.assertEqual(end, base[0] + base[2] + base[1] + base[3])
                self.assertIn(base[1] + base[3], ("ET", "TE"))
                self.assertIn(base[0] + base[2], ("LF", "FL"))
                for v in (base, middle, end):
                    for pos, (k, c) in enumerate(s.layout(f, v)):
                        self.assertEqual(k, s.ROLES.index(v[pos]))
                        self.assertEqual(c, s.LABELS[f][k])
                        self.assertEqual(s.decode(f, v, c), k + 1)
                    self.assertEqual(s.decode(f, v, "X"), "decline")
                    self.assertEqual(s.decode(f, v, "Z"), "unreadable")
        for i, j in combinations(range(4), 2):
            self.assertEqual(
                Counter((x[i], x[j]) for x in s.LABELS.values()),
                Counter({x: 4 for x in permutations("ABCD", 2)}),
            )

    def test_perfection_is_not_evidence_of_improvement(self):
        picks = perfect()
        self.assertEqual(len(picks), 1152)
        out = s.summarize(panel(), picks)
        self.assertEqual(out["complete"], 48)
        self.assertFalse(out["generalized"])
        for name in ("middle", "end"):
            test = out["comparisons"][name]["test"]
            self.assertEqual(
                (test["p"], test["tied"], test["flip_tail"]), (1, 48, 2**48)
            )

    def test_shared_baseline_and_paired_counts(self):
        picks = fail_baseline(48)
        out = s.summarize(panel(), picks)
        self.assertEqual(out["separated"]["declines"], 0)
        self.assertEqual(out["separated"]["picked_first_b"], 192)
        self.assertTrue(out["improved_without_route_loss"])
        for name in ("middle", "end"):
            row = out["comparisons"][name]
            self.assertEqual(row["declines"]["gains"], 192)
            self.assertEqual(row["test"]["p"], 1 / 2**48)
            self.assertEqual(row["test"]["flip_tail"], 1)
        diag = s.breakdown(panel(), picks)
        self.assertEqual(diag["correctness_patterns"]["b"], {"011": 192})
        self.assertEqual(diag["grouped_decision_disagreements"]["b"], 0)
        for cell in diag["strata"].values():
            for row in cell.values():
                self.assertEqual(row["declines"]["gains"], 96)

    def test_no_selecting_one_arm_or_counting_views_as_errands(self):
        for i, name in enumerate(("middle", "end"), 1):
            picks = fail_baseline(8)
            for f in s.FAMILIES[:4]:
                for triple in s.triples(f):
                    picks[f + "b", triple[i]] = 1
            result = s.summarize(panel(), picks)
            self.assertFalse(result["generalized"])
            self.assertEqual(result["comparisons"][name]["test"]["p"], 1 / 16)
            self.assertEqual(
                s.breakdown(panel(), picks)["grouped_decision_disagreements"]["b"], 16
            )

    def test_practical_guard_checks_each_valid_choice(self):
        for i, name in enumerate(("middle", "end"), 1):
            picks = fail_baseline(5)
            picks["K01a", s.triples("K01")[0][i]] = "unreadable"
            picks["K01a", s.triples("K01")[1][0]] = "decline"
            out = s.summarize(panel(), picks)
            self.assertTrue(out["generalized"])
            self.assertFalse(out["improved_without_route_loss"])
            self.assertEqual(out[name]["unreadable"], 1)
            record = out["comparisons"][name]["choices"]
            self.assertEqual((record["losses"], record["net"]), (1, 0))

    def test_nonuniform_deltas(self):
        picks = fail_baseline(4)
        for f in s.FAMILIES[4:6]:
            picks[f + "b", s.triples(f)[0][1]] = 3
        row = s.summarize(panel(), picks)["comparisons"]["middle"]
        self.assertEqual(row["declines"]["net"], 14)
        self.assertEqual(row["test"]["p"], 22 / 64)
        self.assertEqual(row["test"]["flip_tail"], 4 * 2**42)

    def test_incomplete_or_invalid_inputs(self):
        with self.assertRaises(ValueError):
            s.layout("K01", "ETLF")
        with self.assertRaises(ValueError):
            s.views("J01")
        picks = perfect()
        key = ("K48b", "FLET")
        del picks[key]
        with self.assertRaises(ValueError):
            s.score(panel(), picks)
        for bad in (0, 5, None, "A", True, 1.0):
            with self.assertRaises(ValueError):
                s.score(panel(), {**picks, key: bad})
        for task in ("K01b", "K13a", "K26b", "K48a"):
            data = panel()
            data[task][0][1] += 1
            with self.assertRaises(ValueError):
                s.audit_panel(data)
