"""Offline controls for the pedagogical reward diagnostics."""

import json
import unittest
from unittest.mock import patch

from world.cannel import signal


class SignalTest(unittest.TestCase):
    def test_evidence_and_dilution(self):
        result = signal.check_signal()
        self.assertTrue(result["passed"])
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        easy, hard, guess, repeat = result["G"]
        self.assertEqual(easy, 1)
        self.assertAlmostEqual(hard, 0.0300220278)
        self.assertEqual(guess, easy)
        self.assertGreater(repeat, hard)
        self.assertEqual(result["R"], [1, 1, 0, 0])
        self.assertEqual(result["R_times_G"], [1, hard, 0, 0])
        self.assertAlmostEqual(sum(result["centered_R_times_G"]), 0)
        self.assertGreater(
            result["loss_held_weights"], result["loss_refreshed_weights"]
        )

    def test_future_result_in_prefix_fails_even_if_scores_match(self):
        replay = signal.replay

        def leak(trace, score):
            return replay(trace, lambda prefix, token: score(prefix + (5,), token))

        with patch.object(signal, "replay", leak):
            result = signal.check_signal()
        self.assertFalse(result["causal_prefixes"])
        self.assertFalse(result["passed"])

    def test_accepting_repeats_breaks_control(self):
        with patch.object(signal.Audit, "eligible", lambda audit: audit.complete_pass):
            self.assertFalse(signal.check_signal()["passed"])
