"""Compare four complete GEPA arms from a JSON array of scored task runs.

Each case has the same repeats in all arms. A critical flag vetoes a task pass.
Task pass rates and paired changes are fractions over case/repeat pairs. New
and resolved critical flags count changes on those same pairs. Positive pass
changes favor the named arm over B. C vs B is the primary comparison.

The bootstrap resamples whole groups for a 95% percentile interval on the
paired change. The exact sign test counts each group's net direction once
and returns p = 1 when every group ties. Secondary p-values are unadjusted.
"""

import argparse
import json
from collections import Counter, defaultdict
from math import ceil, comb
from pathlib import Path
from random import Random
from statistics import median

ARMS = ("A", "B", "C", "D")
DRAWS = 4_000
SEED = 12


def _panel(rows, arms=ARMS):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON array")
    panel = {arm: {} for arm in arms}
    cases = {}
    repeats = set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.get("arm") not in arms:
            raise ValueError(f"Invalid arm in row {i}")
        for key in ("case_id", "group"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Invalid {key} in row {i}")
        for key in ("passed", "critical"):
            if type(row.get(key)) is not bool:
                raise ValueError(f"Invalid {key} in row {i}")
        for key in (
            "repeat",
            "turns",
            "turn_passes",
            "cost_nano",
            "calls",
            "elapsed_ms",
        ):
            if type(row.get(key)) is not int or row[key] < 0:
                raise ValueError(f"Invalid {key} in row {i}")
        if not row["turns"] or row["turn_passes"] > row["turns"]:
            raise ValueError(f"Invalid turn counts in row {i}")
        if row["passed"] and row["turn_passes"] != row["turns"]:
            raise ValueError(f"Inconsistent pass flag in row {i}")
        case, repeat = row["case_id"], row["repeat"]
        arm = panel[row["arm"]]
        if (case, repeat) in arm:
            raise ValueError(f"Duplicate arm, case and repeat in row {i}")
        metadata = row["group"], row["turns"]
        if cases.setdefault(case, metadata) != metadata:
            raise ValueError(f"Inconsistent group or turns in row {i}")
        arm[case, repeat] = row
        repeats.add(repeat)

    # All arm keys are subsets of cases × repeats, with duplicates excluded.
    if any(len(arm) != len(cases) * len(repeats) for arm in panel.values()):
        raise ValueError("Incomplete panel. Every case and repeat needs all arms")
    return panel, len(cases), len(repeats)


def _passed(row):
    return row["passed"] and not row["critical"]


def _summary(arm, repeats):
    wins = Counter(case for (case, _), row in arm.items() if _passed(row))
    passed = sum(wins.values())
    turns = sum(row["turns"] for row in arm.values())
    turn_passes = sum(row["turn_passes"] for row in arm.values())
    cost = sum(row["cost_nano"] for row in arm.values())
    return {
        "passed": passed,
        "pass_rate": passed / len(arm),
        "cases_passed_all_repeats": sum(n == repeats for n in wins.values()),
        "cases_with_mixed_results": sum(n < repeats for n in wins.values()),
        "critical": sum(row["critical"] for row in arm.values()),
        "turns": turns,
        "turn_passes": turn_passes,
        "turn_pass_rate": turn_passes / turns,
        "cost_nano": cost,
        "mean_cost_nano": cost / len(arm),
        "calls": sum(row["calls"] for row in arm.values()),
        "median_elapsed_ms": median(row["elapsed_ms"] for row in arm.values()),
    }


def _sign_test(blocks):
    """Exact two-sided binomial test on signs of group nets, excluding ties."""
    positive = sum(net > 0 for net, _ in blocks)
    negative = sum(net < 0 for net, _ in blocks)
    n = positive + negative
    tail = sum(comb(n, i) for i in range(min(positive, negative) + 1))
    return {
        "positive": positive,
        "negative": negative,
        "tied": len(blocks) - n,
        "p_two_sided": min(1.0, 2 * tail / 2**n),
    }


def _interval(blocks):
    """Sample groups intact, preserving the weight of every case/repeat pair."""
    if len(blocks) < 2:
        return None, "Only one independent group"
    rng = Random(SEED)
    samples = []
    for _ in range(DRAWS):
        draw = rng.choices(blocks, k=len(blocks))
        samples.append(sum(net for net, _ in draw) / sum(n for _, n in draw))
    samples.sort()
    bounds = [samples[ceil(p * DRAWS) - 1] for p in (0.025, 0.975)]
    if bounds[0] == bounds[1]:
        return None, "Bootstrap percentiles coincide"
    # Even unanimous signs give a two-sided p >= 0.0625 below six groups.
    if len(blocks) < 6:
        return bounds, "Descriptive only. Fewer than six independent groups"
    return bounds, None


def _compare(arm, baseline):
    changes = defaultdict(list)
    gained = lost = new_critical = resolved_critical = 0
    for key, row in arm.items():
        base = baseline[key]
        delta = _passed(row) - _passed(base)
        changes[row["group"]].append(delta)
        gained += delta > 0
        lost += delta < 0
        new_critical += row["critical"] and not base["critical"]
        resolved_critical += base["critical"] and not row["critical"]
    blocks = [(sum(xs), len(xs)) for _, xs in sorted(changes.items())]
    interval, note = _interval(blocks)
    return {
        "gained": gained,
        "lost": lost,
        "tied": len(arm) - gained - lost,
        "net": gained - lost,
        "delta": (gained - lost) / len(arm),
        "ci95": interval,
        "ci95_note": note,
        "sign_test": _sign_test(blocks),
        "new_critical": new_critical,
        "resolved_critical": resolved_critical,
    }


def analyze(rows):
    """Return aggregate measurements only, without case IDs or model output."""
    panel, cases, repeats = _panel(rows)
    return {
        "cases": cases,
        "groups": len({row["group"] for row in rows}),
        "repeats": repeats,
        "pairs": cases * repeats,
        "bootstrap_draws": DRAWS,
        "bootstrap_seed": SEED,
        "arms": {key: _summary(arm, repeats) for key, arm in panel.items()},
        "comparisons": {
            f"{key}_vs_B": {
                "primary": key == "C",
                **_compare(panel[key], panel["B"]),
            }
            for key in ("C", "D", "A")
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", metavar="FILE", type=Path)
    args = parser.parse_args()
    try:
        report = analyze(json.loads(args.file.read_bytes()))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
