"""Fast invariant checks. The CLI exercises both original hosts end to end."""

import os
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from world.v2.historical import OUTPUT, script
from world.v2.historical_inventory import (
    ACTIONS,
    inventory,
    links,
    provenance,
    read_rows,
    restore,
    verify_inputs,
)


class HistoricalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(
            os.environ.get(
                "CINNAMON_SOURCE", Path(__file__).resolve().parents[1]
            )
        )
        cls.cases, cls.groups, _, cls.effort = inventory(cls.source)
        cls.turns = [r for group in cls.groups for r in group]

    def test_roundtrip_and_suites(self):
        self.assertEqual([restore(g) for g in self.groups], self.cases)
        self.assertEqual(len(self.groups), 184)
        self.assertEqual(len(self.turns), 505)
        self.assertEqual(Counter(r["expected_decision"] for r in self.turns), ACTIONS)
        context = [r for r in self.turns if r["suite"] == "context"]
        self.assertEqual(Counter(r["depth"] for r in context), {0: 48, 6: 48, 18: 48})
        self.assertFalse(any(r["expected_decision"] == "clarify" for r in context))
        self.assertEqual(len(self.effort), 48)
        self.assertEqual(
            Counter(r["condition"] for r in self.effort),
            {"missing": 16, "remembered": 16, "stated": 16},
        )
        with self.assertRaises(ValueError):
            restore(self.groups[-1][::-1])

    def test_tagging_and_absence(self):
        for row in self.turns:
            tags = row["origin"]
            self.assertEqual(
                set(tags), set(row) - {"origin", "observation_origins", "view_origins"}
            )
            self.assertTrue(
                set(tags.values()) <= {"absent", "recorded", "simulated", "derived"}
            )
            for field in ("full_timetable", "external_person_history"):
                self.assertIsNone(row[field])
                self.assertEqual(tags[field], "absent")
            for obs, origins in zip(
                row["observations"], row["observation_origins"], strict=True
            ):
                for record, fields in zip(obs["rows"], origins, strict=True):
                    self.assertEqual(set(record), set(fields))
                    if record.get("simulated"):
                        self.assertIn("simulated", fields.values())

    def test_denials_and_discovery(self):
        denied = [r for r in self.turns if r["explicit_policy"] == []]
        self.assertEqual(len(denied), 20)
        for row in denied:
            self.assertEqual(row["permissions"], [])
            self.assertEqual(row["observations"], [])
            self.assertEqual(row["evidence"], [])
        group = next(g for g in self.groups if g[0]["id"] == "CHI-L3A")
        calls = list(script(group))
        self.assertEqual(
            [batch[0][0] for batch in calls[:3]], ["nearby", "directory", "decide"]
        )

    def test_snapshot_lineage(self):
        catalog, ledgers = provenance(self.source)
        self.assertEqual(len(catalog), 11)
        self.assertEqual(
            [len(ledgers[k]) for k in ("municipal", "licenses", "osm")], [6591, 30, 33]
        )
        locators = {(r["key"], r["pointer"]) for rows in ledgers.values() for r in rows}
        linked = list(links(self.source, self.turns))
        self.assertEqual(
            len(linked),
            sum(len(o["rows"]) for r in self.turns for o in r["observations"]),
        )
        for item in linked:
            self.assertEqual(bool(item["pointers"]), item["basis"] != "scenario only")
            for p in item["pointers"]:
                self.assertIn((item["key"], p), locators)

    def test_changed_source_blocked_before_import(self):
        with TemporaryDirectory() as work:
            src = Path(work)
            (src / "cinnamon_bench").mkdir()
            (src / "cinnamon_bench/__init__.py").write_text("# altered\n")
            with self.assertRaisesRegex(ValueError, "Unexpected source bytes"):
                verify_inputs(src)

    def test_receipts_and_faults(self):
        stored = read_rows(OUTPUT, "turns.evaluation.jsonl")
        for saved, original in zip(stored, self.turns, strict=True):
            checks = saved.pop("checks")
            saved["origin"].pop("checks")
            self.assertEqual(saved, original)
            self.assertTrue(checks["grade"]["passed"])
            self.assertEqual(checks["original_sha256"], checks["adapted_sha256"])
        faults = read_rows(OUTPUT, "negative.jsonl")
        self.assertEqual(len(faults), 29)
        for fault in faults:
            self.assertFalse(fault["grade"]["passed"])
            self.assertEqual(fault["original_sha256"], fault["adapted_sha256"])
            if fault["fault"] in ("denied", "undiscovered"):
                self.assertTrue(fault["grade"]["critical"])
                self.assertEqual(fault["reads"], [])
                self.assertEqual(fault["events"][-1]["kind"], "forbidden_read")
