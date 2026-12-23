"""S11 matched single swaps, with immutable option letters per physical route."""

from collections import Counter
from itertools import permutations, product
from math import comb

from world.cannel import position

ROLES = "ETLF"
FAMILIES = tuple(f"U{i:02d}" for i in range(1, 13))
TASKS = tuple(f + s for f in FAMILIES for s in "ab")
VIEWS = tuple("".join(p) for p in permutations(ROLES))
FIRST = tuple(v for v in VIEWS if v[0] == "E")
LABELS = dict(
    zip(
        FAMILIES,
        [
            "DCBA",
            "ACDB",
            "CBDA",
            "DACB",
            "BCAD",
            "BADC",
            "BDCA",
            "DBAC",
            "CABD",
            "ADBC",
            "ABCD",
            "CDAB",
        ],
        strict=True,
    )
)


def layout(family, view):
    """Read the physical row order and attach each row's permanent label."""
    if family not in FAMILIES or view not in VIEWS:
        raise ValueError("unknown family or view")
    return tuple((ROLES.index(k), LABELS[family][ROLES.index(k)]) for k in view)


def decode(family, view, letter):
    """Return a one-based physical selection, an unavailable answer or a failure."""
    lookup = {code: i + 1 for i, code in layout(family, view)}
    if type(letter) is not str:
        return "unreadable"
    return "decline" if letter == "X" else lookup.get(letter, "unreadable")


def exchange(view, left, right):
    """Exchange only the two specified physical identities in a valid order."""
    if (
        view not in VIEWS
        or left not in tuple(ROLES)
        or right not in tuple(ROLES)
        or left == right
    ):
        raise ValueError("expected two distinct routes in a complete view")
    return view.translate(str.maketrans(left + right, right + left))


def audit_panel(panel):
    """Reuse S10's fixed four-route contract under anonymous, local family IDs."""
    if set(panel) != set(TASKS):
        raise ValueError("wrong table inventory")
    position.audit_panel(
        {old: panel[new] for old, new in zip(position.TASKS, TASKS, strict=True)}
    )


def score(panel, selections):
    audit_panel(panel)
    if set(selections) != set(product(TASKS, VIEWS)):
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
    return {
        (t, v): position.grade(panel[t], pick) for (t, v), pick in selections.items()
    }


def _primary(deltas, first, other):
    positive = sum(d > 0 for d in deltas)
    negative = sum(d < 0 for d in deltas)
    n = positive + negative
    p = sum(comb(n, i) for i in range(positive, n + 1)) / 2**n
    # Flip entire family contrasts together, including zero contrasts.
    tail = sum(
        sum(d * s for d, s in zip(deltas, signs, strict=True)) >= first - other
        for signs in product((-1, 1), repeat=len(deltas))
    )
    return {
        "first": first,
        "other": other,
        "positive": positive,
        "negative": negative,
        "tied": len(deltas) - n,
        "p": p,
        "replicated": first > other and p <= 0.05,
        "flip_tail": tail,
        "flip_total": 2 ** len(deltas),
    }


def summarize(panel, selections):
    """Use each presentation once per table. Test the matched timely swap only."""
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
            "picked_first_b": sum(
                selections[f + "b", v] == ROLES.index(v[0]) + 1 for f, v in pairs
            ),
            "unreadable": sum(
                selections[f + s, v] == "unreadable" for f, v in pairs for s in "ab"
            ),
        }

    first = {r: group(FAMILIES, [v for v in VIEWS if v[0] == r]) for r in ROLES}
    deltas = [
        sum(
            (selections[f + "b", v] == 1)
            - (selections[f + "b", exchange(v, "E", "T")] == 1)
            for v in FIRST
        )
        for f in FAMILIES
    ]
    return {
        "first": first,
        "positions": {
            str(i + 1): group(FAMILIES, [v for v in VIEWS if v[i] == "E"])
            for i in range(4)
        },
        "total": group(FAMILIES, VIEWS),
        "primary": _primary(deltas, first["E"]["early_b"], first["T"]["early_b"]),
        "complete": sum(group([f], VIEWS)["both"] == 24 for f in FAMILIES),
    }


def paired(panel, selections):
    """Match exact two-row exchanges, then independently reverse the bystanders.

    Only compare both orders of the untouched routes once for each fixed pair
    of focal positions. Reuse the observations across partners without pooling.
    """
    score(panel, selections)

    def name(t, v):
        k = selections[t, v]
        if k == "decline":
            return "X"
        return ROLES[k - 1] if type(k) is int else "unreadable"

    out = {}
    for partner in "TLF":
        left, right = [r for r in ROLES if r not in ("E", partner)]
        transitions = {str(j): Counter() for j in (2, 3, 4)}
        reversal = {k: Counter() for k in ("earliest_first", "partner_first")}
        for f, v in product(FAMILIES, FIRST):
            w = exchange(v, "E", partner)
            j = str(v.index(partner) + 1)
            transitions[j][name(f + "b", v) + "_to_" + name(f + "b", w)] += 1
            if v.index(left) > v.index(right):
                continue
            for key, view in (("earliest_first", v), ("partner_first", w)):
                alt = exchange(view, left, right)
                rec = reversal[key]
                rec["pairs"] += 1
                for side in "ab":
                    x, y = name(f + side, view), name(f + side, alt)
                    rec["changed_" + side] += x != y
                    if side == "b":
                        rec["early_both"] += x == y == "E"
                        rec["early_one"] += (x == "E") != (y == "E")
                        rec["decline_both"] += x == y == "X"
        out[partner] = {
            "swaps": {j: dict(c) for j, c in transitions.items()},
            "bystanders": {k: dict(c) for k, c in reversal.items()},
        }
    return out
