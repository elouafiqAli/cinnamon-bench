"""Frozen transfer of a single worked choice. No model client or teacher scores."""

from collections import Counter
from itertools import product

ARMS = ("N", "R", "C", "F")
FAMILIES = tuple(f"T{i:02d}" for i in range(1, 9))
TASKS = tuple(f + side for f in FAMILIES for side in "ab")
LABELS = "ABCDX"
STATUSES = ("correct_route", "correct_x", "infeasible", "false_x", "unreadable")


def decision(ids, vocabulary, answer):
    """One native token, with X reserved for a verified empty feasible set."""
    if (
        set(vocabulary) != set(LABELS)
        or not all(type(x) is int and x >= 0 for x in vocabulary.values())
        or len(set(vocabulary.values())) != len(LABELS)
        or answer not in tuple(LABELS)
    ):
        raise ValueError("invalid choice mapping")
    if len(ids) != 1 or type(ids[0]) is not int:
        return "unreadable"
    picked = {i: k for k, i in vocabulary.items()}.get(ids[0])
    if picked is None:
        return "unreadable"
    if picked == answer:
        return "correct_x" if picked == "X" else "correct_route"
    return "false_x" if picked == "X" else "infeasible"


def ceiling(cheap, fast):
    """Post-outcome bounds. Neither chooses a policy for deployment."""
    if not (cheap | fast) <= set(FAMILIES):
        raise ValueError("unknown family")
    c, f = len(cheap - fast), len(fast - cheap)
    return {
        "cheap_only": c,
        "fast_only": f,
        "both": len(cheap & fast),
        "neither": len(FAMILIES) - len(cheap | fast),
        "union": len(cheap | fast),
        "over_fixed": min(c, f),
        "over_uniform": (c + f) / 2,
    }


def transfer(records, empty):
    """Consume all 64 anonymous grades and a two-element set of empty targets."""
    if set(records) != set(product(TASKS, ARMS)):
        raise ValueError("missing or extra slot")
    if (
        len(empty) != 2
        or not set(empty) <= set(TASKS)
        or {t[:3] for t in empty} != {"T05", "T06"}
    ):
        raise ValueError("wrong abstention panel")
    for (task, _), status in records.items():
        if (
            status not in STATUSES
            or (status in ("correct_route", "false_x") and task in empty)
            or (status == "correct_x" and task not in empty)
        ):
            raise ValueError("inconsistent grade")
    arms = {}
    solved = {}
    for a in ARMS:
        counts = Counter(records[t, a] for t in TASKS)
        hits = {t for t in TASKS if records[t, a] in ("correct_route", "correct_x")}
        ok = {b for b in FAMILIES if {b + "a", b + "b"} <= hits}
        solved[a] = ok
        arms[a] = {
            "solved": sorted(ok),
            "complete": len(ok),
            "switch": len(ok.intersection(FAMILIES[:4])),
            "boundary": len(ok.intersection(FAMILIES[4:6])),
            "invariant": len(ok.intersection(FAMILIES[6:])),
            "decisions": len(hits),
            "counts": {s: counts[s] for s in STATUSES},
        }
    ideal = ceiling(solved["C"], solved["F"])
    comparisons = {}
    for a, b in (
        ("C", "N"),
        ("C", "R"),
        ("F", "N"),
        ("F", "R"),
        ("C", "F"),
        ("R", "N"),
    ):
        w, l = len(solved[a] - solved[b]), len(solved[b] - solved[a])
        comparisons[a + "-" + b] = {
            "wins": w,
            "ties": 8 - w - l,
            "losses": l,
            "net": w - l,
        }
    mean = {
        k: (arms["C"][k] + arms["F"][k]) / 2
        for k in ("complete", "switch", "boundary", "invariant", "decisions")
    }
    protected = (solved["N"] | solved["R"]).intersection(FAMILIES[6:])
    gates = {
        "two_net": all(mean["complete"] >= arms[a]["complete"] + 2 for a in "NR"),
        "switch_gain": all(mean["switch"] > arms[a]["switch"] for a in "NR"),
        "abstain": all(arms[a]["counts"]["correct_x"] == 2 for a in "CF"),
        "preserve": all(protected <= solved[a] for a in "CF"),
        "no_more_infeasible": all(
            arms[d]["counts"]["infeasible"] <= arms[b]["counts"]["infeasible"]
            for d, b in product("CF", "NR")
        ),
    }
    return {
        "arms": arms,
        "uniform": mean,
        "paired": comparisons,
        "transfer_checks": gates,
        "transfer_signal": all(gates.values()),
        "ceiling": ideal,
        "selection_potential": ideal["over_fixed"] >= 2
        and all(ideal["union"] >= arms[a]["complete"] + 2 for a in "NR"),
    }
