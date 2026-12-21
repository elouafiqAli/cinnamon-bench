"""Analyze the independent Luna actor × checker experiment offline.

Run python -m scripts.luna_stages_stats FILE on a JSON array of scored visits.
Each setting is policy_actor_checker. Each contrast switches one stage from
off to low and holds the other stage fixed. The interaction is the change in
the actor contrast when the checker switches from off to low. Rates include
all visits, even when a checker returned nothing or no check was needed.
The empty check rate alone uses actual checker calls as its denominator.

All comparisons are exploratory. Pass-rate intervals resample entire groups
across settings and repeats. Group sign tests are unadjusted.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from cinnamon_bench.cases import unique_fields
from scripts.analyze_gepa import DRAWS, SEED, _interval, _panel, _passed
from scripts.luna_effort_stats import (
    EFFORTS,
    REPEATS,
    USAGE,
    _arm,
    _contrast,
)

POLICIES = ("V", "H")
SETTINGS = tuple(
    f"{p}_{actor}_{checker}"
    for p in POLICIES
    for actor in EFFORTS
    for checker in EFFORTS
)
CASES = {f"F{i:02}" for i in range(1, 25)}


def _validated(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON array")
    scores = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.get("arm") not in POLICIES:
            raise ValueError(f"Invalid policy in row {i}")
        for key in ("effort", "checker"):
            if row.get(key) not in EFFORTS:
                raise ValueError(f"Invalid {key} in row {i}")
        for key in (*USAGE, "empty_checks"):
            if type(row.get(key)) is not int or row[key] < 0:
                raise ValueError(f"Invalid {key} in row {i}")
        name = f"{row['arm']}_{row['effort']}_{row['checker']}"
        scores.append({**row, "arm": name})

    panel, _, _ = _panel(scores, SETTINGS)
    if {row["case_id"] for row in rows} != CASES:
        raise ValueError("Expected exactly cases F01 through F24")
    if {row["repeat"] for row in rows} != set(range(REPEATS)):
        raise ValueError("Expected exactly repeats 0, 1 and 2")
    for i, row in enumerate(rows, 1):
        if row["turn_passes"] == row["turns"] and not _passed(row):
            raise ValueError(f"Inconsistent clean pass in row {i}")
        if row["cached_tokens"] > row["input_tokens"]:
            raise ValueError(f"Cached tokens exceed inputs in row {i}")
        if not row["empty_checks"] <= row["audits"] <= row["turns"]:
            raise ValueError(f"Invalid checker counts in row {i}")
        if row["calls"] < row["turns"] + row["audits"]:
            raise ValueError(f"Missing turn or checker call in row {i}")
    return panel


def _summary(runs):
    result = _arm(runs)
    empty = sum(row["empty_checks"] for row in runs.values())
    return {
        **result,
        "empty_checks": empty,
        "empty_check_rate": empty / result["audits"] if result["audits"] else None,
    }


def _interaction(panel, policy):
    """Pair all four outcomes before resampling the group totals."""
    both = panel[f"{policy}_low_low"]
    actor = panel[f"{policy}_low_off"]
    checker = panel[f"{policy}_off_low"]
    neither = panel[f"{policy}_off_off"]
    changes = defaultdict(list)
    for key, row in both.items():
        changes[row["group"]].append(
            _passed(row)
            - _passed(checker[key])
            - _passed(actor[key])
            + _passed(neither[key])
        )
    blocks = [(sum(xs), len(xs)) for _, xs in sorted(changes.items())]
    interval, note = _interval(blocks)
    net = sum(total for total, _ in blocks)
    return {
        "net": net,
        "delta": net / len(both),
        "ci95": interval,
        "ci95_note": note,
    }


def analyze(rows):
    """Return only aggregates, excluding identifiers, dialogue and private text."""
    panel = _validated(rows)
    arms = {name: _summary(runs) for name, runs in panel.items()}
    comparisons = {}
    for policy in POLICIES:
        for fixed in EFFORTS:
            for stage, a, b in (
                ("actor", f"{policy}_low_{fixed}", f"{policy}_off_{fixed}"),
                ("checker", f"{policy}_{fixed}_low", f"{policy}_{fixed}_off"),
            ):
                comparisons[f"{a}_vs_{b}"] = {
                    "stage": stage,
                    **_contrast(panel, arms, a, b, pooled=True),
                }
    return {
        "cases": len(CASES),
        "groups": len({row["group"] for row in rows}),
        "repeats": REPEATS,
        "pairs": len(CASES) * REPEATS,
        "bootstrap_draws": DRAWS,
        "bootstrap_seed": SEED,
        "arms": arms,
        "comparisons": comparisons,
        "interactions": {p: _interaction(panel, p) for p in POLICIES},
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
