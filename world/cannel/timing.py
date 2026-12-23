"""Paired clock diagnostic on fresh World observations, with no model calls."""

from collections import Counter
from itertools import product

from world.cannel.worked import STATUSES

ARMS = ("O", "A", "N")
FAMILIES = tuple(f"T{i:02d}" for i in range(1, 17))
FLIPS = FAMILIES[:4]
CLOCKS = FAMILIES[4:12]
PRICES = FAMILIES[12:14]
STABLE = FAMILIES[14:]
VERSIONS = {
    f: tuple(f + side for side in ("abc" if f in CLOCKS else "ab")) for f in FAMILIES
}
TASKS = tuple(t for sides in VERSIONS.values() for t in sides)
IMPOSSIBLE = frozenset(
    [f + side for f in CLOCKS for side in "bc"] + [f + "b" for f in PRICES]
)
FEASIBLE = frozenset(TASKS) - IMPOSSIBLE
ENDPOINTS = {
    "route": FEASIBLE,
    "no_route": IMPOSSIBLE,
    "all": TASKS,
    "switch_sides": tuple(t for f in FLIPS for t in VERSIONS[f]),
    "on_time": tuple(f + "a" for f in CLOCKS),
    "one_late": tuple(f + "b" for f in CLOCKS),
    "ten_late": tuple(f + "c" for f in CLOCKS),
    "over_by_cent": tuple(f + "b" for f in PRICES),
}


def _contrast(left, right, units):
    """Matched outcomes on the same units, including double failures as ties."""
    wins = sum(t in left and t not in right for t in units)
    losses = sum(t not in left and t in right for t in units)
    return {
        "wins": wins,
        "losses": losses,
        "ties": len(units) - wins - losses,
        "net": wins - losses,
    }


def _clock(hits, families):
    return {
        "exact": sum(f + "a" in hits for f in families),
        "one_late": sum(f + "b" in hits for f in families),
        "ten_late": sum(f + "c" in hits for f in families),
        "exact_and_one": sum({f + "a", f + "b"} <= hits for f in families),
        "exact_and_ten": sum({f + "a", f + "c"} <= hits for f in families),
        "all_three": sum(set(VERSIONS[f]) <= hits for f in families),
        "ten_only": sum(f + "c" in hits and f + "b" not in hits for f in families),
        "one_only": sum(f + "b" in hits and f + "c" not in hits for f in families),
    }


def timing(records, empty):
    """One recorded grade per version and arm. Preserve every paired denominator."""
    if set(records) != set(product(TASKS, ARMS)):
        raise ValueError("wrong timing inventory")
    if set(empty) != IMPOSSIBLE:
        raise ValueError("wrong abstention panel")
    for (task, _), status in records.items():
        if (
            status not in STATUSES
            or (status in ("correct_route", "false_x") and task in IMPOSSIBLE)
            or (status == "correct_x" and task not in IMPOSSIBLE)
        ):
            raise ValueError("inconsistent timing grade")
    hits, solved, arms = {}, {}, {}
    for arm in ARMS:
        counts = Counter(records[t, arm] for t in TASKS)
        hits[arm] = {
            t for t in TASKS if records[t, arm] in ("correct_route", "correct_x")
        }
        ok = hits[arm]
        solved[arm] = {f for f in FAMILIES if set(VERSIONS[f]) <= ok}
        arms[arm] = {
            "counts": {s: counts[s] for s in STATUSES},
            "correct": {k: len(ok.intersection(v)) for k, v in ENDPOINTS.items()},
            "solved": sorted(solved[arm]),
            "families": len(solved[arm]),
            "switch_pairs": len(solved[arm].intersection(FLIPS)),
            "budget_pairs": len(solved[arm].intersection(PRICES)),
            "invariant_pairs": len(solved[arm].intersection(STABLE)),
            "clock": _clock(ok, CLOCKS),
            "all_affordable": _clock(ok, CLOCKS[:4]),
            "early_expensive": _clock(ok, CLOCKS[4:]),
        }
    comparisons = {}
    for base in ("O", "N"):
        comparisons[base] = {
            name: _contrast(hits["A"], hits[base], units)
            for name, units in ENDPOINTS.items()
        }
        comparisons[base]["complete"] = _contrast(solved["A"], solved[base], FAMILIES)
    return {
        "arms": arms,
        "arrival_vs": comparisons,
        "directional_gain": {
            k: all(v[k]["net"] > 0 for v in comparisons.values())
            for k in ("route", "no_route")
        },
    }
