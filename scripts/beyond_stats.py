"""Compare five arms from one JSON array of complete, scored runs.

Pass-rate differences favor the first arm when positive. The exact two-sided
sign test and 95% bootstrap interval keep all repeats of each case together.
Holm-adjusted p-values are descriptive and cover only SIMBA and MIPROv2 versus
GEPA. The verifier versus GEPA is exploratory. Comparisons to the Astra-designed
policy are secondary.
"""

import argparse
import json
from pathlib import Path

from cinnamon_bench.cases import unique_fields
from scripts.analyze_gepa import DRAWS, SEED, _compare, _panel, _summary

ARMS = ("B", "G", "S", "M", "V")
CONTRASTS = (
    ("S", "G", "co-primary"),
    ("M", "G", "co-primary"),
    ("V", "G", "exploratory"),
    ("G", "B", "secondary"),
    ("S", "B", "secondary"),
    ("M", "B", "secondary"),
    ("V", "B", "secondary"),
)


def analyze(rows):
    """Return aggregate results for a balanced panel with one group per case."""
    panel, cases, repeats = _panel(rows, ARMS)
    if len({row["group"] for row in rows}) != cases:
        raise ValueError("Each case needs its own group")
    if {row["repeat"] for row in rows} != set(range(repeats)):
        raise ValueError("Expected consecutive repeats starting at zero")
    for i, row in enumerate(rows, 1):
        if row["calls"] < row["turns"]:
            raise ValueError(f"Missing call for a turn in row {i}")
        # The host counts only clean turns toward turn_passes.
        if row["turn_passes"] == row["turns"] and (
            not row["passed"] or row["critical"]
        ):
            raise ValueError(f"Inconsistent clean pass in row {i}")

    comparisons = {
        f"{arm}_vs_{baseline}": {
            "role": role,
            "primary": role == "co-primary",
            **_compare(panel[arm], panel[baseline]),
        }
        for arm, baseline, role in CONTRASTS
    }
    primary = [c for c in comparisons.values() if c["primary"]]
    primary.sort(key=lambda c: c["sign_test"]["p_two_sided"])
    adjusted = 0.0
    for rank, comparison in enumerate(primary):
        p = comparison["sign_test"]["p_two_sided"]
        adjusted = max(adjusted, min(1.0, (len(primary) - rank) * p))
        comparison["p_holm"] = adjusted

    return {
        "cases": cases,
        "groups": cases,
        "repeats": repeats,
        "pairs": cases * repeats,
        "bootstrap_draws": DRAWS,
        "bootstrap_seed": SEED,
        "arms": {arm: _summary(runs, repeats) for arm, runs in panel.items()},
        "comparisons": comparisons,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", metavar="FILE", type=Path)
    args = parser.parse_args()
    try:
        rows = json.loads(args.file.read_bytes(), object_pairs_hook=unique_fields)
        report = analyze(rows)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
