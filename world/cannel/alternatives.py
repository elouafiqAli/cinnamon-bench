"""Check price counterfactuals and score a second route given a first choice."""

from collections import Counter
from datetime import time
from itertools import combinations, product

from world.cannel.grounded import CODES, CONDITIONS

FAMILIES = tuple(f"F{i:02d}" for i in range(1, 9))
VERSIONS = {f: tuple(f + v for v in ("ab" if f <= "F04" else "abc")) for f in FAMILIES}
TASKS = tuple(s for states in VERSIONS.values() for s in states)
RANKS = (1, 2, 3, 4)


def _check(ok, reason):
    if not ok:
        raise ValueError(reason)


def _minute(clock):
    t = time.fromisoformat(clock)
    _check(t.isoformat(timespec="minutes") == clock and not t.tzinfo, "clock")
    return t.hour * 60 + t.minute


def _fixed(s):
    return (
        s["request"],
        s["deadline"],
        s["budget"],
        tuple((r["name"], r["code"], r["cents"], r["depart"]) for r in s["rows"]),
    )


def _ranked(rows, key):
    _check(len({r[key] for r in rows}) == 4, f"ambiguous {key}")
    return sorted(rows, key=lambda r: r[key])


def check_pairs(truth):
    """Truth maps a version to its two feasible price ranks, cheapest first."""
    _check(set(truth) == set(TASKS), "incomplete truth")
    partitions = set()
    for tasks in VERSIONS.values():
        pairs = []
        for task in tasks:
            pair = truth[task]
            _check(
                len(pair) == 2
                and all(type(i) is int and i in RANKS for i in pair)
                and pair[0] < pair[1],
                "invalid rank pair",
            )
            pairs.append(tuple(pair))
        if len(tasks) == 2:
            _check(set(pairs[0]).isdisjoint(pairs[1]), "answers must flip")
            partitions.add(frozenset(pairs))
        else:
            _check(set(pairs) == set(combinations(RANKS[:3], 2)), "missing rotation")
    _check(len(partitions) == 3, "missing price partition")


def price_audit(panel):
    """Reject static price shortcuts before rendering any model prompt.

    Accept native World observations after replay. Names, codes and non-time
    facts must be fixed within each family. Duration ranks are fixed as well.
    Only measured minutes and derived arrivals are allowed to signal the change.
    """
    _check(set(panel) == set(TASKS), "incomplete panel")
    truth, codes, positions = {}, Counter(), Counter()
    for tasks in VERSIONS.values():
        base = panel[tasks[0]]
        duration_order = None
        for task in tasks:
            s = panel[task]
            _check(s["id"] == task and _fixed(s) == _fixed(base), "static data drift")
            rows = s["rows"]
            _check(len(rows) == 4 and {r["code"] for r in rows} == set(CODES), "codes")
            _check(len({r["name"] for r in rows}) == 4, "duplicate route")
            _check(type(s["budget"]) is int and s["budget"] >= 0, "budget")
            for r in rows:
                _check(type(r["cents"]) is int and r["cents"] >= 0, "price")
                _check(type(r["minutes"]) is int and r["minutes"] > 0, "duration")
            order = [r["code"] for r in _ranked(rows, "minutes")]
            if duration_order is None:
                duration_order = order
            _check(order == duration_order, "duration rank drift")
            ranked = _ranked(rows, "cents")
            _check(
                sum(r["cents"] <= s["budget"] for r in rows) == 6 - len(tasks),
                "wrong affordability",
            )
            feasible = []
            for rank, r in enumerate(ranked, 1):
                arrival = _minute(r["depart"]) + r["minutes"]
                _check(arrival < 1440, "cross-day trip")
                on_time = arrival <= _minute(s["deadline"])
                if r["cents"] > s["budget"]:
                    _check(on_time, "price exclusion also late")
                elif on_time:
                    feasible.append(rank)
                    codes[r["code"]] += 1
                    positions[rows.index(r) + 1] += 1
            truth[task] = feasible
    check_pairs(truth)
    _check(codes == dict.fromkeys(CODES, 10), "label imbalance")
    _check(positions == dict.fromkeys(RANKS, 10), "row imbalance")
    counts = Counter(tuple(v) for v in truth.values())
    # Even a separate, hindsight-optimal fixed pair per family solves just one version.
    best = sum(
        max(Counter(tuple(truth[t]) for t in tasks).values())
        for tasks in VERSIONS.values()
    )
    return {
        "truth": truth,
        "middle_pair": counts[2, 3],
        "best_fixed_ranks": max(counts.values()),
        "best_static_per_family": best,
        "fixed_pair_complete_families": 0,
    }


def _compare(left, right):
    diffs = {t: int(left[t]) - int(right[t]) for t in TASKS}
    by_family = {f: sum(diffs[t] for t in tasks) for f, tasks in VERSIONS.items()}
    return {
        "wins": sum(v > 0 for v in diffs.values()),
        "ties": sum(v == 0 for v in diffs.values()),
        "losses": sum(v < 0 for v in diffs.values()),
        "net": sum(diffs.values()),
        "positive_families": sum(v > 0 for v in by_family.values()),
        "by_family": by_family,
    }


def _outcome(first, next_route, valid):
    if first not in valid:
        return "failed_first"
    if next_route is None:
        return "unreadable"
    if next_route == first:
        return "same"
    return "pair" if next_route in valid else "infeasible"


def report(truth, records):
    """One tuple (first, repeat-allowed, switch) per task and arm.

    Each entry is the verified route's price rank, or None for an unreadable
    token. A failed first remains in the denominator in both branches.
    """
    check_pairs(truth)
    _check(set(records) == set(product(TASKS, CONDITIONS)), "incomplete panel")
    arms = {}
    switches = {}
    for arm in CONDITIONS:
        states = {}
        for t in TASKS:
            parts = records[t, arm]
            _check(
                len(parts) == 3
                and all(x is None or (type(x) is int and x in RANKS) for x in parts),
                "invalid path identity",
            )
            first, repeat, switch = parts
            states[t] = {
                "first": first in truth[t],
                "repeat": _outcome(first, repeat, truth[t]),
                "switch": _outcome(first, switch, truth[t]),
            }
        counts = {
            h: dict(Counter(x[h] for x in states.values()))
            for h in ("repeat", "switch")
        }
        success = {t: x["switch"] == "pair" for t, x in states.items()}
        switches[arm] = success
        effect = _compare(
            success, {t: x["repeat"] == "pair" for t, x in states.items()}
        )
        complete = [
            f for f, tasks in VERSIONS.items() if all(success[t] for t in tasks)
        ]
        firsts = sum(x["first"] for x in states.values())
        n = sum(success.values())
        arms[arm] = {
            "valid_first": firsts,
            "conditional": n / firsts if firsts else None,
            "switch_pairs": n,
            "repeat_pairs": counts["repeat"].get("pair", 0),
            "complete": complete,
            "counts": counts,
            "states": states,
            "effect": effect,
            "supply": n >= 12
            and all(
                len(set(complete).intersection(group)) >= 2
                for group in (FAMILIES[:4], FAMILIES[4:])
            )
            and effect["net"] > 0
            and effect["positive_families"] >= 5,
        }
    contrasts = {
        arm: _compare(switches["privileged"], switches[arm])
        for arm in ("ordinary", "neutral")
    }
    return {
        "arms": arms,
        "contrasts": contrasts,
        "supply_gate": arms["privileged"]["supply"],
        "hint_gate": all(
            x["net"] > 0 and x["positive_families"] >= 4 for x in contrasts.values()
        ),
    }
