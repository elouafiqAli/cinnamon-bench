"""S10. Rotate four displayed routes independently of the letter assignment."""

from collections import Counter
from itertools import permutations, product
from math import comb

from world.cannel.outcomes import evaluate_routes
from world.cannel.price_swap import grade

FAMILIES = tuple(f"R{i:02d}" for i in range(1, 13))
TASKS = tuple(f + s for f in FAMILIES for s in "ab")
POSITIONS = "1234"
LETTERS = "ABCD"
VIEWS = tuple(p + l for p, l in product(POSITIONS, LETTERS))
ORDERS = tuple(permutations((1, 2, 3)))
LETTER_ORDERS = (0, 2, 4, 1, 4, 2, 3, 5, 1, 5, 3, 0)


def layout(family, view):
    """Return (physical index, output letter) pairs in display order."""
    if family not in FAMILIES or view not in VIEWS:
        raise ValueError("unknown family or view")
    i = FAMILIES.index(family)
    order = (0, *ORDERS[i % 6])
    offsets = (0, *ORDERS[LETTER_ORDERS[i]])
    shift = int(view[0]) - 1
    code = LETTERS.index(view[1])
    return tuple(
        (k, LETTERS[(code + offsets[k]) % 4]) for k in order[-shift:] + order[:-shift]
    )


def decode(family, view, letter):
    """Map the model letter back to a one-based physical row for S7.5."""
    lookup = {code: i + 1 for i, code in layout(family, view)}
    if type(letter) is not str:
        return "unreadable"
    return "decline" if letter == "X" else lookup.get(letter, "unreadable")


def audit_panel(panel):
    """Canonical row order is earliest, other timely, trading late, fixed late."""
    if set(panel) != set(TASKS):
        raise ValueError("wrong table inventory")
    traps, ranks = Counter(), Counter()
    for f in FAMILIES:
        a, b = panel[f + "a"], panel[f + "b"]
        if (
            evaluate_routes(a, "decline").ideal != {2}
            or evaluate_routes(b, "decline").ideal
        ):
            raise ValueError("wrong feasible sets")
        e, t, l, fixed = a
        if not (e[0] < t[0] <= 0 < min(l[0], fixed[0]) and l[0] != fixed[0]):
            raise ValueError("wrong arrival order")
        if (
            len({r[1] for r in a}) != 4
            or min(e[1], l[1]) <= 0
            or max(t[1], fixed[1]) > 0
        ):
            raise ValueError("wrong prices")
        if (
            min(e[1], l[1]) != 1
            or max(e[1], l[1]) < 50
            or min(l[0], fixed[0]) != 1
            or max(l[0], fixed[0]) < 7
        ):
            raise ValueError("wrong violation sizes")
        if [tuple(row) for row in b] != [
            (m, a[k][1], rank) for (m, _, rank), k in zip(a, (0, 2, 1, 3), strict=True)
        ]:
            raise ValueError("only the two middle prices may change")
        traps[e[1] == 1, l[0] == 1] += 1
        ranks[e[2]] += 1
    if len(traps) != 4 or set(traps.values()) != {3} or set(ranks.values()) != {3}:
        raise ValueError("unbalanced near misses or duration ranks")


def score(panel, selections):
    """Require one one-based physical selection, decline or unreadable per slot."""
    audit_panel(panel)
    if set(selections) != set(product(TASKS, VIEWS)):
        raise ValueError("incomplete or unexpected decision")
    for pick in selections.values():
        if not (
            type(pick) is int
            and 1 <= pick <= 4
            or type(pick) is str
            and pick in ("decline", "unreadable")
        ):
            raise ValueError("unknown response")
    return {
        (t, v): grade(panel[t], selected) for (t, v), selected in selections.items()
    }


def _early_counts(selections):
    return [
        [sum(selections[f + "b", p + l] == 1 for l in LETTERS) for p in POSITIONS]
        for f in FAMILIES
    ]


def _primary(counts):
    signs = [3 * row[0] - sum(row[1:]) for row in counts]
    first = sum(row[0] for row in counts)
    later = sum(sum(row[1:]) for row in counts)
    positive = sum(x > 0 for x in signs)
    negative = sum(x < 0 for x in signs)
    n = positive + negative
    p = sum(comb(n, i) for i in range(positive, n + 1)) / 2**n
    return {
        "first": first,
        "later": later,
        "positive": positive,
        "negative": negative,
        "tied": len(counts) - n,
        "p": p,
        "replicated": 3 * first > later and p <= 0.05,
    }


def summarize(panel, selections):
    """Compute the locked sign test and descriptive paired counts."""
    grades = score(panel, selections)

    def group(families, views):
        pairs = list(product(families, views))
        a = [grades[f + "a", v] == "correct_route" for f, v in pairs]
        b = [grades[f + "b", v] == "correct_x" for f, v in pairs]
        return {
            "pairs": len(pairs),
            "routes": sum(a),
            "declines": sum(b),
            "early_a": sum(selections[f + "a", v] == 1 for f, v in pairs),
            "early_b": sum(selections[f + "b", v] == 1 for f, v in pairs),
            "both": sum(x and y for x, y in zip(a, b, strict=True)),
            "unreadable": sum(
                selections[f + s, v] == "unreadable" for f, v in pairs for s in "ab"
            ),
        }

    return {
        "positions": {p: group(FAMILIES, [p + l for l in LETTERS]) for p in POSITIONS},
        "letters": {l: group(FAMILIES, [p + l for p in POSITIONS]) for l in LETTERS},
        "cells": {v: group(FAMILIES, [v]) for v in VIEWS},
        "total": group(FAMILIES, VIEWS),
        "primary": _primary(_early_counts(selections)),
        "complete": sum(group([f], VIEWS)["both"] == 16 for f in FAMILIES),
    }


def position_reference(panel, selections):
    """Reference distribution if the four position blocks are exchangeable.

    Keep all four letters together. Within each errand any one position could
    be designated first. Sum the resulting earliest-route errors exactly.
    """
    score(panel, selections)
    counts = _early_counts(selections)
    observed = sum(row[0] for row in counts)
    weights = Counter({0: 1})
    for row in counts:
        updated = Counter()
        for subtotal, weight in weights.items():
            for value in row:
                updated[subtotal + value] += weight
        weights = updated
    return {
        "arrangements": sum(weights.values()),
        "at_least_observed": sum(w for x, w in weights.items() if x >= observed),
        "observed": observed,
    }
