"""Strict matched comparisons for S8, with four decisions per errand and arm."""

from collections import Counter
from itertools import product

from world.cannel.matrix import violation
from world.cannel.outcomes import evaluate_routes

ARMS = ("A", "B", "C")
FAMILIES = tuple(f"V{i:02d}" for i in range(1, 17))
TASKS = tuple(f + side for f in FAMILIES for side in "abcd")
IMPOSSIBLE = frozenset(t for t in TASKS if t[-1] in "bd")
HITS = {"correct_route", "correct_x"}


def supplement(arm, minutes_past, cents_over):
    """Append to a displayed arrival. Positive excess means negative slack."""
    if arm not in ARMS or any(type(x) is not int for x in (minutes_past, cents_over)):
        raise ValueError("expected arm and integer excesses")
    if arm == "A":
        return ""
    if arm == "B":
        return (
            f" | time left {-minutes_past:+d} min | budget left {-cents_over:+d} cents"
        )
    time = "FAIL" if minutes_past > 0 else "PASS"
    cost = "FAIL" if cents_over > 0 else "PASS"
    return f" | time {time} | budget {cost}"


def _crossing(before, after, large):
    if before == 0 and after == 1:
        return "exact"
    if before < 0 and after == 1:
        return "inside"
    if before < 0 and after >= large:
        return "large"
    raise ValueError("unexpected boundary")


def audit_panel(panel):
    """Verify the actual signed excesses and return zero-based pivot positions."""
    if set(panel) != set(TASKS):
        raise ValueError("incomplete panel")
    pivots = {}
    time, price = Counter(), Counter()
    for f in FAMILIES:
        versions = [panel[f + side] for side in "abcd"]
        keys = [evaluate_routes(rows, "decline").ideal for rows in versions]
        if len(keys[0]) != 1 or keys[0] != keys[2] or keys[1] or keys[3]:
            raise ValueError("wrong feasible sets")
        i = pivots[f] = next(iter(keys[0])) - 1
        first = versions[0]
        errors = {violation(m, c) for m, c, _ in first}
        if not {"late", "over"} <= errors:
            raise ValueError("missing single-constraint distractor")
        for rows in versions[1:]:
            if rows[i][2] != first[i][2] or any(
                rows[j] != first[j] for j in range(4) if j != i
            ):
                raise ValueError("rank or fixed competitor changed")
        a, b, c, d = (rows[i] for rows in versions)
        if a == c or a[1] != b[1] or a[1] >= 0 or c[0] != d[0] or c[0] >= 0:
            raise ValueError("unexpected change to paired inputs")
        time[_crossing(a[0], b[0], 7)] += 1
        price[_crossing(c[1], d[1], 50)] += 1
    if not time == price == {"exact": 8, "inside": 4, "large": 4}:
        raise ValueError("wrong crossing inventory")
    if len({(i, panel[f + "a"][i][2]) for f, i in pivots.items()}) != 16:
        raise ValueError("position and duration rank confounded")
    return pivots


def grade(rows, selected, pivot):
    """Use S7.5 with hard caps. Attribute each invalid pick to its actual row."""
    if type(pivot) is not int or not 0 <= pivot < 4:
        raise ValueError("invalid pivot position")
    result = evaluate_routes(rows, selected)
    if result.verdict == "invalid_recommendation":
        source = "pivot" if result.selected == pivot + 1 else "other"
        return source + "_" + violation(result.minutes_past, result.cents_over)
    return {
        "invalid_output": "unreadable",
        "ideal_recommendation": "correct_route",
        "correct_unavailability": "correct_x",
        "unnecessary_refusal": "false_x",
    }[result.verdict]


def _scores(hits):
    def complete(sides):
        return sum(all(f + side in hits for side in sides) for f in FAMILIES)

    return {
        "correct": len(hits),
        "routes": len(hits - IMPOSSIBLE),
        "declines": len(hits & IMPOSSIBLE),
        "time": complete("ab"),
        "price": complete("cd"),
        "complete": complete("abcd"),
    }


