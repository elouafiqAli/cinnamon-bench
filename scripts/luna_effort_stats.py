"""Compare three matched repeats of four frozen Luna policies at off and low.

Run python -m scripts.luna_effort_stats FILE on a JSON array of scored runs.
A pass requires every turn to pass cleanly. All fees include failed runs.
Quantiles describe whole runs, with a midpoint median and nearest-rank p95.

Positive pass-rate changes favor the first named setting. The 95% percentile
interval resamples scenario groups intact, preserving case/repeat weights.
Exact two-sided sign tests count each group's net direction once, ignoring
ties. Holm adjustment covers the four pooled low vs off tests only. Within
effort comparisons are secondary. The arm_comparisons section is exploratory:
its unadjusted intervals describe within-effort effects and how those effects
change from off to low. Pareto frontiers describe observed tradeoffs only.
"""

import argparse
import json
from collections import defaultdict
from math import ceil
from pathlib import Path
from statistics import median

from cinnamon_bench.cases import unique_fields
from scripts.analyze_gepa import (
    DRAWS,
    SEED,
    _compare,
    _interval,
    _panel,
    _passed,
    _sign_test,
    _summary,
)

ARMS = ("G", "M", "V", "H")
EFFORTS = ("off", "low")
REPEATS = 3
SETTINGS = tuple(f"{a}_{e}" for a in ARMS for e in EFFORTS)
PRIMARY = tuple((f"{a}_low", f"{a}_off") for a in ARMS)
SECONDARY = tuple(
    (f"{a}_{e}", f"{b}_{e}")
    for e in EFFORTS
    for a, b in (("V", "G"), ("H", "M"), ("M", "G"))
)
ARM_PAIRS = (("V", "G"), ("H", "M"), ("M", "G"), ("H", "V"))
USAGE = ("input_tokens", "output_tokens", "cached_tokens", "audits")
NANO = 1_000_000_000


