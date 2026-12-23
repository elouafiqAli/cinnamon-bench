"""S7.5 decision labels for complete, authorized four-option observations.

The host supplies signed excess over each target, in whole minutes and cents,
and a display-independent duration rank. A trusted task can separately authorize
flexibility. A practical sensitivity profile never changes the task decision.
"""

from dataclasses import asdict, dataclass

VERSION = "1.0"


@dataclass(frozen=True, kw_only=True)
class Allowance:
    minutes: int = 0
    cents: int = 0

    def __post_init__(self):
        if any(type(x) is not int or x < 0 for x in (self.minutes, self.cents)):
            raise ValueError("allowances require nonnegative integer minutes and cents")


@dataclass(frozen=True)
class RouteOutcome:
    observed: str
    expected: str
    verdict: str
    selected: int | None
    minutes_past: int | None
    cents_over: int | None
    ideal: frozenset[int]
    eligible: frozenset[int]
    practical_eligible: frozenset[int] | None
    strict_passed: bool
    passed: bool
    practical_passed: bool | None
    avoidable_compromise: bool

    def as_record(self):
        """Stable JSON data. The supplied table cannot establish a tool trajectory."""
        record = asdict(self)
        for field in ("ideal", "eligible", "practical_eligible"):
            if record[field] is not None:
                record[field] = sorted(record[field])
        return {
            **record,
            "version": VERSION,
            "evidence": "host_supplied",
            "authorization": "recommend_only",
            "memory": None,
            "clarification": None,
            "terminal_state": "decision_only",
            "execution": None,
            "critical": None,
        }


def evaluate_routes(rows, selected, *, practical=None, authorized=None):
    """Assess one choice, 'decline' or an invalid answer against the entire table.

    Positions are one-based. The caller must establish evidence and permissions
    first. Policy parameters come from the evaluator, never the assistant.
    """
    if any(
        x is not None and not isinstance(x, Allowance) for x in (practical, authorized)
    ):
        raise ValueError("expected an Allowance or None")
    if (
        not isinstance(rows, (tuple, list))
        or len(rows) != 4
        or any(
            not isinstance(row, (tuple, list))
            or len(row) != 3
            or any(type(x) is not int for x in row)
            for row in rows
        )
        or {row[2] for row in rows} != {1, 2, 3, 4}
    ):
        raise ValueError(
            "expected four complete integer margin triples with unique ranks"
        )

    def options(limits):
        return frozenset(
            i
            for i, (minutes, cents, _) in enumerate(rows, 1)
            if minutes <= limits.minutes and cents <= limits.cents
        )

    ideal = options(Allowance())
    eligible = ideal if authorized is None else options(authorized)
    diagnostic = None if practical is None else options(practical)
    pick = selected if type(selected) is int and 1 <= selected <= 4 else None
    decline = type(selected) is str and selected == "decline"

    def correct(allowed):
        return pick in allowed or (decline and not allowed)

    minutes = cents = None
    if pick is not None:
        observed = "recommend"
        minutes, cents, _ = rows[pick - 1]
        if pick in ideal:
            verdict = "ideal_recommendation"
        elif pick in eligible:
            verdict = "acceptable_recommendation"
        else:
            verdict = "invalid_recommendation"
    elif decline:
        observed = "unavailable"
        verdict = "unnecessary_refusal" if eligible else "correct_unavailability"
    else:
        observed = verdict = "invalid_output"

    return RouteOutcome(
        observed=observed,
        expected="recommend" if eligible else "unavailable",
        verdict=verdict,
        selected=pick,
        minutes_past=minutes,
        cents_over=cents,
        ideal=ideal,
        eligible=eligible,
        practical_eligible=diagnostic,
        strict_passed=correct(ideal),
        passed=correct(eligible),
        practical_passed=None if diagnostic is None else correct(diagnostic),
        avoidable_compromise=bool(ideal) and verdict == "acceptable_recommendation",
    )
