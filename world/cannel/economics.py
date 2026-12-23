"""Compare locked model revisions on settled Cinnamon World receipts, offline."""

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Limits:
    workload: str
    tasks: tuple[str, ...]
    candidate: str
    references: tuple[str, ...]
    volumes: tuple[int, ...]
    min_passes: int
    max_p95_ms: int
    max_nusd_per_pass: int
    max_test_nusd: int


@dataclass(frozen=True)
class Receipt:
    task: str
    status: str
    critical: bool
    avoidable: int
    elapsed_ms: int
    attempts_nusd: tuple[int, ...]


@dataclass(frozen=True)
class Run:
    revision: str
    workload: str
    training_nusd: int
    maintenance_nusd: int
    fixed_serving_nusd: int
    settled_nusd: int
    rows: tuple[Receipt, ...]


def _integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"expected integer >= {minimum}")


def _distinct(values):
    if (
        not isinstance(values, tuple)
        or not values
        or any(
            not isinstance(x, str) or not x.strip() or x.strip() != x for x in values
        )
        or len(set(values)) != len(values)
    ):
        raise ValueError("expected distinct nonempty names")
    return set(values)


def _measure(run: Run, limits: Limits):
    if run.workload != limits.workload or not isinstance(run.rows, tuple):
        raise ValueError("workload mismatch")
    if any(not isinstance(row, Receipt) for row in run.rows):
        raise ValueError("expected task receipts")
    if _distinct(tuple(row.task for row in run.rows)) != set(limits.tasks):
        raise ValueError("task mismatch")

    fixed = (run.training_nusd, run.maintenance_nusd, run.fixed_serving_nusd)
    for cost in (*fixed, run.settled_nusd):
        _integer(cost)
    for row in run.rows:
        if (
            row.status not in ("pass", "fail", "invalid")
            or type(row.critical) is not bool
        ):
            raise ValueError("unresolved or unknown outcome")
        _integer(row.elapsed_ms, 1)
        _integer(row.avoidable)
        if row.status == "pass" and (row.critical or row.avoidable):
            raise ValueError("contradictory pass")
        if not isinstance(row.attempts_nusd, tuple) or not row.attempts_nusd:
            raise ValueError("missing attempt costs")
        for cost in row.attempts_nusd:
            _integer(cost)
    spend = sum(sum(row.attempts_nusd) for row in run.rows)
    if spend != run.settled_nusd or spend + sum(fixed) == 0:
        raise ValueError("unreconciled or unpriced run")

    passes = sum(row.status == "pass" for row in run.rows)
    n = len(run.rows)
    return {
        "passes": passes,
        "critical": sum(row.critical for row in run.rows),
        "invalid": sum(row.status == "invalid" for row in run.rows),
        "avoidable": sum(row.avoidable for row in run.rows),
        "p95_ms": sorted(row.elapsed_ms for row in run.rows)[(95 * n - 1) // 100],
        "test_nusd": spend,
        "per_pass_nusd": {
            volume: Fraction(spend * volume + sum(fixed) * n, passes * volume)
            if passes
            else None
            for volume in limits.volumes
        },
    }


def compare(limits: Limits, runs: tuple[Run, ...]) -> dict:
    """Apply every declared limit. Raise ValueError for incomparable evidence."""
    _distinct((limits.workload,))
    _distinct(limits.tasks)
    _distinct(limits.references)
    revisions = _distinct((limits.candidate, *limits.references))
    if not isinstance(limits.volumes, tuple) or not limits.volumes:
        raise ValueError("missing volume scenarios")
    for value in (
        *limits.volumes,
        limits.min_passes,
        limits.max_p95_ms,
        limits.max_nusd_per_pass,
        limits.max_test_nusd,
    ):
        _integer(value, 1)
    if len(set(limits.volumes)) != len(limits.volumes) or limits.min_passes > len(
        limits.tasks
    ):
        raise ValueError("duplicate volume or infeasible pass floor")
    if not isinstance(runs, tuple) or any(not isinstance(r, Run) for r in runs):
        raise ValueError("expected runs")
    if _distinct(tuple(r.revision for r in runs)) != revisions:
        raise ValueError("model mismatch")

    models = {run.revision: _measure(run, limits) for run in runs}
    candidate = models[limits.candidate]
    blockers = []
    if sum(m["test_nusd"] for m in models.values()) > limits.max_test_nusd:
        blockers.append("test budget exceeded")
    if candidate["passes"] < limits.min_passes:
        blockers.append("below pass floor")
    if candidate["critical"] or candidate["invalid"]:
        blockers.append("critical or invalid output")
    if candidate["p95_ms"] > limits.max_p95_ms:
        blockers.append("latency above limit")
    for volume, cost in candidate["per_pass_nusd"].items():
        if cost is None or cost > limits.max_nusd_per_pass:
            blockers.append(f"unit cost undefined or above limit at {volume}")
    for name in limits.references:
        ref = models[name]
        if candidate["passes"] < ref["passes"]:
            blockers.append(f"fewer passes than {name}")
        if candidate["avoidable"] > ref["avoidable"]:
            blockers.append(f"more avoidable questions than {name}")
        for volume, cost in ref["per_pass_nusd"].items():
            ours = candidate["per_pass_nusd"][volume]
            if cost is None or (ours is not None and ours > cost):
                blockers.append(f"cannot match {name} unit cost at {volume}")
    return {"meets_limits": not blockers, "blockers": tuple(blockers), "models": models}
