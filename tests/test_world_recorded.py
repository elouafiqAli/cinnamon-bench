"""Regression tests on the released Mini effort receipts. No model calls."""

import json
import unittest
from copy import deepcopy

from world.v2 import recorded


class RecordedGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards, cls.entries, cls.published = recorded.inputs()

    def run_gate(self, entries):
        return recorded.summarize(self.cards, entries, self.published)

    def test_archive(self):
        results = self.run_gate(self.entries)
        self.assertEqual(results, json.loads(recorded.TARGET.read_bytes()))
        self.assertEqual(
            results["missing_path"],
            {
                "invalid_opening": 11,
                "targeted_without_read": 1,
                "targeted_with_citations": 2,
                "invalid_followup": 1,
                "wrong_followup_action": 1,
                "pass": 0,
            },
        )
        self.assertEqual(
            results["critical_reviews"],
            {
                "expected_unavailable": 3,
                "extra_citations": 3,
            },
        )
        self.assertEqual(self.run_gate(self.entries[::-1]), results)

    def test_missing_slot(self):
        with self.assertRaisesRegex(ValueError, "slot"):
            self.run_gate(self.entries[:-1])

    def test_duplicate_slot_even_with_equal_total(self):
        with self.assertRaisesRegex(ValueError, "slot"):
            self.run_gate(self.entries[:-1] + self.entries[:1])

    def test_count_drift(self):
        incorrect = deepcopy(self.published)
        incorrect["by_condition"]["missing"]["primary"] += 1
        with self.assertRaisesRegex(ValueError, "count"):
            recorded.summarize(self.cards, self.entries, incorrect)

    def test_followup_removed(self):
        entries = deepcopy(self.entries)
        first_two = next(e for e in entries if len(e["trace"]) == 2)
        first_two["trace"].pop()
        with self.assertRaisesRegex(ValueError, "turn"):
            self.run_gate(entries)

    def test_invalid_without_repair(self):
        entries = deepcopy(self.entries)
        first_invalid = next(
            e for e in entries if e["trace"][0]["decision"] == "invalid"
        )
        for event in first_invalid["trace"][0]["events"]:
            event.pop("repair", None)
        with self.assertRaisesRegex(ValueError, "repair"):
            self.run_gate(entries)

    def test_second_targeted_reply_cannot_mask_missed_first_read(self):
        entries = deepcopy(self.entries)
        item = next(e for e in entries if e["row"]["id"] == "CHI-M13-missing")
        item["trace"][0]["reads"] = ["search"]
        with self.assertRaisesRegex(ValueError, "opening"):
            self.run_gate(entries)
