"""S12. Matched single swaps between adjacent and separated timely routes."""

from collections import Counter
from math import comb

from world.cannel import position
from world.cannel.price_swap import grade

ROLES = "ETLF"
FAMILIES = tuple(f"J{i:02d}" for i in range(1, 37))
TASKS = tuple(f + s for f in FAMILIES for s in "ab")
MASK = "101010011010011100101001111101000100"
LABELS = dict(
    zip(
        FAMILIES,
        [
            "BCAD",
            "ACDB",
            "ABCD",
            "ADBC",
            "CDAB",
            "BDCA",
            "DBAC",
            "DCBA",
            "CABD",
            "CBDA",
            "BADC",
            "DACB",
            "ACBD",
            "DCAB",
            "CBAD",
            "ABDC",
            "DABC",
            "CADB",
            "CDBA",
            "BCDA",
            "BACD",
            "DBCA",
            "BDAC",
            "ADCB",
            "DACB",
            "BCAD",
            "CABD",
            "ADBC",
            "BDCA",
            "CDAB",
            "BADC",
            "DBAC",
            "ACDB",
            "ABCD",
            "CBDA",
            "DCBA",
        ],
        strict=True,
    )
)


def pairs(family):
    """Adjacent first in each pair. Switch only slot two and a late row."""
    if family not in LABELS:
        raise ValueError("unknown family")
    target = "L" if MASK[FAMILIES.index(family)] == "0" else "F"
    out = []
    for view in ("ETLF", "ETFL", "TELF", "TEFL"):
        partner = target if view[0] == "E" else ("F" if target == "L" else "L")
        changed = list(view)
        j = view.index(partner)
        changed[1], changed[j] = changed[j], changed[1]
        out.append((view, "".join(changed)))
    return tuple(out)


def views(family):
    return tuple(v for pair in pairs(family) for v in pair)


def layout(family, view):
    """Zero-based physical row indices and immutable labels in displayed order."""
    if view not in views(family):
        raise ValueError("unscheduled presentation")
    return tuple((ROLES.index(k), LABELS[family][ROLES.index(k)]) for k in view)


def decode(family, view, letter):
    """Convert one output token to a one-based physical choice."""
    lookup = {code: i + 1 for i, code in layout(family, view)}
    if type(letter) is not str:
        return "unreadable"
    return "decline" if letter == "X" else lookup.get(letter, "unreadable")


def audit_panel(panel):
    """Validate each balanced block against the original four-route contract."""
    if set(panel) != set(TASKS):
        raise ValueError("wrong inventory")
    n = len(position.TASKS)
    for start in range(0, len(TASKS), n):
        block = TASKS[start : start + n]
        position.audit_panel(
            {old: panel[new] for old, new in zip(position.TASKS, block, strict=True)}
        )
    # Schedule assignment and major boundary factors are crossed.
    for i, j in ((0, 1), (2, 0)):
        counts = Counter(
            (MASK[k], panel[f + "a"][i][j] == 1) for k, f in enumerate(FAMILIES)
        )
        if len(counts) != 4 or set(counts.values()) != {9}:
            raise ValueError("unbalanced schedule and violation sizes")


def score(panel, selections):
    audit_panel(panel)
    if set(selections) != {(t, v) for t in TASKS for v in views(t[:3])}:
        raise ValueError("wrong presentation inventory")
    if any(
        not (
            type(k) is int
            and 1 <= k <= 4
            or type(k) is str
            and k in ("decline", "unreadable")
        )
        for k in selections.values()
    ):
        raise ValueError("invalid physical response")
    return {(t, v): grade(panel[t], pick) for (t, v), pick in selections.items()}


def _paired(hits, matched):
    """Matched differences use separated as baseline."""
    changes = Counter((a in hits, s in hits) for a, s in matched)
    gains = changes[True, False]
    losses = changes[False, True]
    return {
        "both": changes[True, True],
        "gains": gains,
        "losses": losses,
        "neither": changes[False, False],
        "net": gains - losses,
    }


def _primary(deltas, losses):
    positive = sum(d > 0 for d in deltas)
    negative = sum(d < 0 for d in deltas)
    n = positive + negative
    p = sum(comb(n, i) for i in range(positive, n + 1)) / 2**n
    observed = sum(deltas)
    # Group equal sums instead of enumerating all 2**36 sign configurations.
    weights = Counter({0: 1})
    for d in deltas:
        out = Counter()
        for total, weight in weights.items():
            out[total + d] += weight
            out[total - d] += weight
        weights = out
    passed = observed > 0 and p <= 0.05
    return {
        "positive": positive,
        "negative": negative,
        "tied": len(deltas) - n,
        "p": p,
        "replicated": passed,
        "improved_without_route_loss": passed and losses == 0,
        "flip_tail": sum(w for x, w in weights.items() if x >= observed),
        "flip_total": sum(weights.values()),
    }


def summarize(panel, selections):
    """Primary test on 36 independent errand differences, with ties reported."""
    grades = score(panel, selections)
    hits = {key for key, v in grades.items() if v in ("correct_route", "correct_x")}

    def group(index):
        slots = [(f, a[index]) for f in FAMILIES for a in pairs(f)]
        return {
            "pairs": len(slots),
            "routes": sum((f + "a", v) in hits for f, v in slots),
            "declines": sum((f + "b", v) in hits for f, v in slots),
            "early_a": sum(selections[f + "a", v] == 1 for f, v in slots),
            "early_b": sum(selections[f + "b", v] == 1 for f, v in slots),
            "both": sum(all((f + side, v) in hits for side in "ab") for f, v in slots),
            "picked_first_b": sum(
                selections[f + "b", v] == ROLES.index(v[0]) + 1 for f, v in slots
            ),
            "unreadable": sum(
                selections[f + side, v] == "unreadable"
                for f, v in slots
                for side in "ab"
            ),
        }

    def endpoint(side):
        return _paired(
            hits,
            (((f + side, a), (f + side, b)) for f in FAMILIES for a, b in pairs(f)),
        )

    deltas = [
        sum(((f + "b", a) in hits) - ((f + "b", b) in hits) for a, b in pairs(f))
        for f in FAMILIES
    ]
    choices = endpoint("a")
    return {
        "adjacent": group(0),
        "separated": group(1),
        "choices": choices,
        "declines": endpoint("b"),
        "primary": _primary(deltas, choices["losses"]),
        "complete": sum(
            all((f + s, v) in hits for s in "ab" for v in views(f)) for f in FAMILIES
        ),
    }


def breakdown(panel, selections):
    """Secondary slices of the same pairs. Include both directions of change."""
    grades = score(panel, selections)
    hits = {k for k, v in grades.items() if v in ("correct_route", "correct_x")}
    strata = {}
    for f in FAMILIES:
        for a, b in pairs(f):
            j = b.index(a[1])
            keys = (
                "lead_" + a[0],
                "destination_" + str(j + 1),
                "traded_" + b[1],
                "earliest_cent" if panel[f + "b"][0][1] == 1 else "earliest_large",
            )
            for k in keys:
                strata.setdefault(k, []).append((f, a, b))
    return {
        k: {
            name: _paired(hits, (((f + side, a), (f + side, b)) for f, a, b in rows))
            for name, side in (("choices", "a"), ("declines", "b"))
        }
        for k, rows in strata.items()
    }
