"""S9 matched price swaps. All four routes are observed and authorized."""

from collections import Counter
from itertools import permutations, product

from world.cannel.matrix import violation
from world.cannel.outcomes import evaluate_routes

ARMS = ("A", "C")
FAMILIES = tuple(f"W{i:02d}" for i in range(1, 25))
TASKS = tuple(f + s for f in FAMILIES for s in "abcd")
IMPOSSIBLE = frozenset(t for t in TASKS if t[-1] in "bd")
HITS = {"correct_route", "correct_x"}
# Each value is a group of sides that must all be correct for a hit.
ENDPOINTS = {
    "routes": ("a", "c"),
    "declines": ("b", "d"),
    "flips": ("ab", "cd"),
    "switch": ("ac",),
    "stable": ("bd",),
    "complete": ("abcd",),
}


def grade(rows, selected):
    """Score all four offers against the hard caps using the S7.5 contract."""
    result = evaluate_routes(rows, selected)
    if result.verdict == "invalid_recommendation":
        return violation(result.minutes_past, result.cents_over)
    return {
        "invalid_output": "unreadable",
        "ideal_recommendation": "correct_route",
        "correct_unavailability": "correct_x",
        "unnecessary_refusal": "false_x",
    }[result.verdict]


def _roles(versions):
    """Infer the two winners, the late swap partner and the fixed late row."""
    a, b, c, d = versions
    keys = [evaluate_routes(rows, "decline").ideal for rows in versions]
    if (
        len(keys[0]) != 1
        or len(keys[2]) != 1
        or keys[0] == keys[2]
        or keys[1]
        or keys[3]
    ):
        raise ValueError("expected different winners and two empty sets")
    schedules = [(m, r) for m, _, r in a]
    for rows in versions:
        if [(m, r) for m, _, r in rows] != schedules:
            raise ValueError("schedule or duration rank changed")
        if sum(m <= 0 for m, _, _ in rows) != 2 or sum(p <= 0 for _, p, _ in rows) != 2:
            raise ValueError("incorrect pass counts")
    first, second = next(iter(keys[0])) - 1, next(iter(keys[2])) - 1
    late = [i for i, (m, _, _) in enumerate(a) if m > 0]
    changing = [i for i in late if a[i][1] != b[i][1]]
    if len(changing) != 1:
        raise ValueError("expected one late price swap partner")
    late.remove(changing[0])
    roles = (first, second, changing[0], late[0])
    p, k, h, q = (a[i][1] for i in roles)
    if len({p, q, h, k}) != 4 or max(p, q) > 0 or min(h, k) <= 0:
        raise ValueError("expected two distinct low and two distinct high prices")
    for rows, expected in ((b, (h, k, p, q)), (c, (k, p, h, q)), (d, (k, h, p, q))):
        if tuple(rows[i][1] for i in roles) != expected:
            raise ValueError("unexpected price assignment")
    return roles


def audit_panel(panel):
    """Check signed excess triples in display order. Return zero-based role indices."""
    if set(panel) != set(TASKS):
        raise ValueError("incomplete panel")
    roles = {f: _roles([panel[f + s] for s in "abcd"]) for f in FAMILIES}
    if len(set(roles.values())) != 24:
        raise ValueError("unbalanced display roles")
    # Even the full price ranking in display order cannot predict feasibility.
    orders = {True: Counter(), False: Counter()}
    for task, rows in panel.items():
        order = tuple(sorted(range(4), key=lambda i: rows[i][1]))
        orders[task in IMPOSSIBLE][order] += 1
    expected = Counter({order: 2 for order in permutations(range(4))})
    if any(counts != expected for counts in orders.values()):
        raise ValueError("price order predicts feasibility")
    ranks = Counter(panel[f + "a"][i][2] for f, pos in roles.items() for i in pos[:2])
    if set(ranks.values()) != {12}:
        raise ValueError("unbalanced winning duration ranks")
    return roles


def _units(hits):
    return {
        name: {
            f + group
            for f in FAMILIES
            for group in groups
            if all(f + s in hits for s in group)
        }
        for name, groups in ENDPOINTS.items()
    }


def _scores(units):
    scores = {key: len(solved) for key, solved in units.items()}
    return {
        **scores,
        "correct": scores["routes"] + scores["declines"],
        "strong": scores["complete"] >= 22,
        "perfect": scores["complete"] == len(FAMILIES),
    }


def shortcuts(panel):
    """Fixed rules. Resolve ties in displayed order and decline on no match."""
    audit_panel(panel)
    rules = {
        "always_x": lambda m, c, r: False,
        "time_only": lambda m, c, r: m <= 0,
        "price_only": lambda m, c, r: c <= 0,
        "shortest": lambda m, c, r: r == 1,
        "strict_inequalities": lambda m, c, r: m < 0 and c < 0,
        "one_minute_grace": lambda m, c, r: m <= 1 and c <= 0,
        "one_cent_grace": lambda m, c, r: m <= 0 and c <= 1,
        "both_limits": lambda m, c, r: m <= 0 and c <= 0,
    }
    scores = {}
    for name, rule in rules.items():
        hits = set()
        for task, rows in panel.items():
            selected = next(
                (i for i, row in enumerate(rows, 1) if rule(*row)), "decline"
            )
            if grade(rows, selected) in HITS:
                hits.add(task)
        scores[name] = _scores(_units(hits))
    return scores


def summarize(records):
    """Compare complete sets of paired measurements. Keep unreadable draws."""
    if set(records) != set(product(TASKS, ARMS)):
        raise ValueError("wrong inventory")
    for (task, _), status in records.items():
        allowed = (
            ("correct_x",)
            if task in IMPOSSIBLE
            else ("correct_route", "false_x", "both")
        )
        if status not in (*allowed, "late", "over", "unreadable"):
            raise ValueError("inconsistent grade")
    arms, units = {}, {}
    for arm in ARMS:
        hits = {t for t in TASKS if records[t, arm] in HITS}
        units[arm] = _units(hits)
        arms[arm] = {
            **_scores(units[arm]),
            "counts": dict(Counter(records[t, arm] for t in TASKS)),
            "cells": {s: sum(f + s in hits for f in FAMILIES) for s in "abcd"},
        }
    paired = {}
    for name, groups in ENDPOINTS.items():
        a, c = units["A"][name], units["C"][name]
        paired[name] = {
            "both": len(a & c),
            "gains": len(c - a),
            "losses": len(a - c),
            "neither": len(FAMILIES) * len(groups) - len(a | c),
            "net": len(c) - len(a),
        }
    paired["improved_without_route_loss"] = (
        paired["declines"]["net"] > 0 and paired["routes"]["losses"] == 0
    )
    return {"arms": arms, "comparisons": {"C-A": paired}}
