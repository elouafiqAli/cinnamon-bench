"""Boundary decisions on a matched 4 by 3 Cinnamon World panel. Offline only."""

from collections import Counter

TIMES = {"a": -5, "b": 0, "c": 1, "d": 10}
PRICES = {"u": -1, "e": 0, "o": 1}
CELLS = tuple(t + p for t in TIMES for p in PRICES)
FAMILIES = tuple(f"M{i:02d}" for i in range(1, 17))
TASKS = tuple(f + cell for f in FAMILIES for cell in CELLS)
IMPOSSIBLE = frozenset(t for t in TASKS if t[3:] not in ("au", "ae", "bu", "be"))
HITS = {"correct_route", "correct_x"}
PAIRS = {
    "time": (("bu", "cu"), ("be", "ce")),
    "price": (("ae", "ao"), ("be", "bo")),
    "ten_minutes": (("bu", "du"), ("be", "de")),
    "stable_time": (("au", "bu"), ("ae", "be")),
    "stable_price": (("au", "ae"), ("bu", "be")),
}


def violation(minutes, cents):
    """Signed excess over each cap. Equality is allowed."""
    if type(minutes) is not int or type(cents) is not int:
        raise ValueError("integer margins required")
    if minutes > 0:
        return "both" if cents > 0 else "late"
    return "over" if cents > 0 else None


def grade(task, action):
    """The pivot is the only route whose arrival and cost vary in the matrix."""
    if task not in TASKS:
        raise ValueError("unknown version")
    if action == "decline":
        return "correct_x" if task in IMPOSSIBLE else "false_x"
    if action == "pivot":
        error = violation(TIMES[task[3]], PRICES[task[4]])
        return "pivot_" + error if error else "correct_route"
    if action in ("other_late", "other_over", "other_both", "unreadable"):
        return action
    raise ValueError("unknown action")


def _paired(records, comparisons):
    pairs = [(records[f + a], records[f + b]) for f in FAMILIES for a, b in comparisons]
    both = sum(a in HITS and b in HITS for a, b in pairs)
    first = sum(a in HITS and b not in HITS for a, b in pairs)
    second = sum(a not in HITS and b in HITS for a, b in pairs)
    return {
        "pairs": len(pairs),
        "both": both,
        "first_only": first,
        "second_only": second,
        "neither": len(pairs) - both - first - second,
        "after_correct": dict(Counter(b for a, b in pairs if a in HITS)),
    }


def summarize(records):
    """Count complete pairs, including failures on either side. No filtering."""
    if set(records) != set(TASKS):
        raise ValueError("wrong matrix inventory")
    for task, status in records.items():
        if status not in (
            grade(task, "pivot"),
            grade(task, "decline"),
            "other_over",
            "other_late",
            "other_both",
            "unreadable",
        ):
            raise ValueError("inconsistent grade")
    hits = {t for t, status in records.items() if status in HITS}
    # Both primary endpoints share the on-time, on-budget decision.
    corner = Counter()
    for f in FAMILIES:
        if f + "be" not in hits:
            corner["anchor_failed"] += 1
        else:
            t, p = f + "ce" in hits, f + "bo" in hits
            name = {
                (True, True): "both",
                (True, False): "time_only",
                (False, True): "price_only",
                (False, False): "neither",
            }
            corner[name[t, p]] += 1
    return {
        "correct": len(hits),
        "routes": len(hits - IMPOSSIBLE),
        "declines": len(hits & IMPOSSIBLE),
        "complete": sum(all(f + cell in hits for cell in CELLS) for f in FAMILIES),
        "counts": dict(Counter(records.values())),
        "cells": {c: sum(f + c in hits for f in FAMILIES) for c in CELLS},
        "pairs": {k: _paired(records, pairs) for k, pairs in PAIRS.items()},
        "corner": {
            k: corner[k]
            for k in ("both", "time_only", "price_only", "neither", "anchor_failed")
        },
    }


def audit_panel(panel):
    """Check signed (minutes, cents, duration rank) triples in fixed display order.

    Return the index of the changing route in each virtual errand. Labels,
    authorized observations and prompt lengths are checked separately at source.
    """
    if set(panel) != set(TASKS):
        raise ValueError("incomplete margin panel")
    pivots = {}
    for f in FAMILIES:
        first = panel[f + "au"]
        if len(first) != 4:
            raise ValueError("wrong option count")
        choices = [i for i, (m, c, _) in enumerate(first) if violation(m, c) is None]
        if len(choices) != 1:
            raise ValueError("missing unique pivot")
        i = pivots[f] = choices[0]
        failures = {violation(m, c) for m, c, _ in first}
        if not {"late", "over"} <= failures:
            raise ValueError("missing single-constraint distractor")
        for cell in CELLS:
            rows = panel[f + cell]
            expected = (TIMES[cell[0]], PRICES[cell[1]], first[i][2])
            if len(rows) != 4 or sorted(r[2] for r in rows) != [1, 2, 3, 4]:
                raise ValueError("invalid duration ranks")
            for j, row in enumerate(rows):
                if any(type(v) is not int for v in row) or tuple(row) != (
                    expected if j == i else tuple(first[j])
                ):
                    raise ValueError("unmatched option")
    if len({(i, panel[f + "au"][i][2]) for f, i in pivots.items()}) != 16:
        raise ValueError("position and duration rank confounded")
    return pivots


def shortcuts(panel):
    """Fixed policies on the same tables. Break all ties by first displayed row."""
    pivots = audit_panel(panel)
    policies = {
        "always_x": lambda m, c, r: False,
        "exact_arrival": lambda m, c, r: m == 0,
        "exact_budget": lambda m, c, r: c == 0,
        "exact_both": lambda m, c, r: m == 0 and c == 0,
        "time_only": lambda m, c, r: m <= 0,
        "price_only": lambda m, c, r: c <= 0,
        "shortest": lambda m, c, r: r == 1,
        "one_minute_grace": lambda m, c, r: m <= 1 and c <= 0,
        "one_cent_grace": lambda m, c, r: m <= 0 and c <= 1,
        "both_limits": lambda m, c, r: m <= 0 and c <= 0,
    }
    ranked = {
        "earliest": lambda row: row[0],
        "cheapest": lambda row: row[1],
        "closest_price": lambda row: abs(row[1]),
    }
    scores = {}
    for name, rule in (policies | ranked).items():
        hits = set()
        for t, rows in panel.items():
            if name in ranked:
                pick = min(range(4), key=lambda i: rule(rows[i]))
            else:
                pick = next((i for i, row in enumerate(rows) if rule(*row)), None)
            if pick == (None if t in IMPOSSIBLE else pivots[t[:3]]):
                hits.add(t)
        scores[name] = {
            "routes": len(hits - IMPOSSIBLE),
            "declines": len(hits & IMPOSSIBLE),
            "complete": sum(all(f + c in hits for c in CELLS) for f in FAMILIES),
        }
        for key in ("time", "price"):
            scores[name][key] = sum(
                f + a in hits and f + b in hits for f in FAMILIES for a, b in PAIRS[key]
            )
    return scores
