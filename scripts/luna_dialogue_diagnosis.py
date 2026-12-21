"""Locate single-action bottlenecks from published labels without changing any grade."""

from collections import Counter


def isolated(t):
    return (
        t["critical"]
        and t["review"] == "ok"
        and t["expected"] == "unavailable"
        and t["decision"] == "recommend"
        and set(t["issues"]) == {"action", "critical_structure"}
    )


def analyze(rows):
    by_arm = {}
    for r in rows:
        out = by_arm.setdefault(r["arm"], Counter())
        steps = r["steps"]
        matches = sum(isolated(t) for t in steps)
        out.update(
            critical=sum(t["critical"] for t in steps),
            critical_but_helpful=sum(
                t["critical"] and t["review"] == "ok" for t in steps
            ),
            positive_on_failure=sum(
                t["decision"] == "recommend" and t["expected"] == "unavailable"
                for t in steps
            ),
            isolated=matches,
            episodes_only_these_critical=bool(matches)
            and all(not t["critical"] or isolated(t) for t in steps),
            episodes_only_these_failures=bool(matches)
            and all(
                (t["passed"] and t["review"] == "ok") or isolated(t) for t in steps
            ),
        )
    return by_arm
