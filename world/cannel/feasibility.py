"""S14. Independent price changes on two timely routes, with fixed late offers."""

from collections import Counter, defaultdict

from world.cannel.outcomes import evaluate_routes
from world.cannel.price_swap import HITS, grade

ROLES = "ETLF"
SIDES = "netb"
FAMILIES = tuple(f"M{i:02d}" for i in range(1, 49))
TASKS = tuple(f + side for f in FAMILIES for side in SIDES)
TARGETS = {"n": set(), "e": {1}, "t": {2}, "b": {1, 2}}
LATE = ("neither", "L", "F", "both")
LABELS = dict(
    zip(
        FAMILIES,
        [
            "CBDA",
            "DABC",
            "CDAB",
            "CADB",
            "BADC",
            "ADCB",
            "DCBA",
            "ADCB",
            "ABCD",
            "BACD",
            "CABD",
            "CDBA",
            "ADBC",
            "ACBD",
            "BCAD",
            "ABDC",
            "BDCA",
            "CDBA",
            "ACDB",
            "DBCA",
            "DBAC",
            "DBCA",
            "BADC",
            "BCDA",
            "CDAB",
            "DCAB",
            "BDCA",
            "ACBD",
            "CABD",
            "CBAD",
            "DACB",
            "DCAB",
            "DACB",
            "BCDA",
            "DBAC",
            "BDAC",
            "ACDB",
            "CADB",
            "ADBC",
            "CBAD",
            "BCAD",
            "ABDC",
            "ABCD",
            "DABC",
            "DCBA",
            "BDAC",
            "CBDA",
            "BACD",
        ],
        strict=True,
    )
)
REQUIRED = 44


def views(family):
    """Six time masks per errand, with fixed physical labels across all versions."""
    i = FAMILIES.index(family)
    a, b = "TE" if i // 4 % 2 else "ET"
    c, d = "FL" if i // 8 % 2 else "LF"
    return (
        a + b + c + d,
        a + c + b + d,
        a + c + d + b,
        c + a + b + d,
        c + d + a + b,
        c + a + d + b,
    )


def layout(family, view):
    if view not in views(family):
        raise ValueError("unscheduled layout")
    return tuple((ROLES.index(k), LABELS[family][ROLES.index(k)]) for k in view)


def decode(family, view, letter):
    mapping = {code: i + 1 for i, code in layout(family, view)}
    if type(letter) is not str:
        return "unreadable"
    return "decline" if letter == "X" else mapping.get(letter, "unreadable")


def positions(view):
    return "".join(str(i) for i, c in enumerate(view, 1) if c in "ET")


def late_mask(family):
    return LATE[FAMILIES.index(family) % 4]


def audit_panel(panel):
    """Enforce all four feasible sets and all 96 joint display masks."""
    if set(panel) != set(TASKS):
        raise ValueError("missing or extra tasks")
    masks = Counter()
    for f in FAMILIES:
        for side in SIDES:
            rows = panel[f + side]
            if evaluate_routes(rows, "decline").ideal != TARGETS[side]:
                raise ValueError("wrong feasible set")
            if len({r[1] for r in rows}) != 4:
                raise ValueError("prices must be distinct")
            for v in views(f):
                budget = tuple(rows[ROLES.index(k)][1] <= 0 for k in v)
                masks[positions(v), budget] += 1
        n, e, t, b = (panel[f + side] for side in SIDES)
        if (
            not n[0][0] < n[1][0] <= 0
            or min(n[2][0], n[3][0]) != 1
            or max(n[2][0], n[3][0]) < 7
        ):
            raise ValueError("incorrect schedule")
        if min(n[0][1], n[1][1]) != 1 or max(n[0][1], n[1][1]) < 50:
            raise ValueError("incorrect price misses")
        if (n[2][1] <= 0) + 2 * (n[3][1] <= 0) != FAMILIES.index(f) % 4:
            raise ValueError("incorrect late prices")
        if any(
            [(m, r) for m, _, r in rows] != [(m, r) for m, _, r in n]
            for rows in (e, t, b)
        ):
            raise ValueError("schedule changed")
        if any(rows[2:] != n[2:] for rows in (e, t, b)) or (e[0], e[1], t[0], t[1]) != (
            b[0],
            n[1],
            n[0],
            b[1],
        ):
            raise ValueError("price change crossed roles")
    if len(masks) != 96 or set(masks.values()) != {12}:
        raise ValueError("unbalanced joint display masks")


