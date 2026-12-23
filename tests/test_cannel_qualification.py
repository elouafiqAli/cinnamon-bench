"""The contract must fail on a broken World even when the script agrees with it."""

import json
import unittest
from unittest.mock import patch

from world.cannel import qualification as q
from world.v2.methods import Frame, Logp, replay


class QualificationTest(unittest.TestCase):
    def test_complete_design_and_limits(self):
        result = q.measure()
        self.assertTrue(result["bounded_checks_passed"])
        self.assertFalse(result["training_ready"])
        self.assertEqual(result["model_rollouts"], 0)
        self.assertEqual(
            result["best_action_only_out_of_six"],
            {
                "constant": 3,
                "timetable_only": 4,
                "deadline_only": 5,
            },
        )
        self.assertEqual(len(result["rows"]), 9)
        self.assertEqual(len(result["rejections"]), 10)
        self.assertEqual(result, json.loads(q.REPORT.read_bytes()))

    def test_wrong_answer_key_and_missing_cell_cannot_pass(self):
        rows = json.loads(q.CONTRACT.read_text())
        rows[0]["state"] = "informed"
        with patch.object(q, "CONTRACT") as path:
            path.read_bytes.return_value = json.dumps(rows).encode()
            result = q.measure()
            self.assertFalse(result["rows"]["early_run"]["positive"])
            self.assertFalse(result["bounded_checks_passed"])
            path.read_bytes.return_value = json.dumps(rows[1:]).encode()
            with self.assertRaisesRegex(ValueError, "incomplete"):
                q.measure()

    def test_permissive_verifier_and_hint_leak_fail_independently(self):
        assess = q.assess

        def permissive(*args):
            return dict(assess(*args), passed=True)

        with patch.object(q, "assess", permissive):
            self.assertFalse(q.measure()["bounded_checks_passed"])
        with patch.object(q, "practice_hint", return_value={"action": "recommend"}):
            self.assertFalse(q.measure()["bounded_checks_passed"])

    def test_opaque_order_can_act_as_an_answer_key(self):
        a, b = q.world(0), q.world(1)
        normal, changed = q.script(a), q.script(b, reverse=True)
        self.assertTrue(q.assess(b, changed)["passed"])
        self.assertFalse(q.supported_pair((a, b), (normal, changed)))
        # A consistently different order is legitimate.
        self.assertTrue(q.supported_pair((a, b), (q.script(a, reverse=True), changed)))

    def test_cannot_insert_call_before_parallel_results_complete(self):
        start = Frame("host", (1,)), Frame("person", (2,))
        a, b, c = [Frame("call", (3,), link) for link in "abc"]
        x, y, z = [Frame("result", (4,), link) for link in "abc"]
        end = Frame("answer", (5,))

        def score(prefix, token):
            return Logp(-1, -1)

        replay((*start, a, b, y, x, c, z, end), score)
        with self.assertRaisesRegex(ValueError, "partial result"):
            replay((*start, a, b, y, c, x, z, end), score)
