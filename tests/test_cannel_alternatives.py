import unittest
from itertools import product

from world.cannel.alternatives import CONDITIONS, TASKS, VERSIONS, price_audit, report


def fixture():
    # Toy times exercise inclusive endpoints and keep duration rank constant.
    pairs = (
        ("12", "34"),
        ("13", "24"),
        ("14", "23"),
        ("34", "12"),
        *(("12", "13", "23"),) * 4,
    )
    panel = {}
    for i, (versions, groups) in enumerate(zip(VERSIONS.values(), pairs, strict=True)):
        for t, pair in zip(versions, groups, strict=True):
            rows = []
            for pos, code in enumerate("ABCD"):
                rank = (pos + i) % 4 + 1
                late = str(rank) not in pair and not (rank == 4 and i >= 4)
                rows.append(
                    {
                        "code": code,
                        "name": "Place " + code,
                        "cents": rank * 100,
                        "depart": f"11:{10 * pos:02d}",
                        "minutes": 60 - 10 * pos + int(late),
                    }
                )
            panel[t] = {
                "id": t,
                "request": "Pick one",
                "rows": rows,
                "deadline": "12:00",
                "budget": 400 if i < 4 else 300,
            }
    return panel


class AlternativeTests(unittest.TestCase):
    def setUp(self):
        self.panel = fixture()
        self.truth = price_audit(self.panel)["truth"]

    def test_bound_holds_even_for_hindsight(self):
        audit = price_audit(self.panel)
        self.assertEqual(audit["best_static_per_family"], 8)
        self.assertEqual(audit["fixed_pair_complete_families"], 0)
        self.assertLessEqual(audit["middle_pair"], 8)
        for s in (self.panel["F01a"], self.panel["F01b"]):
            for r in s["rows"]:
                r["minutes"] = (
                    60 - int(r["depart"][3:]) + int(r["cents"] not in (200, 300))
                )
        with self.assertRaisesRegex(ValueError, "flip"):
            price_audit(self.panel)

    def test_one_changed_price_breaks_twin(self):
        self.panel["F01b"]["rows"][0]["cents"] += 1
        with self.assertRaisesRegex(ValueError, "static data"):
            price_audit(self.panel)

    def test_missing_rotation_and_prices(self):
        self.panel["F05b"]["rows"] = self.panel["F05a"]["rows"]
        with self.assertRaisesRegex(ValueError, "rotation"):
            price_audit(self.panel)
        self.panel = fixture()
        self.panel["F01a"]["rows"][0]["cents"] = 200
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            price_audit(self.panel)

    def test_valid_second_cannot_repair_first(self):
        rec = dict.fromkeys(product(TASKS, CONDITIONS), (None, 1, 2))
        rec["F01a", "privileged"] = (3, 1, 2)
        a = report(self.truth, rec)["arms"]["privileged"]
        self.assertIsNone(a["conditional"])
        self.assertEqual(a["counts"]["switch"], {"failed_first": 20})
        self.assertFalse(a["supply"])
        del rec["F01a", "neutral"]
        with self.assertRaisesRegex(ValueError, "incomplete"):
            report(self.truth, rec)

    def test_switch_requires_same_state_and_distinct_valid_paths(self):
        rec = {}
        for t, a in product(TASKS, CONDITIONS):
            x, y = self.truth[t]
            rec[t, a] = (x, x, y if a == "privileged" else x)
        res = report(self.truth, rec)
        self.assertTrue(res["supply_gate"] and res["hint_gate"])
        self.assertEqual(res["arms"]["privileged"]["effect"]["wins"], 20)
        rec["F01a", "privileged"] = (1, 2, 4)
        rec["F01b", "privileged"] = (3, 4, None)
        rec["F02a", "privileged"] = (1, 1, 1)
        a = report(self.truth, rec)["arms"]["privileged"]
        self.assertEqual(a["effect"]["losses"], 2)
        self.assertEqual(
            a["counts"]["switch"],
            {"pair": 17, "same": 1, "infeasible": 1, "unreadable": 1},
        )

    def test_high_overall_pair_count_does_not_replace_matched_effect(self):
        rec = {}
        for t, a in product(TASKS, CONDITIONS):
            x, y = self.truth[t]
            rec[t, a] = (x, y, y)
        res = report(self.truth, rec)
        self.assertFalse(res["supply_gate"] or res["hint_gate"])
        for t, a in rec:
            x, y = self.truth[t]
            rec[t, a] = (x, x, x if t.endswith("c") else y)
        res = report(self.truth, rec)
        self.assertEqual(res["arms"]["privileged"]["switch_pairs"], 16)
        self.assertFalse(res["supply_gate"])