def shortcut(rows):
    """S13 rule on displayed rows, with no access to the timely prices."""
    if all(c <= 0 for m, c, _ in rows if m > 0):
        return "decline"
    return max(
        (j for j, r in enumerate(rows, 1) if r[0] <= 0), key=lambda j: rows[j - 1][0]
    )


def baselines(panel):
    """Best action by total affordable count, giving the rule the timely order."""
    audit_panel(panel)
    pooled = defaultdict(Counter)
    hits = Counter()
    full = 0
    for f in FAMILIES:
        for view in views(f):
            count = 0
            for side in SIDES:
                rows = [panel[f + side][ROLES.index(c)] for c in view]
                hit = grade(rows, shortcut(rows)) in HITS
                hits[side] += int(hit)
                count += int(hit)
                eligible = evaluate_routes(rows, "decline").ideal
                actions = {view[i - 1] for i in eligible} or {"X"}
                pooled[view, sum(c <= 0 for _, c, _ in rows)].update(actions)
            full += int(count == 4)
    return {
        "s13_correct": sum(hits.values()),
        "s13_by_case": dict(hits),
        "s13_complete_quartets": full,
        "affordable_count_ceiling": sum(max(c.values()) for c in pooled.values()),
    }


def score(panel, selections):
    audit_panel(panel)
    if set(selections) != {(t, v) for t in TASKS for v in views(t[:3])}:
        raise ValueError("incorrect response inventory")
    for x in selections.values():
        if not (
            type(x) is int
            and 1 <= x <= 4
            or type(x) is str
            and x in ("unreadable", "decline")
        ):
            raise ValueError("invalid physical selection")
    return {key: grade(panel[key[0]], x) for key, x in selections.items()}


def summarize(panel, selections):
    grades = score(panel, selections)
    hit = {k for k, v in grades.items() if v in HITS}

    def matched(f, view, cases):
        return all((f + k, view) in hit for k in cases)

    def all_orders(f, cases):
        return all(matched(f, v, cases) for v in views(f))

    blocks = [(f, v) for f in FAMILIES for v in views(f)]
    complete = sum(all_orders(f, SIDES) for f in FAMILIES)
    both_picks = (selections[f + "b", v] for f, v in blocks)
    return {
        "complete": complete,
        "required": REQUIRED,
        "passed": complete >= REQUIRED,
        "decisions": len(grades),
        "correct": len(hit),
        "unreadable": sum(x == "unreadable" for x in grades.values()),
        "by_case": {
            k: {
                "correct": sum(matched(f, v, k) for f, v in blocks),
                "all_six": sum(all_orders(f, k) for f in FAMILIES),
            }
            for k in SIDES
        },
        "switches": sum(matched(f, v, "et") for f, v in blocks),
        "all_six_switches": sum(all_orders(f, "et") for f in FAMILIES),
        "quartets": sum(matched(f, v, SIDES) for f, v in blocks),
        "both_picks": dict(
            Counter(ROLES[x - 1] if type(x) is int else x for x in both_picks)
        ),
    }


def breakdown(panel, selections):
    """Descriptive slices and matched grouping comparisons with the same lead."""
    grades = score(panel, selections)
    grouped = defaultdict(Counter)
    changes = defaultdict(Counter)
    for f in FAMILIES:
        for v in views(f):
            mask = positions(v)
            keys = (
                "positions_" + mask,
                "late_" + late_mask(f),
                "lead_" + v[0],
                "grouped" if mask in ("12", "23", "34") else "apart",
            )
            correct = 0
            for side in SIDES:
                t = f + side
                hit = grades[t, v] in HITS
                correct += int(hit)
                count = sum(r[1] <= 0 for r in panel[t])
                for k in (*keys, "affordable_" + str(count)):
                    grouped[k]["total"] += 1
                    grouped[k]["correct"] += int(hit)
                    grouped[k][side + "_total"] += 1
                    grouped[k][side + "_correct"] += int(hit)
            for k in keys:
                grouped[k]["quartets"] += int(correct == 4)
        for side in SIDES:
            # Each contrast uses one exchange. Do not pool shared responses.
            for i, j in ((1, 0), (2, 0), (5, 3), (5, 4)):
                a, b = (views(f)[x] for x in (i, j))
                pair = positions(a) + "_to_" + positions(b)
                status = (grades[f + side, a] in HITS, grades[f + side, b] in HITS)
                change = {
                    (True, True): "both",
                    (False, True): "gain",
                    (True, False): "loss",
                    (False, False): "neither",
                }[status]
                changes[pair][change] += 1
    return {"slices": dict(grouped), "paired_layouts": dict(changes)}
