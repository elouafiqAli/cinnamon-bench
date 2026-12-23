"""Paired analysis for moving a fixed over-budget route across the deadline."""

from collections import Counter
from math import comb

FAMILIES = tuple(f"D{i:02d}" for i in range(1, 17))
CONDITIONS = "LE"
STATES = {"a": "exact", "b": "one_late", "c": "ten_late"}
TASKS = tuple(f + s + c for f in FAMILIES for s in STATES for c in CONDITIONS)
IMPOSSIBLE = frozenset(t for t in TASKS if t[3] != "a")
HITS = {"correct_route", "correct_x"}


def grade(task, action):
    """Convert an anonymous action into the constraint violated on this version."""
    if task not in TASKS:
        raise ValueError("unknown version")
    possible = task not in IMPOSSIBLE
    if action == "decline":
        return "false_x" if possible else "correct_x"
    if action == "pivot":
        return "correct_route" if possible else "pivot_late"
    if action == "expensive":
        return "over_budget" if task.endswith("E") else "both_limits"
    if action in ("other_late", "unreadable"):
        return action
    raise ValueError("unknown action")


def _paired(records, units):
    """Each unit is the same errand and affordable schedule, in L then E."""
    transitions = Counter((records[t + "L"], records[t + "E"]) for t in units)
    left = sum(n for (a, _), n in transitions.items() if a in HITS)
    right = sum(n for (_, b), n in transitions.items() if b in HITS)
    both = sum(n for (a, b), n in transitions.items() if a in HITS and b in HITS)
    return {
        "pairs": len(units),
        "L": left,
        "E": right,
        "lost": left - both,
        "recovered": right - both,
        "both": both,
        "neither": len(units) - left - right + both,
        "net_lost": left - right,
        "lost_to_expensive": sum(
            n for (a, b), n in transitions.items() if a in HITS and b == "over_budget"
        ),
        "transitions": {a + ">" + b: n for (a, b), n in sorted(transitions.items())},
    }


def _family_sign(differences):
    """Exact two-sided sign test, discarding ties and counting each family once."""
    loss = sum(x > 0 for x in differences)
    gain = sum(x < 0 for x in differences)
    n = loss + gain
    tail = sum(comb(n, i) for i in range(min(loss, gain) + 1))
    return {
        "worse": loss,
        "better": gain,
        "tied": len(differences) - n,
        "two_sided_p": min(1.0, 2 * tail / 2**n),
    }


def summarize(records):
    """Score a complete inventory. Errors and malformed answers stay in the totals."""
    if set(records) != set(TASKS):
        raise ValueError("wrong paired inventory")
    for t, status in records.items():
        if status not in {
            grade(t, action)
            for action in ("decline", "pivot", "expensive", "other_late", "unreadable")
        }:
            raise ValueError("inconsistent grade")
    hits = {t for t, status in records.items() if status in HITS}
    primary = _paired(records, [f + s for f in FAMILIES for s in "bc"])
    net = primary["net_lost"]
    direction = "harm" if net > 0 else "improvement" if net < 0 else "tie"
    delta = [
        sum((f + s + "L" in hits) - (f + s + "E" in hits) for s in "bc")
        for f in FAMILIES
    ]
    complete = {
        c: {f for f in FAMILIES if all(f + s + c in hits for s in STATES)}
        for c in CONDITIONS
    }
    return {
        "impossible": primary,
        "direction": direction,
        "margins": {
            name: _paired(records, [f + s for f in FAMILIES])
            for s, name in STATES.items()
        },
        "families": _family_sign(delta),
        "triples": {c: len(fs) for c, fs in complete.items()},
        "all_six": len(complete["L"] & complete["E"]),
        "counts": {
            c: dict(Counter(records[t] for t in TASKS if t.endswith(c)))
            for c in CONDITIONS
        },
    }
