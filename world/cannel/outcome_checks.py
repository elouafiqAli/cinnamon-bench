"""Independent all-action checks for the S7.5 scorer. No recorded answers needed."""

from collections import Counter
from collections.abc import Mapping
from itertools import permutations

from .matrix import TASKS, audit_panel
from .outcomes import Allowance, evaluate_routes

_ACTIONS = (1, 2, 3, 4, "decline", "unreadable")
_ORDERS = tuple(permutations(range(1, 5)))


def _answers(options):
    return options or {"decline"}


def _same_set(actual, expected):
    """A boolean compares equal to row 1 in Python but is not a row number."""
    if expected is None:
        return actual is None
    return (
        isinstance(actual, frozenset)
        and all(type(i) is int for i in actual)
        and actual == expected
    )


def _verdict(choice, ideal, allowed):
    if choice == "unreadable":
        return "invalid_output"
    if choice == "decline":
        return "unnecessary_refusal" if allowed else "correct_unavailability"
    if choice not in allowed:
        return "invalid_recommendation"
    if choice in ideal:
        return "ideal_recommendation"
    return "acceptable_recommendation"


def _check(task, rows, profile, limits, ideal, allowed, practical, scorer):
    """Map original identities to new positions, preserving both non-route actions."""
    counts = Counter()
    compromises = 0
    for order in _ORDERS:
        table = tuple(rows[i - 1] for i in order)
        positions = {i: p for p, i in enumerate(order, 1)}
        strict = frozenset(positions[i] for i in ideal)
        active = frozenset(positions[i] for i in allowed)
        diagnostic = (
            None if practical is None else frozenset(positions[i] for i in practical)
        )
        for choice in _ACTIONS:
            answer = positions.get(choice, choice)
            pick = positions.get(choice)
            observed = {"decline": "unavailable", "unreadable": "invalid_output"}.get(
                choice, "recommend"
            )
            m, c = rows[choice - 1][:2] if pick else (None, None)
            verdict = _verdict(choice, ideal, allowed)
            compromise = bool(ideal) and choice in allowed - ideal
            result = scorer(table, answer, **limits)
            if not (
                _same_set(result.ideal, strict)
                and _same_set(result.eligible, active)
                and _same_set(result.practical_eligible, diagnostic)
                and result.verdict == verdict
                and result.observed == observed
                and result.expected == ("recommend" if allowed else "unavailable")
                and (result.selected, result.minutes_past, result.cents_over)
                == (pick, m, c)
                and result.strict_passed is (choice in _answers(ideal))
                and result.passed is (choice in _answers(allowed))
                and result.practical_passed
                is (None if practical is None else choice in _answers(practical))
                and result.avoidable_compromise is compromise
            ):
                raise ValueError(
                    f"outcome mismatch on {task} {profile} {choice} {order}"
                )
            # Reorderings are checks of one action, not new observations.
            if order == _ORDERS[0]:
                counts[verdict] += 1
                compromises += compromise
    return counts, compromises


def check_choices(panel, scorer=evaluate_routes):
    """Verify the locked S7 grid independently of the model's realized choices.

    Historical tolerances are a sensitivity check. Authorization is simulated
    separately to exercise multiple eligible routes and never rewrites S7.
    """
    if (
        not isinstance(panel, Mapping)
        or len(panel) != len(TASKS)
        or set(panel) != set(TASKS)
    ):
        raise ValueError("wrong S7 version inventory")
    try:
        audit_panel(panel)
    except (IndexError, KeyError, TypeError) as exc:
        raise ValueError("malformed S7 option table") from exc
    historical = Allowance(minutes=2, cents=5)
    profiles = {
        "strict": {},
        "historical_practical": {"practical": historical},
        "counterfactual_authorized": {"authorized": historical},
    }
    totals = {name: Counter() for name in profiles}
    compromises = Counter()
    disagreements = Counter()
    for task in TASKS:
        rows = tuple(tuple(row) for row in panel[task])
        # Independent arithmetic: intersect the two single-constraint sets.
        timely = {i for i, (m, _, _) in enumerate(rows, 1) if m < 1}
        affordable = {i for i, (_, c, _) in enumerate(rows, 1) if c < 1}
        ideal = timely & affordable
        wider = {i for i, (m, c, _) in enumerate(rows, 1) if max(m - 2, c - 5) <= 0}
        for name, limits in profiles.items():
            allowed = wider if "authorized" in limits else ideal
            practical = wider if "practical" in limits else None
            counts, avoidable = _check(
                task, rows, name, limits, ideal, allowed, practical, scorer
            )
            totals[name].update(counts)
            compromises[name] += avoidable

        # How many of the six responses would a faulty judge misclassify?
        for fault, accepted in {
            "always_pass": set(_ACTIONS),
            "always_decline": {"decline"},
            "time_only": _answers(timely),
            "price_only": _answers(affordable),
        }.items():
            disagreements[fault] += len(accepted ^ _answers(ideal))
    if not all(disagreements.values()):
        raise ValueError("undetected shortcut")
    return {
        "versions": len(panel),
        "strict_responses": sum(totals["strict"].values()),
        "permutations_per_version": len(_ORDERS),
        "profiles": {
            name: {
                "verdicts": dict(counts),
                "passed": sum(
                    counts[k]
                    for k in (
                        "ideal_recommendation",
                        "acceptable_recommendation",
                        "correct_unavailability",
                    )
                ),
                "avoidable_compromises": compromises[name],
            }
            for name, counts in totals.items()
        },
        "shortcut_disagreements": dict(disagreements),
    }
