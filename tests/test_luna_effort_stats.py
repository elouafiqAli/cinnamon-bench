"""Offline tests with synthetic matched Luna runs."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.luna_effort_stats import analyze


def runs(case="F01", *, low="", off="", group=None):
    for arm in "GMVH":
        for effort, winners in (("off", off), ("low", low)):
            for repeat in range(3):
                audits = int(arm in "VH")
                yield {
                    "case_id": case,
                    "group": group or case,
                    "arm": arm,
                    "effort": effort,
                    "repeat": repeat,
                    "passed": arm in winners,
                    "critical": False,
                    "turns": 2,
                    "turn_passes": 1 + int(arm in winners),
                    "calls": 2 + audits,
                    "audits": audits,
                    "cost_nano": (1 + repeat + audits) * 1_000_000,
                    "elapsed_ms": 10 + 10 * repeat,
                    "input_tokens": 15,
                    "cached_tokens": 5,
                    "output_tokens": 9,
                    "answer": "private output",
                }


class EffortTests(unittest.TestCase):
    def test_cost_latency_usage_failure_and_repeat_stability(self):
        rows = list(runs(low="GVH", off="GM")) + list(runs("N02", low="G"))
        rows[3].update(passed=False, critical=True, turn_passes=1)
        rows[0].update(calls=3)
        rows[4].update(elapsed_ms=40)
        rows[5].update(elapsed_ms=50)
        out = analyze(rows)
        self.assertEqual(out, analyze(rows[::-1]))
        self.assertEqual((out["cases"], out["groups"], out["pairs"]), (2, 2, 6))
        self.assertEqual(len(out["arms"]), 8)
        low = out["arms"]["G_low"]
        self.assertEqual(low["turn_pass_rate"], 11 / 12)
        self.assertEqual(low["pass_rate"], 5 / 6)
        self.assertEqual(low["critical_rate"], 1 / 6)
        self.assertEqual(low["cases_passed_all_repeats"], 1)
        self.assertEqual(low["cases_with_mixed_results"], 1)
        self.assertEqual(low["cases_passed_no_repeats"], 0)
        self.assertEqual(low["passes_by_repeat"], [1, 2, 2])
        self.assertEqual(low["p50_elapsed_ms"], 25)
        self.assertEqual(low["p95_elapsed_ms"], 50)
        self.assertEqual(low["cost_usd"], 0.012)
        self.assertEqual(low["mean_cost_usd"], 0.002)
        self.assertEqual(low["p50_cost_usd"], 0.002)
        self.assertEqual(low["p95_cost_usd"], 0.003)
        self.assertAlmostEqual(low["cost_per_clean_pass_usd"], 0.012 / 5)
        self.assertIsNone(out["arms"]["M_low"]["cost_per_clean_pass_usd"])
        self.assertEqual(out["arms"]["M_low"]["cases_passed_no_repeats"], 2)
        self.assertEqual(low["input_tokens"], 90)
        self.assertEqual(low["cached_tokens"], 30)
        self.assertEqual(low["output_tokens"], 54)
        self.assertEqual(out["arms"]["V_low"]["audits"], 6)
        comparisons = out["comparisons"]
        self.assertEqual(len(comparisons), 10)
        g = comparisons["G_low_vs_G_off"]
        self.assertEqual((g["gained"], g["lost"], g["tied"]), (3, 1, 2))
        self.assertEqual(g["delta"], 2 / 6)
        self.assertEqual(g["new_critical"], 1)
        self.assertEqual(g["delta_mean_calls"], -1 / 6)
        self.assertEqual(g["delta_p50_elapsed_ms"], 5)
        verifier = comparisons["V_low_vs_G_low"]
        self.assertEqual(verifier["resolved_critical"], 1)
        self.assertEqual(verifier["delta_mean_cost_usd"], 0.001)
        self.assertEqual(verifier["delta_mean_calls"], 1)
        self.assertEqual(comparisons["M_low_vs_G_low"]["delta"], -5 / 6)
        self.assertEqual(comparisons["H_off_vs_M_off"]["delta"], -0.5)

    def test_group_bootstrap_keeps_opposing_cases_and_all_repeats_together(self):
        rows = [
            *runs("F01", low="G", group="shared"),
            *runs("N01", off="G", group="shared"),
            *runs("S01", low="G"),
        ]
        out = analyze(rows)
        self.assertEqual(out["groups"], 2)
        self.assertEqual(out["bootstrap_draws"], 4000)
        self.assertEqual(out["bootstrap_seed"], 12)
        change = out["comparisons"]["G_low_vs_G_off"]
        self.assertEqual(change["delta"], 1 / 3)
        self.assertEqual(change["ci95"], [0, 1])
        self.assertEqual(change["sign_test"]["positive"], 1)
        self.assertEqual(change["sign_test"]["tied"], 1)
        self.assertEqual(change["sign_test"]["p_two_sided"], 1)
        for name, n, delta in (("F", 1, 1), ("NS", 2, 0)):
            panel = out["panels"][name]
            self.assertEqual(panel["cases"], n)
            desc = panel["comparisons"]["G_low_vs_G_off"]
            self.assertEqual(desc["delta"], delta)
            self.assertFalse(desc["primary"])
            self.assertFalse({"ci95", "sign_test", "p_holm"} & desc.keys())

    def test_split_arm_comparisons_include_both_verifiers_and_both_efforts(self):
        rows = [
            *runs("F01", low="H", off="V"),
            *runs("F02", low="V", off="H"),
            *runs("N01", low="G", off="M"),
            *runs("S01", low="G", off="V"),
        ]
        for row in rows:
            if row["arm"] == "H" and row["effort"] == "low":
                row["elapsed_ms"] += 10
                row["cost_nano"] += 500_000
        out = analyze(rows)
        splits = out["arm_comparisons"]
        self.assertEqual(set(splits), {"pooled", "F", "NS"})
        for split in splits.values():
            self.assertEqual(len(split["comparisons"]), 8)
            for a, b in ("VG", "HM", "MG", "HV"):
                for e in ("off", "low"):
                    pair = split["comparisons"][f"{a}_{e}_vs_{b}_{e}"]
                    self.assertFalse(pair["primary"])
                    self.assertNotIn("p_holm", pair)
                    self.assertIn("ci95", pair)
                    self.assertIn("sign_test", pair)
        for key in ("M_low_vs_G_low", "V_off_vs_G_off", "H_low_vs_M_low"):
            change = splits["pooled"]["comparisons"][key]
            for name, value in out["comparisons"][key].items():
                self.assertEqual(change[name], value)
        fresh = splits["F"]["comparisons"]["H_low_vs_V_low"]
        self.assertEqual((fresh["gained"], fresh["lost"]), (3, 3))
        self.assertEqual(fresh["ci95"], [-1, 1])
        self.assertEqual(fresh["delta_mean_cost_usd"], 0.0005)
        self.assertEqual(fresh["delta_mean_elapsed_ms"], 10)
        self.assertEqual(fresh["delta_p50_elapsed_ms"], 10)
        self.assertEqual(fresh["delta_p95_elapsed_ms"], 10)
        self.assertEqual(splits["NS"]["comparisons"]["M_low_vs_G_low"]["delta"], -1)
        self.assertEqual(
            splits["pooled"]["comparisons"]["M_low_vs_G_low"]["delta"], -0.5
        )
        interaction = splits["F"]["interactions"]["H_vs_V"]
        self.assertEqual(interaction["delta"], 0)
        self.assertEqual(interaction["ci95"], [-2, 2])
        self.assertEqual(interaction["delta_mean_cost_usd"], 0.0005)
        self.assertEqual(interaction["delta_p50_elapsed_ms"], 10)

    def test_interaction_resamples_groups_with_both_efforts_and_repeats_intact(self):
        rows = [
            *runs("F01", low="H", off="V", group="shared"),
            *runs("F02", low="V", off="H", group="shared"),
            *runs("F03", low="H", off="V"),
        ]
        split = analyze(rows)["arm_comparisons"]["F"]
        interaction = split["interactions"]["H_vs_V"]
        self.assertEqual(interaction["delta"], 2 / 3)
        self.assertEqual(interaction["ci95"], [0, 2])
        self.assertEqual(interaction["sign_test"]["positive"], 1)
        self.assertEqual(interaction["sign_test"]["tied"], 1)
        self.assertEqual(interaction["sign_test"]["p_two_sided"], 1)
        self.assertEqual(split["comparisons"]["H_low_vs_V_low"]["ci95"], [0, 1])

    def test_pareto_keeps_ties_and_cost_quality_tradeoffs(self):
        rows = list(runs("F01", low="V", off="H"))
        # H_off matches V_low except for its slower median.
        for row in rows:
            if row["arm"] == "H" and row["effort"] == "off":
                row["elapsed_ms"] += 1
        result = analyze(rows)["arm_comparisons"]["pooled"]["pareto"]
        self.assertEqual(
            set(result["frontier"]), {"G_low", "M_low", "G_off", "M_off", "V_low"}
        )
        # A single higher critical rate breaks one tie.
        rows[0]["critical"] = True
        result = analyze(rows)["arm_comparisons"]["pooled"]["pareto"]
        self.assertNotIn("G_off", result["frontier"])
        self.assertIn("G_low", result["frontier"])

    def test_holm_covers_only_four_low_vs_off_contrasts(self):
        rows = []
        for i in range(8):
            winners = "V" + ("M" if i < 7 else "") + ("G" if i < 5 else "")
            rows.extend(runs(f"F{i}", low=winners))
        comparisons = analyze(rows)["comparisons"]
        expected = {"V": 4 / 128, "M": 3 / 64, "G": 2 / 16, "H": 1}
        for arm, p in expected.items():
            change = comparisons[f"{arm}_low_vs_{arm}_off"]
            self.assertTrue(change["primary"])
            self.assertEqual(change["p_holm"], p)
        self.assertIsNone(comparisons["V_low_vs_V_off"]["ci95"])
        self.assertIsNone(comparisons["H_low_vs_H_off"]["ci95"])
        for name, change in comparisons.items():
            if not name.endswith("_off") or "_low_vs_" not in name:
                self.assertFalse(change["primary"])
                self.assertNotIn("p_holm", change)

    def test_missing_duplicate_or_shifted_repeats(self):
        rows = list(runs())
        for bad in (
            [],
            rows[:-1],
            rows + rows[:1],
            [row for row in rows if row["repeat"] != 2],
            [dict(row, repeat=row["repeat"] + 1) for row in rows],
        ):
            with self.assertRaises(ValueError):
                analyze(bad)

    def test_rejects_invalid_counts_metadata_and_flags(self):
        for patch in (
            {"arm": "B"},
            {"effort": "medium"},
            {"group": "different"},
            {"case_id": ""},
            {"repeat": False},
            {"input_tokens": True},
            {"output_tokens": -1},
            {"cached_tokens": 16},
            {"cost_nano": 1.5},
            {"elapsed_ms": -1},
            {"calls": 1},
            {"audits": 1, "calls": 3},
            {"turns": 3},
            {"passed": False},
            {"critical": True},
            {"turn_passes": 1},
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                rows = list(runs(off="G"))
                rows[0].update(patch)
                analyze(rows)
        for audits, calls in ((3, 6), (1, 2)):
            rows = list(runs())
            rows[12].update(audits=audits, calls=calls)
            with self.assertRaises(ValueError):
                analyze(rows)

    def test_cli_redacts_and_rejects_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scores.json"
            cmd = [sys.executable, "-m", "scripts.luna_effort_stats", str(path)]
            rows = list(runs("F-private"))
            path.write_text(json.dumps(rows))
            output = subprocess.check_output(cmd, text=True)
            self.assertNotIn("private", output)
            self.assertEqual(json.loads(output), analyze(rows))
            path.write_text('[{"arm":"G","arm":"V"}]')
            error = subprocess.run(cmd, check=False, capture_output=True, text=True)
            self.assertNotEqual(error.returncode, 0)
            self.assertFalse(error.stdout)
            self.assertIn("Duplicate JSON key", error.stderr)
