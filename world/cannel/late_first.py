"""S13. One shared late-first baseline and two ways to group timely routes."""

from collections import Counter
from itertools import product

from world.cannel import adjacency, position
from world.cannel.price_swap import grade

ROLES = "ETLF"
FAMILIES = tuple(f"K{i:02d}" for i in range(1, 49))
TASKS = tuple(f + s for f in FAMILIES for s in "ab")
ARMS = ("separated", "middle", "end")
LABELS = dict(
    zip(
        FAMILIES,
        [
            "CDBA",
            "CBAD",
            "ABDC",
            "DBCA",
            "BDAC",
            "ACBD",
            "CADB",
            "DABC",
            "BACD",
            "ADCB",
            "DCAB",
            "BCDA",
            "CBDA",
            "BADC",
            "ACDB",
            "DACB",
            "DBAC",
            "BDCA",
            "CDAB",
            "ADBC",
            "CABD",
            "ABCD",
            "BCAD",
            "DCBA",
            "ABCD",
            "DBAC",
            "BADC",
            "DCBA",
            "BDCA",
            "DACB",
            "CDAB",
            "ADBC",
            "CABD",
            "CBDA",
            "BCAD",
            "ACDB",
            "CBAD",
            "ABDC",
            "CDBA",
            "BACD",
            "DABC",
            "BCDA",
            "ADCB",
            "ACBD",
            "DCAB",
            "CADB",
            "BDAC",
            "DBCA",
        ],
        strict=True,
    )
)


def triples(family):
    """Positions 2+4, 2+3, 3+4 with the same lead and same timely order."""
    if family not in LABELS:
        raise ValueError("unknown errand")
    return tuple(
        (lead + x + other + y, lead + x + y + other, lead + other + x + y)
        for (lead, other), (x, y) in product(("LF", "FL"), ("ET", "TE"))
    )


def views(family):
    return tuple(v for group in triples(family) for v in group)


def layout(family, view):
    """Zero-based physical route index and option letter in display order."""
    if view not in views(family):
        raise ValueError("unscheduled presentation")
    return tuple((ROLES.index(k), LABELS[family][ROLES.index(k)]) for k in view)


def decode(family, view, letter):
    """Return the one-based physical route, a decline or unreadable."""
    by_letter = {c: i + 1 for i, c in layout(family, view)}
    if type(letter) is not str:
        return "unreadable"
    return "decline" if letter == "X" else by_letter.get(letter, "unreadable")


def audit_panel(panel):
    """Require the same real route and margin contract in all four blocks."""
    if set(panel) != set(TASKS):
        raise ValueError("incorrect set of tasks")
    n = len(position.TASKS)
    for i in range(0, len(TASKS), n):
        position.audit_panel(
            dict(zip(position.TASKS, (panel[k] for k in TASKS[i : i + n]), strict=True))
        )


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
    return {(t, v): grade(panel[t], k) for (t, v), k in selections.items()}


def _hits(panel, selections):
    return {
        k
        for k, v in score(panel, selections).items()
        if v in ("correct_route", "correct_x")
    }


def _changes(hits, groups, i):
    # S12 takes the intervention first. Both interventions reuse the SAME baseline.
    return {
        name: adjacency._paired(
            hits, (((f + side, g[i]), (f + side, g[0])) for f, g in groups)
        )
        for name, side in (("choices", "a"), ("declines", "b"))
    }


def summarize(panel, selections):
    """A joint claim requires success for both placements on the same errands."""
    hits = _hits(panel, selections)
    groups = [(f, g) for f in FAMILIES for g in triples(f)]

    def display(i):
        slots = [(f, g[i]) for f, g in groups]
        return {
            "tables_per_version": len(slots),
            "routes": sum((f + "a", v) in hits for f, v in slots),
            "declines": sum((f + "b", v) in hits for f, v in slots),
            "both": sum(all((f + side, v) in hits for side in "ab") for f, v in slots),
            "picked_first_b": sum(
                selections[f + "b", v] == ROLES.index(v[0]) + 1 for f, v in slots
            ),
            "unreadable": sum(
                selections[f + side, v] == "unreadable"
                for f, v in slots
                for side in "ab"
            ),
            "complete": sum(
                all((f + side, g[i]) in hits for g in triples(f) for side in "ab")
                for f in FAMILIES
            ),
        }

    def compare(i):
        rows = _changes(hits, groups, i)
        deltas = [
            sum(
                ((f + "b", g[i]) in hits) - ((f + "b", g[0]) in hits)
                for g in triples(f)
            )
            for f in FAMILIES
        ]
        rows["test"] = adjacency._primary(deltas, rows["choices"]["losses"])
        return rows

    contrasts = {ARMS[i]: compare(i) for i in (1, 2)}
    return {
        **{name: display(i) for i, name in enumerate(ARMS)},
        "comparisons": contrasts,
        "generalized": all(v["test"]["replicated"] for v in contrasts.values()),
        "improved_without_route_loss": all(
            v["test"]["improved_without_route_loss"] for v in contrasts.values()
        ),
        "complete": sum(
            all((f + side, v) in hits for side in "ab" for v in views(f))
            for f in FAMILIES
        ),
    }


def breakdown(panel, selections):
    """Descriptive matched changes and answer patterns in the four triples."""
    hits = _hits(panel, selections)
    strata = {}
    patterns = {side: Counter() for side in "ab"}
    disagreements = Counter()
    for f in FAMILIES:
        for g in triples(f):
            v = g[0]
            minutes = panel[f + "b"][ROLES.index(v[0])][0]
            for key in (
                "lead_" + v[0],
                "timely_" + v[1] + v[3],
                "one_minute" if minutes == 1 else "larger_delay",
            ):
                strata.setdefault(key, []).append((f, g))
            for side in "ab":
                t = f + side
                pattern = "".join("1" if (t, arm) in hits else "0" for arm in g)
                patterns[side][pattern] += 1
                disagreements[side] += int(selections[t, g[1]] != selections[t, g[2]])
    return {
        "strata": {
            key: {ARMS[i]: _changes(hits, groups, i) for i in (1, 2)}
            for key, groups in strata.items()
        },
        "correctness_patterns": patterns,
        "grouped_decision_disagreements": disagreements,
    }
