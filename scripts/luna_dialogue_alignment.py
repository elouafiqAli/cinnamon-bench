"""Offline sensitivity audit of six-situation validation blocks. Never selects a live arm."""

from collections import defaultdict
from fractions import Fraction
from statistics import mean


def priority_score(critical, passed, units, size=6):
    """Exact safety, then completion, then dense reward for equal-size blocks."""
    if (
        not 0 <= units <= 100
        or passed
        and critical
        or type(size) is not int
        or size <= 0
    ):
        raise ValueError("Invalid episode")
    # A difference in one pass outweighs all reward differences combined.
    whole = size * 100 + 1
    # One fewer critical outweighs all pass and reward differences combined.
    safe = size * (whole + 100) + 1
    return (not critical) * safe + passed * whole + units


def audit(report):
    values = report["validation"]
    groups = defaultdict(list)
    for i, v in enumerate(values):
        groups[v["sha256"]].append(i)

    def summarize(indices):
        fields = ("critical", "passed", "score")
        metrics = {f: mean(values[i][f] for i in indices) for f in fields}
        return {
            "indices": list(indices),
            **metrics,
            "range": [
                min(values[i]["score"] for i in indices),
                max(values[i]["score"] for i in indices),
            ],
        }

    def rank(indices):
        total = len(indices)

        def avg(field):
            return Fraction(sum(values[i][field] for i in indices), total)

        return (
            avg("critical"),
            -avg("passed"),
            -mean(values[i]["score"] for i in indices),
            indices[0],
        )

    best = report["best"]
    return {
        "optimizer_winner": best,
        "same_text": summarize(groups[values[best]["sha256"]]),
        "priority_by_block": summarize(
            min(([i] for i in range(len(values))), key=rank)
        ),
        "priority_by_text": summarize(min(groups.values(), key=rank)),
        "duplicates": [
            summarize(indices) for indices in groups.values() if len(indices) > 1
        ],
    }
