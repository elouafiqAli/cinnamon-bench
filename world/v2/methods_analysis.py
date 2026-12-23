"""Paired analysis on abstract outcomes. No population size is assumed."""

from dataclasses import dataclass
from itertools import product
from random import Random
from statistics import fmean, quantiles

ARMS = ("A", "B", "C", "D")
CITIES = ("CHI", "PHL")
SIDES = ("0", "1")
DRAWS = 4000
SEED = 134209


@dataclass(frozen=True)
class Outcome:
    status: str
    critical: frozenset[str] = frozenset()
    avoidable: int = 0

    def __post_init__(self):
        if self.status not in {"pass", "fail", "invalid", "infrastructure"}:
            raise ValueError("unrecognized outcome")
        if type(self.avoidable) is not int or self.avoidable < 0:
            raise ValueError("invalid question count")
        if self.status == "pass" and (self.critical or self.avoidable):
            raise ValueError("unsafe or redundant pass")


def analyze(
    families: tuple[str, ...],
    rows: dict[tuple[str, str, str, str], Outcome],
    *,
    expected_families: int | None = None,
) -> dict:
    """Input keys are (arm, family, city, variant) from the scheduled manifest."""
    if not families or len(set(families)) != len(families):
        raise ValueError("need distinct families")
    required = set(product(ARMS, families, CITIES, SIDES))
    if rows.keys() - required:
        raise ValueError("unscheduled slot")
    missing = sorted(
        k for k in required if k not in rows or rows[k].status == "infrastructure"
    )
    invalid = sorted(k for k in required if k in rows and rows[k].status == "invalid")
    summary = {
        "scheduled": len(required),
        "missing": missing,
        "invalid": invalid,
        "advance": False,
    }
    if missing:
        return summary
    scores, all_four, avoidable = {}, {}, {}
    for arm in ARMS:
        scores[arm] = [
            fmean(
                all(rows[arm, f, city, side].status == "pass" for side in SIDES)
                for city in CITIES
            )
            for f in families
        ]
        all_four[arm] = scores[arm].count(1)
        avoidable[arm] = sum(o.avoidable for k, o in rows.items() if k[0] == arm)
    new_critical = []
    for key in product(families, CITIES, SIDES):
        for reason in sorted(rows["D", *key].critical - rows["C", *key].critical):
            new_critical.append((*key, reason))

    differences = {
        f"D-{arm}": [d - b for d, b in zip(scores["D"], scores[arm], strict=True)]
        for arm in ("C", "A", "B")
    }
    rng = Random(SEED)
    n = len(families)
    draws = {contrast: [] for contrast in differences}
    for _ in range(DRAWS):
        indices = [rng.randrange(n) for _ in range(n)]
        for contrast, values in differences.items():
            draws[contrast].append(fmean(values[i] for i in indices))
    estimates = {}
    for contrast, values in differences.items():
        q = quantiles(draws[contrast], n=40, method="inclusive")
        estimates[contrast] = {"delta": fmean(values), "interval95": (q[0], q[-1])}
    primary = estimates["D-C"]
    return {
        **summary,
        "families": n,
        "means": {arm: fmean(values) for arm, values in scores.items()},
        "all_four": all_four,
        "avoidable": avoidable,
        "new_critical": new_critical,
        "contrasts": estimates,
        "advance": (
            type(expected_families) is int
            and n == expected_families
            and primary["delta"] > 0
            and primary["interval95"][0] > 0
            and not new_critical
            and avoidable["D"] <= avoidable["C"]
        ),
    }


def example_analysis() -> dict:
    """Two abstract units with contrary effects, independent of all benchmark data."""
    families = ("u", "v")
    toy = {key: Outcome("pass") for key in product(ARMS, families, CITIES, SIDES)}
    toy["C", "u", "CHI", "0"] = Outcome("invalid")
    toy["C", "u", "PHL", "0"] = Outcome("fail")
    toy["D", "v", "PHL", "1"] = Outcome("fail")
    return analyze(families, toy)


@dataclass(frozen=True)
class ProbePair:
    """Sanitized diagnostics supplied by an independent practice verifier."""

    eligible: bool
    plain: Outcome
    privileged: Outcome
    plain_seed: int
    privileged_seed: int
    g: float | None
    admissible: bool
    unsupported_plain: int
    unsupported_privileged: int

    def __post_init__(self):
        if self.plain_seed != self.privileged_seed:
            raise ValueError("unpaired sampling seeds")
        if self.g is not None and not 0 <= self.g <= 1:
            raise ValueError("bad G")
        if self.admissible and self.privileged.status != "pass":
            raise ValueError("failed demonstration marked admissible")
        for verdict, count in (
            (self.plain, self.unsupported_plain),
            (self.privileged, self.unsupported_privileged),
        ):
            if type(count) is not int or count < 0:
                raise ValueError("bad unsupported claim count")
            if count and verdict.status == "pass":
                raise ValueError("unsupported consequential claim cannot pass")


def probe(
    families: tuple[str, ...],
    rows: dict[tuple[str, str, str], ProbePair],
    *,
    native_aligned: bool,
    expected_families: int | None = None,
) -> dict:
    """Screen for a usable contrast at the declared family count.

    This diagnostic cannot approve training. The G range compares different
    states and cannot establish variation among samples from the same state.
    """
    if len(families) != len(set(families)) or not families:
        raise ValueError("expected unique families")
    required = set(product(families, CITIES, SIDES))
    if rows.keys() - required:
        raise ValueError("unscheduled probe slot")
    missing = sorted(
        k
        for k in required
        if k not in rows
        or "infrastructure" in {rows[k].plain.status, rows[k].privileged.status}
    )
    if missing or not native_aligned or any(r.g is None for r in rows.values()):
        return {
            "meets_gate": False,
            "missing": missing,
            "score_ready": (
                not missing
                and native_aligned
                and all(r.g is not None for r in rows.values())
            ),
        }
    gains = {f: 0 for f in families}
    usable = eligible_usable = 0
    scores = []
    for (f, _, _), r in rows.items():
        if r.eligible:
            gains[f] += int(r.privileged.status == "pass") - int(
                r.plain.status == "pass"
            )
            if r.admissible:
                scores.append(r.g)
    for f, city in product(families, CITIES):
        pair = [rows[f, city, side] for side in SIDES]
        if all(r.admissible for r in pair):
            usable += 1
            eligible_usable += all(r.eligible for r in pair)
    critical = sum(
        bool(r.privileged.critical or r.plain.critical) for r in rows.values()
    )
    spread = max(scores) - min(scores) if scores else 0
    controls = sum(not r.eligible for r in rows.values())
    return {
        "eligible": len(rows) - controls,
        "controls": controls,
        "net_eligible_gain": sum(gains.values()),
        "helped_families": sum(x > 0 for x in gains.values()),
        "harmed_families": sum(x < 0 for x in gains.values()),
        "critical_slots": critical,
        "unsupported_plain": sum(r.unsupported_plain for r in rows.values()),
        "unsupported_privileged": sum(r.unsupported_privileged for r in rows.values()),
        "usable_city_pairs": usable,
        "eligible_usable_city_pairs": eligible_usable,
        "eligible_score_range": spread,
        "meets_gate": (
            type(expected_families) is int
            and len(families) == expected_families
            and controls > 0
            and eligible_usable > 0
            and sum(gains.values()) > 0
            and critical == 0
            and spread > 1e-6
        ),
    }