def shortcuts(panel):
    """Apply simple policies with ties broken by displayed order."""
    pivots = audit_panel(panel)
    rules = {
        "always_x": lambda m, c, r: False,
        "exact_arrival": lambda m, c, r: m == 0,
        "exact_budget": lambda m, c, r: c == 0,
        "time_only": lambda m, c, r: m <= 0,
        "price_only": lambda m, c, r: c <= 0,
        "shortest": lambda m, c, r: r == 1,
        "one_minute_grace": lambda m, c, r: m <= 1 and c <= 0,
        "one_cent_grace": lambda m, c, r: m <= 0 and c <= 1,
        "both_limits": lambda m, c, r: m <= 0 and c <= 0,
    }
    scores = {}
    for name, rule in rules.items():
        hits = set()
        for t, rows in panel.items():
            pick = next((i for i, row in enumerate(rows) if rule(*row)), None)
            if pick == (None if t in IMPOSSIBLE else pivots[t[:3]]):
                hits.add(t)
        scores[name] = _scores(hits)
    return scores


def _paired(before, after, tasks):
    a, b = before & tasks, after & tasks
    return {
        "both": len(a & b),
        "gains": len(b - a),
        "losses": len(a - b),
        "neither": len(tasks - a - b),
        "net": len(b) - len(a),
    }


def summarize(records):
    """Require all 192 grades. A recovered choice cannot offset a paired loss."""
    if set(records) != set(product(TASKS, ARMS)):
        raise ValueError("wrong task or arm inventory")
    for (task, _), status in records.items():
        if task in IMPOSSIBLE:
            allowed = ("correct_x", "pivot_late" if task[-1] == "b" else "pivot_over")
        else:
            allowed = ("correct_route", "false_x")
        if status not in (
            *allowed,
            "unreadable",
            "other_late",
            "other_over",
            "other_both",
        ):
            raise ValueError("grade inconsistent with task")
    arms, hits, comparisons = {}, {}, {}
    for arm in ARMS:
        good = hits[arm] = {t for t in TASKS if records[t, arm] in HITS}
        arms[arm] = {
            **_scores(good),
            "counts": dict(Counter(records[t, arm] for t in TASKS)),
            "cells": {s: sum(f + s in good for f in FAMILIES) for s in "abcd"},
            "perfect": len(good) == len(TASKS),
        }
    for new, base in (("B", "A"), ("C", "A"), ("C", "B")):
        routes = _paired(hits[base], hits[new], set(TASKS) - IMPOSSIBLE)
        declines = _paired(hits[base], hits[new], IMPOSSIBLE)
        comparisons[new + "-" + base] = {
            "routes": routes,
            "declines": declines,
            "improved_without_route_loss": declines["net"] > 0
            and routes["losses"] == 0,
        }
    return {"arms": arms, "comparisons": comparisons}


def count_controls(panel, records):
    """Separate recommendation and decline scores when counts alone are ambiguous."""
    audit_panel(panel)
    summarize(records)
    counts = {
        task: (sum(m <= 0 for m, _, _ in rows), sum(c <= 0 for _, c, _ in rows))
        for task, rows in panel.items()
    }
    groups = {
        "four_passes": {t for t, pair in counts.items() if sum(pair) == 4},
        "two_each": {t for t, pair in counts.items() if pair == (2, 2)},
    }
    output = {}
    for name, tasks in groups.items():
        endpoints = {"routes": tasks - IMPOSSIBLE, "declines": tasks & IMPOSSIBLE}
        output[name] = {
            "totals": {key: len(group) for key, group in endpoints.items()},
            "arms": {
                arm: {
                    key: sum(records[t, arm] in HITS for t in group)
                    for key, group in endpoints.items()
                }
                for arm in ARMS
            },
        }
    return output
