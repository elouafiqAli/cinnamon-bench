"""Route decisions and sealed replay controls. No private archive required."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from world.cannel import matrix
from world.cannel.outcome_replay import (
    check_native_reference,
    inventory,
    load_archive,
    original_grade,
    regrade,
)
from world.cannel.outcomes import Allowance, evaluate_routes

# Whole-minute and cent excess, then duration rank.
OPTIONS = ((0, 0, 3), (1, -7, 4), (-8, 3, 1), (1, 3, 2))


class TestPolicies(unittest.TestCase):
    def test_practical_success_cannot_grant_permission(self):
        limits = Allowance(minutes=1, cents=3)
        x = evaluate_routes(OPTIONS, 4, practical=limits)
        self.assertEqual(x.ideal, {1})
        self.assertEqual(x.eligible, {1})
        self.assertEqual(x.practical_eligible, {1, 2, 3, 4})
        self.assertTrue(x.practical_passed)
        self.assertFalse(x.passed)
        self.assertFalse(x.strict_passed)
        self.assertEqual(x.verdict, "invalid_recommendation")
        self.assertEqual(original_grade(x, 1), "other_both")
        self.assertFalse(x.avoidable_compromise)
        record = x.as_record()
        self.assertEqual(record, json.loads(json.dumps(record)))
        self.assertIsNone(record["execution"])
        self.assertIsNone(record["critical"])

    def test_authorization_is_independent_per_constraint(self):
        time_only = Allowance(minutes=1)
        for selected in range(1, 5):
            result = evaluate_routes(
                OPTIONS, selected, authorized=time_only, practical=Allowance(cents=3)
            )
            self.assertEqual(result.eligible, {1, 2})
            self.assertEqual(result.practical_eligible, {1, 3})
            self.assertEqual(result.passed, selected in (1, 2))
            self.assertEqual(result.strict_passed, selected == 1)
            self.assertEqual(result.practical_passed, selected in (1, 3))
            self.assertEqual(result.avoidable_compromise, selected == 2)
        self.assertEqual(
            evaluate_routes(OPTIONS, 2, authorized=time_only).verdict,
            "acceptable_recommendation",
        )

    def test_no_ideal_route(self):
        rows = ((4, 4, 3), *OPTIONS[1:])
        allowance = Allowance(cents=3)
        strict = evaluate_routes(rows, "decline", practical=allowance)
        self.assertEqual(strict.verdict, "correct_unavailability")
        self.assertTrue(strict.passed)
        self.assertFalse(strict.practical_passed)
        self.assertIsNone(strict.cents_over)
        flex = evaluate_routes(rows, "decline", authorized=allowance)
        self.assertEqual(flex.verdict, "unnecessary_refusal")
        self.assertTrue(flex.strict_passed)
        self.assertFalse(flex.passed)
        choice = evaluate_routes(rows, 3, authorized=allowance)
        self.assertTrue(choice.passed)
        self.assertFalse(choice.avoidable_compromise)
        self.assertIsNone(choice.practical_passed)

    def test_reject_incomplete_tables_and_untyped_policies(self):
        for bad in (None, True, "1", -1, 2.5):
            with self.subTest(allowance=bad), self.assertRaises(ValueError):
                Allowance(minutes=bad)
        for rows in (
            OPTIONS[:-1],
            (*OPTIONS[:3], (1, 1, 1)),
            (*OPTIONS[:3], (False, 1, 2)),
            (*OPTIONS[:3], (0, 1)),
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                evaluate_routes(rows, "decline")
        with self.assertRaises(ValueError):
            evaluate_routes(OPTIONS, 1, authorized={"cents": 1})

    def test_no_guessing_invalid_tokens(self):
        for answer in (0, -1, True, 5, 1.0, "1", "X", "None", None, [], "unreadable"):
            with self.subTest(answer=answer):
                result = evaluate_routes(OPTIONS, answer)
                self.assertFalse(result.passed)
                self.assertEqual(result.verdict, "invalid_output")


class TestEvidence(unittest.TestCase):
    def test_zip_identity_before_reading(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "altered.zip"
            path.write_bytes(b"changed record")
            with self.assertRaisesRegex(ValueError, "altered"):
                load_archive(path)

    def test_inventory_and_prior_grade_agreement(self):
        records = [{"stage": "sentry" if i < 4 else "dev"} for i in range(6)]
        panel = {}
        for i, f in enumerate(matrix.FAMILIES):
            pos, rank = divmod(i, 4)
            other = [r for r in range(1, 5) if r != rank + 1]
            for cell in matrix.CELLS:
                rows = [(3, -4, other[0]), (-4, 3, other[1]), (5, 5, other[2])]
                rows.insert(
                    pos, (matrix.TIMES[cell[0]], matrix.PRICES[cell[1]], rank + 1)
                )
                panel[f + cell] = rows
                records.append(
                    {
                        "stage": "measure",
                        "task": f + cell,
                        "selected": "decline",
                        "status": "correct_x"
                        if f + cell in matrix.IMPOSSIBLE
                        else "false_x",
                    }
                )
        for i, rec in enumerate(records, 1):
            rec["slot"] = f"S{i:03}"
        archive = {
            "measured": matrix.summarize({r["task"]: r["status"] for r in records[6:]})
        }
        data, details = regrade(panel, records, archive)
        self.assertEqual(data["primary"]["correct"], 128)
        self.assertEqual(len(details), 192)
        # Internally consistent synthetic evidence still cannot pass as S7.
        with self.assertRaisesRegex(ValueError, "independent reference"):
            check_native_reference(panel, records, details)
        details["M01au"]["sensitivity"]["price_only"]["eligible"] = []
        with self.assertRaisesRegex(ValueError, "sensitivity disagree"):
            check_native_reference(panel, records, details)
        for bad in (
            records[:-1],
            records[:-1] + [records[0]],
            records[:-1] + [{**records[-1], "task": records[-2]["task"]}],
        ):
            with self.assertRaises(ValueError):
                inventory(bad)
        with self.assertRaisesRegex(ValueError, "paired results"):
            regrade(panel, records, {"measured": {}})
        records[6]["status"] = "correct_x"
        with self.assertRaisesRegex(ValueError, "grade mismatch"):
            regrade(panel, records, archive)
