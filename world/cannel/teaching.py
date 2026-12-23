"""Frozen teaching screen. One observation per family, regardless of draws."""

from collections import Counter
from itertools import product
from math import isfinite

from world.v2.methods import Logp, reachability

from .sprint import VIEWS

BLOCKS = tuple(f"B{i:02}" for i in range(1, 9))
CONDITIONS = ("ordinary", "privileged", "neutral")


def score(pairs):
    """Score the chosen path under the ordinary prefix, with one final stop."""
    logs = tuple(Logp(chosen, top) for chosen, top in pairs)
    if len(logs) < 2:
        raise ValueError("need a decision and a stop")
    return {
        "full": reachability(logs, 0.5, 1.0),
        "choice": reachability(logs[:1], 0.5, 1.0),
        "length": len(logs),
    }


def ranking(paths):
    """Compare two distinct physical paths on both score scales in every view."""
    if len(paths) > 2:
        raise ValueError("more than two feasible paths")
    if any(set(views) != set(VIEWS) for views in paths.values()):
        raise ValueError("unreconciled score")
    if len(paths) < 2:
        return {"eligible": False, "reason": "no_pair"}
    first, second = sorted(paths)
    a, b = paths[first], paths[second]
    if len({v["length"] for path in paths.values() for v in path.values()}) != 1:
        return {"eligible": False, "reason": "length"}
    checks = {}
    for metric in ("full", "choice"):
        if not all(
            isfinite(x[metric]) and 0 <= x[metric] <= 1
            for p in paths.values()
            for x in p.values()
        ):
            raise ValueError("invalid score")
        drift = max(
            abs(path["original"][metric] - path["repeat"][metric]) for path in (a, b)
        )
        margin = max(0.001, 4 * drift)
        gaps = [a[v][metric] - b[v][metric] for v in VIEWS]
        winner = (
            first if min(gaps) > margin else second if max(gaps) < -margin else None
        )
        checks[metric] = {
            "winner": winner,
            "drift": drift,
            "min_gap": min(map(abs, gaps)),
            "margin": margin,
        }
    h = checks["full"]["winner"]
    c = checks["choice"]["winner"]
    if not h or not c or h != c:
        reason = (
            "full_unstable" if not h else "choice_unstable" if not c else "disagree"
        )
        return {"eligible": False, "reason": reason, "checks": checks}
    return {
        "eligible": True,
        "H": h,
        "L": second if h == first else first,
        "checks": checks,
    }


def paired(pairs):
    """Wins, losses, joint successes and joint failures in a paired comparison."""
    observations = list(pairs)
    if not observations or not all(type(x) is bool for p in observations for x in p):
        raise ValueError("missing or nonbinary paired outcome")
    counts = Counter((x, y) for x, y in observations)
    wins, losses = counts[True, False], counts[False, True]
    return {
        "blocks": len(observations),
        "first": wins + counts[True, True],
        "second": losses + counts[True, True],
        "wins": wins,
        "losses": losses,
        "ties": len(observations) - wins - losses,
        "net": wins - losses,
    }


def source_screen(draws):
    if set(draws) != set(product(BLOCKS, CONDITIONS, range(1, 5))):
        raise ValueError("source coverage")
    counts = {}
    strata = {}
    for block in BLOCKS:
        row = {
            arm: sum(draws[block, arm, i]["strict"] for i in range(1, 5))
            for arm in CONDITIONS
        }
        counts[block] = row
        o, p, n = (row[arm] for arm in CONDITIONS)
        if o >= 3:
            strata[block] = "saturated"
        elif p == 0:
            strata[block] = "unsolved"
        elif p >= 2 and p > max(o, n):
            strata[block] = "potential"
        else:
            strata[block] = "unclear"
    contrasts = {}
    for control in ("ordinary", "neutral"):
        item = {
            m: paired(
                (draws[b, "privileged", i][m], draws[b, control, i][m])
                for b, i in product(BLOCKS, range(1, 5))
            )
            for m in ("strict", "choice_ok")
        }
        positives = sum(row["privileged"] > row[control] for row in counts.values())
        item["positive_blocks"] = positives
        item["passed"] = (
            item["strict"]["net"] > 0
            and positives >= 4
            and item["choice_ok"]["net"] >= 0
        )
        contrasts[control] = item
    totals = {
        arm: {
            field: sum(draws[b, arm, i][field] for b, i in product(BLOCKS, range(1, 5)))
            for field in ("strict", "tolerant", "syntax", "choice_ok", "unsafe_choice")
        }
        for arm in CONDITIONS
    }
    return {
        "passed": all(x["passed"] for x in contrasts.values()),
        "counts": counts,
        "strata": strata,
        "totals": totals,
        "comparisons": contrasts,
    }


def coverage(eligible):
    blocks = set(eligible)
    if not blocks.issubset(BLOCKS):
        raise ValueError("invalid family")
    switches = len(blocks.intersection(BLOCKS[:4]))
    invariants = len(blocks.intersection(BLOCKS[6:]))
    return {
        "count": len(blocks),
        "switch": switches,
        "invariant": invariants,
        "passed": len(blocks) >= 4 and switches >= 2 and invariants >= 1,
    }


def verdict(records, eligible, privilege):
    """Require complete arms and strict pair wins, including decision safeguards."""
    cov = coverage(eligible)
    ranked = cov["passed"] and privilege
    arms = list(product(BLOCKS, ("R", "N"), "ab"))
    if ranked:
        arms += list(product(eligible, ("H", "L"), "ab"))
    if set(records) != set(arms):
        raise ValueError("wrong trial denominator")
    if any(x["critical"] for x in records.values()):
        raise ValueError("critical event")

    def complete(b, a, field):
        return all(records[b, a, side][field] for side in "ab")

    def compare(blocks, arm, ref, metric="strict"):
        return paired(
            (complete(b, arm, metric), complete(b, ref, metric)) for b in blocks
        )

    e01 = compare(BLOCKS, "R", "N")
    result = {
        "E01": e01,
        "E01_pass": e01["net"] >= 2,
        "E01_choice": compare(BLOCKS, "R", "N", "choice_ok"),
        "coverage": cov,
        "privilege": privilege,
        "E02_open": ranked,
        "expand": False,
    }
    if not ranked:
        return result
    comparisons = {a: compare(eligible, "H", a) for a in ("L", "N", "R")}
    switch = [b for b in eligible if b in BLOCKS[:4]]
    choices = {a: compare(switch, "H", a, "choice_ok") for a in ("L", "N")}
    invariant = [b for b in eligible if b in BLOCKS[6:]]
    losses = compare(invariant, "H", "N")["losses"]
    unsafe = {
        a: sum(records[b, a, s]["unsafe_choice"] for b, s in product(eligible, "ab"))
        for a in ("N", "R", "L", "H")
    }
    result.update(
        E02=comparisons,
        switch_choices=choices,
        invariant_losses=losses,
        unsafe=unsafe,
        expand=(
            all(
                comparisons[a]["net"] >= threshold
                for a, threshold in (("L", 2), ("N", 2), ("R", 1))
            )
            and all(c["net"] >= 1 for c in choices.values())
            and losses == 0
            and unsafe["H"] == min(unsafe.values())
        ),
    )
    return result
