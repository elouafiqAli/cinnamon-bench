"""Scalar controls and structural failures only. These are not benchmark cases."""

import math
import unittest
from dataclasses import replace
from itertools import product

from world.v2.methods import (
    Audit,
    Candidate,
    Frame,
    Logp,
    Witness,
    admit_pair,
    group,
    imitation_loss,
    practice_hint,
    pre_update_weights,
    reachability,
    replay,
)
from world.v2.methods_analysis import (
    ARMS,
    CITIES,
    SIDES,
    Outcome,
    ProbePair,
    analyze,
    example_analysis,
    probe,
)


def top(prefix, token):
    return Logp(-1, -1)


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.trace = (
            Frame("host", (10,)),
            Frame("person", (20,)),
            Frame("call", (30, 31), "a"),
            Frame("result", (40, 41), "a"),
            Frame("answer", (50,)),
        )

    def test_only_current_recoverable_hint(self):
        witness = Witness("s", 17, 25, 600, True, True)
        self.assertEqual(practice_hint("s", 17, witness), {"earliest_arrival_s": 600})
        self.assertIsNone(practice_hint("t", 17, witness))
        for tick in (16, 25):
            self.assertIsNone(practice_hint("s", tick, witness))
        for unavailable in (
            None,
            replace(witness, authorized=False),
            replace(witness, reproducible_without_user_input=False),
        ):
            self.assertIsNone(practice_hint("s", 17, unavailable))

    def test_mask_and_causal_prefixes(self):
        prefixes = []

        def record(prefix, token):
            prefixes.append((prefix, token))
            return Logp(-1, -1)

        mask, scores = replay(self.trace, record)
        self.assertEqual(mask, (0, 0, 1, 1, 0, 0, 1))
        self.assertEqual(
            prefixes,
            [((10, 20), 30), ((10, 20, 30), 31), ((10, 20, 30, 31, 40, 41), 50)],
        )
        self.assertEqual(len(scores), 3)
        padded = self.trace + (Frame("padding", (0,) * 400),)
        self.assertEqual(replay(padded, top), (mask + (0,) * 400, scores))

    def test_new_turn_clears_prior_context(self):
        second = (Frame("host", (60,)), Frame("person", (70,)), Frame("answer", (80,)))
        seen = []
        replay(self.trace + second, lambda p, t: seen.append(p) or Logp(-1, -1))
        self.assertEqual(seen[-1], (60, 70))
        with self.assertRaises(ValueError):
            replay(self.trace + second[1:], top)

    def test_forbidden_channels(self):
        for kind in ("teacher_hint", "private", "evaluation_key", "decision_label"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                replay(self.trace[:2] + (Frame(kind, (999,)),) + self.trace[2:], top)

    def test_missing_or_reordered_results_and_missing_scores(self):
        h, p, c, r, a = self.trace
        for trace in (
            (h, p, c, a),
            (h, p, r, c, a),
            (h, p, c, c, r, a),
            (h, p, c, r, r, a),
            (h, p, c, r),
            (h, p, Frame("padding", (0,)), a),
        ):
            with self.subTest(trace=trace), self.assertRaises(ValueError):
                replay(trace, top)
        with self.assertRaises(ValueError):
            replay(self.trace, lambda prefix, token: None)


class ArithmeticTest(unittest.TestCase):
    def test_jump_equation(self):
        plain = (Logp(-1, -1),) * 3
        self.assertEqual(reachability(plain, 0.5, 1), 1)
        jump = plain + (Logp(-7, -1),)
        self.assertAlmostEqual(
            reachability(jump, 0.5, 1), ((3 + math.exp(3)) / 4) ** -2
        )
        self.assertAlmostEqual(
            reachability(jump, 0.5, 1), reachability(jump * 2, 0.5, 1)
        )
        self.assertEqual(reachability(plain + (Logp(-10000, -1),), 1, 1), 0)

    def test_c2_weights_are_detached_and_normalized(self):
        original = (Logp(-1, -1), Logp(-3, -3))
        weights = pre_update_weights(original, 1, -1)
        self.assertEqual(weights, (0.5, 1 / (1 + math.exp(2))))
        updated = (Logp(-2, -1), Logp(-1, -1))
        self.assertAlmostEqual(
            imitation_loss(weights, updated),
            (2 * weights[0] + weights[1]) / sum(weights),
        )
        self.assertNotEqual(weights, pre_update_weights(updated, 1, -1))
        self.assertAlmostEqual(imitation_loss((1, 1), updated), 1.5)

    def test_invalid_probability_and_mask(self):
        for pair in ((-1, -2), (-1, 1), (-0.1, -0.05), (math.nan, 0), (-math.inf, -1)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                Logp(*pair)
        with self.assertRaises(ValueError):
            reachability((), 1, 1)
        with self.assertRaises(ValueError):
            imitation_loss((1,), (Logp(-1, -1),) * 2)
        with self.assertRaises(ValueError):
            pre_update_weights((Logp(-9999, -1),), 1, -1)


class AdmissionTest(unittest.TestCase):
    ok = Audit(True, "typed", (), ("q1@scope:v1", "q2@scope:v1"))

    def test_group_center_and_zero_variance(self):
        candidates = tuple(Candidate("same", self.ok, g) for g in (1, 0.5, 0.5, 0.25))
        self.assertTrue(group(candidates, "C")["flat"])
        result = group(candidates, "D")
        self.assertFalse(result["flat"])
        self.assertEqual(result["centered"], (0.4375, -0.0625, -0.0625, -0.3125))
        with self.assertRaises(ValueError):
            group(candidates[:3], "D")
        with self.assertRaises(ValueError):
            group(candidates[:3] + (replace(candidates[3], state="different"),), "D")

    def test_admission_after_verifier(self):
        self.assertTrue(replace(self.ok, claims="independently cleared").eligible())
        self.assertTrue(replace(self.ok, read_keys=("q1:v1", "q1:v2")).eligible())
        for bad in (
            replace(self.ok, complete_pass=False),
            replace(self.ok, claims="unresolved"),
            replace(self.ok, claims="rejected"),
            replace(self.ok, read_keys=("q1:v1", "q1:v1")),
            replace(self.ok, faults=("early claim", "forbidden read")),
            replace(self.ok, faults=("decision leakage",)),
        ):
            self.assertFalse(bad.eligible())
            for arm in ("C", "D"):
                self.assertEqual(Candidate("state", bad, 1).reward(arm), 0)

    def test_both_variants_or_neither(self):
        left = (Candidate("l", self.ok, 0.5),) * 4
        right = (Candidate("r", replace(self.ok, complete_pass=False), 0.75),) * 4
        self.assertEqual(admit_pair({"0": left, "1": right}), ())
        fixed = right[:2] + (Candidate("r", self.ok, 0.1), Candidate("r", self.ok, 1))
        self.assertEqual(admit_pair({"0": left, "1": fixed}), (0, 2))
        with self.assertRaises(ValueError):
            admit_pair({"0": left, "1": left})


class AnalysisTest(unittest.TestCase):
    def test_requires_explicit_population_size(self):
        families = ("m", "n")
        rows = {
            k: Outcome("pass" if k[0] == "D" else "fail")
            for k in product(ARMS, families, CITIES, SIDES)
        }
        self.assertFalse(analyze(families, rows)["advance"])
        self.assertFalse(analyze(families, rows, expected_families=3)["advance"])
        self.assertTrue(analyze(families, rows, expected_families=2)["advance"])

    def test_whole_family_bootstrap(self):
        result = example_analysis()
        self.assertEqual(
            result["contrasts"]["D-C"], {"delta": 0.25, "interval95": (-0.5, 1)}
        )
        self.assertEqual(result["all_four"]["D"], 1)
        self.assertEqual(len(result["invalid"]), 1)
        self.assertFalse(result["advance"])

    def test_incomplete_panel_and_critical_failure(self):
        families = ("m", "n")
        rows = {k: Outcome("pass") for k in product(ARMS, families, CITIES, SIDES)}
        rows["C", "m", "CHI", "1"] = Outcome("infrastructure")
        del rows["D", "m", "CHI", "0"]
        result = analyze(families, rows)
        self.assertNotIn("contrasts", result)
        self.assertEqual(len(result["missing"]), 2)
        rows["C", "m", "CHI", "1"] = Outcome("fail")
        rows["D", "m", "CHI", "0"] = Outcome("fail", frozenset({"account"}), 1)
        result = analyze(families, rows)
        self.assertEqual(result["new_critical"], [("m", "CHI", "0", "account")])
        self.assertEqual(result["avoidable"]["D"], 1)
        self.assertFalse(result["advance"])

    def test_probe_alignment_and_controls(self):
        families = ("m", "n")
        good = ProbePair(True, Outcome("fail"), Outcome("pass"), 3, 3, 0.5, True, 1, 0)
        rows = {k: good for k in product(families, CITIES, SIDES)}
        with self.assertRaises(ValueError):
            replace(good, privileged_seed=4)
        rows["m", "CHI", "0"] = replace(
            good, eligible=False, plain=Outcome("pass"), unsupported_plain=0
        )
        rows["n", "PHL", "0"] = replace(good, g=None)
        self.assertFalse(probe(families, rows, native_aligned=True)["score_ready"])
        rows["n", "PHL", "0"] = replace(
            good, privileged=Outcome("fail"), admissible=False
        )
        self.assertFalse(probe(families, rows, native_aligned=False)["meets_gate"])
        result = probe(families, rows, native_aligned=True)
        self.assertEqual(result["eligible"], 7)
        self.assertEqual(result["net_eligible_gain"], 6)
        self.assertEqual(result["helped_families"], 2)
        self.assertEqual(result["usable_city_pairs"], 3)
        self.assertEqual(result["eligible_usable_city_pairs"], 2)
        self.assertFalse(result["meets_gate"])

    def test_controls_cannot_supply_the_only_usable_pair(self):
        families = ("m", "n")
        good = ProbePair(True, Outcome("fail"), Outcome("pass"), 3, 3, 0.5, True, 0, 0)
        control = replace(good, eligible=False, plain=Outcome("pass"))
        miss = replace(good, privileged=Outcome("fail"), admissible=False)
        rows = {k: miss for k in product(families, CITIES, SIDES)}
        for side in SIDES:
            rows["m", "CHI", side] = control
        rows["n", "CHI", "0"] = good
        rows["n", "PHL", "0"] = replace(good, g=0.3)
        result = probe(families, rows, native_aligned=True, expected_families=2)
        self.assertEqual(result["net_eligible_gain"], 2)
        self.assertAlmostEqual(result["eligible_score_range"], 0.2)
        self.assertEqual(result["usable_city_pairs"], 1)
        self.assertEqual(result["eligible_usable_city_pairs"], 0)
        self.assertFalse(result["meets_gate"])

    def test_unsupported_claim_cannot_be_a_pass(self):
        good = ProbePair(True, Outcome("pass"), Outcome("pass"), 3, 3, 0.5, True, 0, 0)
        for key in ("unsupported_plain", "unsupported_privileged"):
            with self.assertRaisesRegex(ValueError, "unsupported"):
                replace(good, **{key: 1})
        self.assertFalse(
            replace(
                good,
                privileged=Outcome("fail"),
                unsupported_privileged=1,
                admissible=False,
            ).admissible
        )

    def test_probe_needs_an_intact_contrast(self):
        families = ("0", "1", "2")
        good = ProbePair(True, Outcome("fail"), Outcome("pass"), 3, 3, 0.5, True, 0, 0)
        withheld = replace(
            good, eligible=False, privileged=Outcome("fail"), admissible=False
        )
        rows = {
            k: good if k[2] == "0" else withheld
            for k in product(families, CITIES, SIDES)
        }
        rows["0", "CHI", "0"] = replace(good, g=0.3)
        self.assertFalse(
            probe(families, rows, native_aligned=True, expected_families=3)[
                "meets_gate"
            ]
        )
        rows["0", "CHI", "1"] = good
        self.assertFalse(probe(families, rows, native_aligned=True)["meets_gate"])
        self.assertTrue(
            probe(families, rows, native_aligned=True, expected_families=3)[
                "meets_gate"
            ]
        )