def _validated(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON array")
    scores = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.get("arm") not in ARMS:
            raise ValueError(f"Invalid arm in row {i}")
        if row.get("effort") not in EFFORTS:
            raise ValueError(f"Invalid effort in row {i}")
        for key in USAGE:
            if type(row.get(key)) is not int or row[key] < 0:
                raise ValueError(f"Invalid {key} in row {i}")
        scores.append({**row, "arm": f"{row['arm']}_{row['effort']}"})

    # Share duplicate, balance, type and per-case metadata checks with GEPA.
    panel, _, _ = _panel(scores, SETTINGS)
    if {row["repeat"] for row in rows} != set(range(REPEATS)):
        raise ValueError("Expected exactly repeats 0, 1 and 2")
    for i, row in enumerate(rows, 1):
        if not row["case_id"].startswith(("F", "N", "S")):
            raise ValueError(f"Unknown panel in row {i}")
        if row["turn_passes"] == row["turns"] and not _passed(row):
            raise ValueError(f"Inconsistent clean pass in row {i}")
        if row["cached_tokens"] > row["input_tokens"]:
            raise ValueError(f"Cached tokens exceed inputs in row {i}")
        if row["audits"] > row["turns"] or (row["arm"] in ("G", "M") and row["audits"]):
            raise ValueError(f"Invalid audit count in row {i}")
        if row["calls"] < row["turns"] + row["audits"]:
            raise ValueError(f"Missing turn or audit call in row {i}")
    return panel


def _arm(runs):
    result = _summary(runs, REPEATS)
    n = len(runs)
    cost = result["cost_nano"] / NANO
    passes = [
        sum(_passed(row) for (_, r), row in runs.items() if r == repeat)
        for repeat in range(REPEATS)
    ]
    costs = sorted(row["cost_nano"] for row in runs.values())
    times = sorted(row["elapsed_ms"] for row in runs.values())
    p95 = ceil(0.95 * n) - 1
    return {
        **result,
        **{key: sum(row[key] for row in runs.values()) for key in USAGE},
        "critical_rate": result["critical"] / n,
        "passes_by_repeat": passes,
        "cases_passed_no_repeats": n // REPEATS
        - result["cases_passed_all_repeats"]
        - result["cases_with_mixed_results"],
        "mean_calls": result["calls"] / n,
        "cost_usd": cost,
        "mean_cost_usd": cost / n,
        "cost_per_clean_pass_usd": cost / result["passed"]
        if result["passed"]
        else None,
        "p50_cost_usd": median(costs) / NANO,
        "p95_cost_usd": costs[p95] / NANO,
        "mean_elapsed_ms": sum(times) / n,
        "p50_elapsed_ms": result["median_elapsed_ms"],
        "p95_elapsed_ms": times[p95],
    }


def _contrast(panel, arms, a, b, infer):
    x, y = arms[a], arms[b]
    n = len(panel[a])
    if infer:
        changes = _compare(panel[a], panel[b])
    else:
        # Keep only descriptive matched counts for the individual panels.
        pairs = [(row, panel[b][key]) for key, row in panel[a].items()]
        gained = sum(_passed(u) and not _passed(v) for u, v in pairs)
        lost = sum(_passed(v) and not _passed(u) for u, v in pairs)
        changes = {
            "gained": gained,
            "lost": lost,
            "tied": n - gained - lost,
            "net": gained - lost,
            "delta": (gained - lost) / n,
            "new_critical": sum(u["critical"] and not v["critical"] for u, v in pairs),
            "resolved_critical": sum(
                v["critical"] and not u["critical"] for u, v in pairs
            ),
        }
    return {
        **changes,
        "primary": infer and (a, b) in PRIMARY,
        "delta_mean_cost_usd": (x["cost_nano"] - y["cost_nano"]) / (n * NANO),
        "delta_mean_calls": (x["calls"] - y["calls"]) / n,
        "delta_critical_rate": (x["critical"] - y["critical"]) / n,
        "delta_p50_elapsed_ms": x["p50_elapsed_ms"] - y["p50_elapsed_ms"],
        "delta_p95_elapsed_ms": x["p95_elapsed_ms"] - y["p95_elapsed_ms"],
    }


def _report(panel, *, pooled):
    first = panel[SETTINGS[0]]
    arms = {name: _arm(runs) for name, runs in panel.items()}
    comparisons = {
        f"{a}_vs_{b}": _contrast(panel, arms, a, b, pooled)
        for a, b in PRIMARY + SECONDARY
    }
    primary = [c for c in comparisons.values() if c["primary"]]
    primary.sort(key=lambda c: c["sign_test"]["p_two_sided"])
    adjusted = 0.0
    for rank, c in enumerate(primary):
        p = c["sign_test"]["p_two_sided"]
        adjusted = max(adjusted, min(1.0, (len(primary) - rank) * p))
        c["p_holm"] = adjusted
    return {
        "cases": len(first) // REPEATS,
        "groups": len({row["group"] for row in first.values()}),
        "repeats": REPEATS,
        "pairs": len(first),
        "arms": arms,
        "comparisons": comparisons,
    }


def _interaction(panel, a, b, low, off):
    """Subtract the off arm difference from the low one on each matched run."""
    a_low, b_low = panel[f"{a}_low"], panel[f"{b}_low"]
    a_off, b_off = panel[f"{a}_off"], panel[f"{b}_off"]
    changes = defaultdict(list)
    for key, row in a_low.items():
        low_net = _passed(row) - _passed(b_low[key])
        off_net = _passed(a_off[key]) - _passed(b_off[key])
        changes[row["group"]].append(low_net - off_net)
    blocks = [(sum(ds), len(ds)) for _, ds in sorted(changes.items())]
    interval, note = _interval(blocks)
    net = sum(change for change, _ in blocks)
    return {
        "net": net,
        "delta": net / len(a_low),
        "ci95": interval,
        "ci95_note": note,
        "sign_test": _sign_test(blocks),
        **{key: low[key] - off[key] for key in low if key.startswith("delta_")},
    }


def _pareto(arms):
    """Keep ties. Dominance requires strictly improving at least one objective."""
    objectives = {
        "pass_rate": "max",
        "critical_rate": "min",
        "mean_cost_usd": "min",
        "p50_elapsed_ms": "min",
    }
    losses = {
        name: tuple(
            -arm[k] if goal == "max" else arm[k] for k, goal in objectives.items()
        )
        for name, arm in arms.items()
    }
    frontier = [
        name
        for name, values in losses.items()
        if not any(
            other != values and all(x <= y for x, y in zip(other, values, strict=True))
            for other in losses.values()
        )
    ]
    return {"objectives": objectives, "frontier": frontier}


def _arm_comparisons(panel, report):
    """Within-effort comparisons and paired interactions for one split."""
    arms = report["arms"]
    comparisons = {}
    interactions = {}
    for a, b in ARM_PAIRS:
        by_effort = {}
        for effort in EFFORTS:
            left, right = f"{a}_{effort}", f"{b}_{effort}"
            key = f"{left}_vs_{right}"
            # Reuse pooled intervals. Descriptive panel rows need inference.
            existing = report["comparisons"].get(key, {})
            if "ci95" not in existing:
                existing = _contrast(panel, arms, left, right, infer=True)
            comparisons[key] = by_effort[effort] = {
                **existing,
                "delta_mean_elapsed_ms": arms[left]["mean_elapsed_ms"]
                - arms[right]["mean_elapsed_ms"],
            }
        interactions[f"{a}_vs_{b}"] = _interaction(panel, a, b, **by_effort)
    return {
        "comparisons": comparisons,
        "interactions": interactions,
        "pareto": _pareto(arms),
    }


def analyze(rows):
    """Return aggregate measurements only, excluding model output and case IDs."""
    panel = _validated(rows)
    pooled = _report(panel, pooled=True)
    arm_comparisons = {"pooled": _arm_comparisons(panel, pooled)}
    panels = {}
    for name in ("F", "NS"):
        subset = {
            arm: {k: row for k, row in runs.items() if k[0][0] in name}
            for arm, runs in panel.items()
        }
        if subset[SETTINGS[0]]:
            panels[name] = _report(subset, pooled=False)
            arm_comparisons[name] = _arm_comparisons(subset, panels[name])
    return {
        **pooled,
        "arm_comparisons": arm_comparisons,
        "bootstrap_draws": DRAWS,
        "bootstrap_seed": SEED,
        "panels": panels,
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
