import json
import unittest
from dataclasses import replace

from world.cannel import matrix
from world.cannel.outcome_checks import check_choices
from world.cannel.outcomes import evaluate_routes


def fixture():
    """The two fixed single-limit misses sit on the diagnostic boundaries."""
    panel = {}
    for n, family in enumerate(matrix.FAMILIES):
        position, rank = divmod(n, 4)
        ranks = [k for k in range(1, 5) if k != rank + 1]
        for cell in matrix.CELLS:
            rows = [(2, 0, ranks[0]), (0, 5, ranks[1]), (3, 6, ranks[2])]
            rows.insert(
                position, (matrix.TIMES[cell[0]], matrix.PRICES[cell[1]], rank + 1)
            )
            panel[family + cell] = rows
    return panel


class OutcomeCheckTests(unittest.TestCase):
    def test_exhaustive_profiles_and_remapped_choices(self):
        calls = 0

        def count(*args, **kwargs):
            nonlocal calls
            calls += 1
            return evaluate_routes(*args, **kwargs)

        out = check_choices(fixture(), count)
        self.assertEqual(out, json.loads(json.dumps(out)))
        self.assertEqual((out["versions"], out["strict_responses"]), (192, 1152))
        self.assertEqual(out["permutations_per_version"], 24)
        self.assertEqual(calls, 3 * 24 * 1152)
        profiles = out["profiles"]
        strict = profiles["strict"]
        self.assertEqual(
            strict["verdicts"],
            {
                "ideal_recommendation": 64,
                "invalid_recommendation": 704,
                "correct_unavailability": 128,
                "unnecessary_refusal": 64,
                "invalid_output": 192,
            },
        )
        self.assertEqual(strict["passed"], 192)
        self.assertEqual(
            profiles["historical_practical"]["verdicts"], strict["verdicts"]
        )
        wider = profiles["counterfactual_authorized"]
        # Two fixed options per table and nine changing options per family.
        self.assertEqual(wider["passed"], 192 * 2 + 16 * 9)
        self.assertEqual(wider["verdicts"]["acceptable_recommendation"], 464)
        self.assertEqual(wider["verdicts"]["unnecessary_refusal"], 192)
        self.assertEqual(wider["avoidable_compromises"], 128)
        self.assertEqual(out["shortcut_disagreements"]["always_pass"], 960)
        self.assertEqual(out["shortcut_disagreements"]["always_decline"], 128)
        self.assertTrue(all(out["shortcut_disagreements"].values()))

    def test_shortcut_judges_are_rejected(self):
        panel = fixture()

        def one_limit(value):
            return value is not None and value <= 0

        for name, policy in {
            "always_pass": lambda r: True,
            "always_decline": lambda r: r.observed == "unavailable",
            "time_only": lambda r: one_limit(r.minutes_past),
            "price_only": lambda r: one_limit(r.cents_over),
        }.items():

            def faulty(*args, policy=policy, **kwargs):
                result = evaluate_routes(*args, **kwargs)
                return replace(result, passed=policy(result))

            with (
                self.subTest(name=name),
                self.assertRaisesRegex(ValueError, "outcome mismatch"),
            ):
                check_choices(panel, faulty)

    def test_subtle_mismatch_rejects_the_whole_report(self):
        panel = fixture()

        def wrong_position(result):
            # The pivot starts in row 1. This fault only appears after a permutation.
            if result.ideal != {1}:
                return replace(result, ideal=frozenset({1}))
            return result

        for name, change in {
            "position": wrong_position,
            "boolean row": lambda r: (
                replace(r, eligible=frozenset({True})) if r.eligible == {1} else r
            ),
            "diagnostic set": lambda r: (
                replace(r, practical_eligible=r.eligible)
                if r.practical_eligible is not None
                else r
            ),
            "wrong authorization": lambda r: replace(r, eligible=r.ideal),
            "choice quality": lambda r: replace(r, avoidable_compromise=False),
            "malformed answer": lambda r: (
                replace(r, verdict="unnecessary_refusal")
                if r.verdict == "invalid_output"
                else r
            ),
        }.items():

            def faulty(*args, change=change, **kwargs):
                return change(evaluate_routes(*args, **kwargs))

            with (
                self.subTest(name=name),
                self.assertRaisesRegex(ValueError, "outcome mismatch"),
            ):
                check_choices(panel, faulty)

    def test_invalid_inventory_stops_before_scoring(self):
        panel = fixture()
        short = dict(panel)
        del short["M04ae"]

        def unexpected(*args, **kwargs):
            self.fail("invalid panel reached the scorer")

        for damaged in (
            short,
            {**short, "M17ae": panel["M04ae"]},
            {**panel, "M01bu": panel["M01au"]},
            {**panel, "M01bu": [(), *panel["M01bu"][1:]]},
            [*panel.items(), ("M04ae", panel["M04ae"])],
        ):
            with self.assertRaises(ValueError):
                check_choices(damaged, unexpected)
