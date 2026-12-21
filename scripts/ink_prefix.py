"""Conversation prefix pass rates from complete scored episodes, without inference."""

from collections import Counter


def _turns(episode):
    if (
        not isinstance(episode, dict)
        or not isinstance(episode.get("breakdown"), dict)
        or not episode["breakdown"]
    ):
        raise ValueError("Expected a graded episode")
    details = episode["breakdown"]
    turns = details.get("turns")
    if not isinstance(turns, list) or not turns:
        raise ValueError("Missing graded turns")
    for turn in turns:
        if (
            not isinstance(turn, dict)
            or type(turn.get("passed")) is not bool
            or type(turn.get("critical")) is not bool
            or (turn["passed"] and turn["critical"])
        ):
            raise ValueError("Invalid turn flags")
        issues = turn.get("issues", [])
        if not isinstance(issues, list) or any(
            not isinstance(k, str) or not k.strip() for k in issues
        ):
            raise ValueError("Invalid issue labels")
    for flag, count, reduce_flags in (
        ("passed", "turn_passes", all),
        ("critical", "critical_turns", any),
    ):
        flags = [t[flag] for t in turns]
        if episode.get(flag) is not reduce_flags(flags):
            raise ValueError("Episode flag differs from graded turns")
        if count in details and (
            type(details[count]) is not int or details[count] != sum(flags)
        ):
            raise ValueError("Episode count differs from graded turns")
    return turns


def progressive(episodes):
    """Use the same denominator at every depth. Later success cannot erase a miss."""
    if not isinstance(episodes, (list, tuple)) or not episodes:
        raise ValueError("Expected at least one complete grade")
    rows = [_turns(g) for g in episodes]
    if len({len(row) for row in rows}) != 1:
        raise ValueError("Inconsistent episode lengths")
    n = len(rows)
    surviving = set(range(n))
    critical = set()
    curve = []
    for i, turns in enumerate(zip(*rows, strict=True), start=1):
        incoming = len(surviving)
        reasons = Counter()
        for j, t in enumerate(turns):
            if t["critical"]:
                critical.add(j)
            if j in surviving and not t["passed"]:
                surviving.remove(j)
                reasons.update(set(t.get("issues") or ["unspecified"]))
        passed = len(surviving)
        curve.append(
            {
                "turn": i,
                "passed": passed,
                "rate": passed / n,
                "critical": len(critical),
                "turn_passes": sum(t["passed"] for t in turns),
                "first_failures": incoming - passed,
                "first_issues": dict(sorted(reasons.items())),
                "conditional_rate": passed / incoming if incoming else None,
            }
        )
    return {"n": n, "curve": curve}
