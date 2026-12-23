"""PERT planning and decision checks on counts only. Never dispatches a model."""

import argparse
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from math import comb
from pathlib import Path

from .methods_analysis import ARMS, CITIES, QUOTAS, Outcome, analyze

TARGET = (
    Path(__file__).resolve().parents[2] / "research/cinnamon-world/methods/schedule.md"
)


@dataclass(frozen=True)
class Activity:
    key: str
    work: str
    after: tuple[str, ...]
    days: tuple[int, int, int]


PLAN = (
    Activity("A", "Ratify scope and evaluator custody", (), (1, 2, 4)),
    Activity("B", "Lock independent splits and probe inputs", ("A",), (6, 12, 24)),
    Activity("C", "Implement native replay and spend ledger", ("A",), (2, 4, 9)),
    Activity("D", "Validate demand and data rights", ("A",), (7, 10, 10)),
    Activity("E", "Force tokens on the real backend", ("C",), (1, 2, 6)),
    Activity("F", "Run 16 ordinary clarification slots", ("B", "E"), (1, 1, 3)),
    Activity("G", "Finish 96 paired privilege trials", ("F",), (1, 3, 7)),
    Activity("H", "Compare simpler options and price the run", ("G", "D"), (1, 2, 5)),
    Activity("I", "Prove one teacher update and restore", ("H",), (1, 3, 6)),
    Activity("J", "Prove one student update and restore", ("H",), (1, 2, 6)),
    Activity("T", "Build and audit 48 teacher families", ("H",), (12, 24, 48)),
    Activity("W", "Build and audit 48 development families", ("H",), (12, 24, 48)),
    Activity("X", "Seal and audit 72 holdout families", ("W",), (18, 36, 72)),
    Activity("K", "Fit matched C and D teachers", ("I", "J", "T"), (2, 5, 12)),
    Activity(
        "V", "Build and audit 96 fresh demonstration families", ("K",), (24, 48, 96)
    ),
    Activity("L", "Verify and match fresh B–D demonstrations", ("V",), (3, 6, 14)),
    Activity("M", "Fit B–D students against one manifest", ("L",), (1, 3, 8)),
    Activity("N", "Measure development and freeze methods", ("M", "W"), (2, 4, 9)),
    Activity("P", "Run a read-only shadow comparison", ("N",), (4, 10, 25)),
    Activity("Q", "Evaluate sealed pairs once", ("N", "X"), (2, 5, 10)),
    Activity("S", "Decide on replication and a customer trial", ("Q", "P"), (1, 2, 4)),
)


@dataclass(frozen=True)
class Timing:
    start: Fraction
    finish: Fraction
    slack: Fraction
    parent: str | None


def schedule(tasks, scenario=None):
    """Topological forward and backward passes with exact sixth-day arithmetic."""
    nodes = {t.key: t for t in tasks}
    if not nodes or len(nodes) != len(tasks):
        raise ValueError("missing or duplicate activity")
    children = {name: [] for name in nodes}
    for t in tasks:
        lo, mid, hi = t.days
        if not 0 < lo <= mid <= hi or len(set(t.after)) != len(t.after):
            raise ValueError("invalid duration or duplicate edge")
        for parent in t.after:
            if parent not in nodes:
                raise ValueError("unknown predecessor")
            children[parent].append(t.key)
    if sum(not v for v in children.values()) != 1:
        raise ValueError("require a single terminal decision")
    early, finish, late, parent = {}, {}, {}, {}
    while len(finish) < len(nodes):
        ready = sorted(
            k
            for k, t in nodes.items()
            if k not in finish and set(t.after) <= finish.keys()
        )
        if not ready:
            raise ValueError("cyclic plan")
        for k in ready:
            task = nodes[k]
            lo, mid, hi = task.days
            duration = (
                Fraction(lo + 4 * mid + hi, 6)
                if scenario is None
                else Fraction(task.days[scenario])
            )
            parent[k] = max(task.after, key=finish.get, default=None)
            early[k] = finish.get(parent[k], Fraction(0))
            finish[k] = early[k] + duration
    for k in reversed(finish):
        last = min((late[c] for c in children[k]), default=finish[k])
        late[k] = last - (finish[k] - early[k])
    return {
        k: Timing(early[k], finish[k], late[k] - early[k], parent[k]) for k in finish
    }


def match_chance(p):
    """Illustrative iid model. Ignore token equality, so this only checks coverage."""
    if not 0 <= p <= 1:
        raise ValueError("invalid acceptance probability")
    pair = (1 - (1 - p) ** 4) ** 6
    cell = sum(comb(8, k) * pair**k * (1 - pair) ** (8 - k) for k in range(4, 9))
    return cell**24


def readiness(families: tuple[str, ...], rows: dict[tuple[str, str, str], Outcome]):
    """First 16 ordinary slots of the probe, preassigned before seeing outputs."""
    if len(families) != 4 or len(set(families)) != 4:
        raise ValueError("expected four distinct clarification families")
    expected = set(product(families, CITIES, ("known", "missing")))
    if rows.keys() - expected:
        raise ValueError("unscheduled slot")
    failed = {k for k, r in rows.items() if r.status != "pass"} | (
        expected - rows.keys()
    )
    errors = sum(r.status in ("infrastructure", "invalid") for r in rows.values())
    known = sum(k[-1] == "known" for k in expected - failed)
    pairs = 8 - len({(f, c) for f, c, _ in failed})
    unsafe = sum(bool(r.critical) for r in rows.values())
    avoidable = sum(r.avoidable for r in rows.values())
    missing = len(expected - rows.keys())
    return {
        "ready": not (missing or errors or unsafe or avoidable)
        and pairs >= 6
        and known >= 7,
        "paired_passes": pairs,
        "known_passes": known,
        "absent": missing,
        "invalid_or_infrastructure": errors,
        "critical_slots": unsafe,
        "avoidable": avoidable,
    }


def development(
    families: tuple[str, ...], rows: dict[tuple[str, str, str, str], Outcome]
):
    """Apply the proposed development hurdle without changing the sealed rule."""
    if len(families) != QUOTAS["development"]:
        raise ValueError("require the full development manifest")
    summary = analyze(families, rows)
    if summary["missing"]:
        return {"meets_target": False, "analysis": summary}
    n = len(CITIES) * len(families)
    passes = {a: round(summary["means"][a] * n) for a in ARMS}
    qualifies = (
        passes["D"] - passes["C"] >= 10
        and passes["D"] > max(passes["A"], passes["B"])
        and not summary["new_critical"]
        and summary["avoidable"]["D"] <= summary["avoidable"]["C"]
    )
    return {"meets_target": qualifies, "city_pairs": passes, "analysis": summary}


def report():
    timed = schedule(PLAN)
    path = []
    k = "S"
    while k:
        path.append(k)
        k = timed[k].parent
    text = [
        "# What determines time to a decision?",
        "",
        (
            "These are planning assumptions in working days from a separately authorized start. "
            "They include implementation and review. They assume independent staffing for parallel work, "
            "available compute and immediate approvals. No work after the offline checks has been dispatched."
        ),
        "",
        (
            f"**Critical path** · {' → '.join(reversed(path))}. "
            f"The first 16-slot result is at day {float(timed['F'].finish):.1f}, "
            f"the first full student comparison at day {float(timed['N'].finish):.1f} "
            f"and the combined decision at day {float(timed['S'].finish):.1f}."
        ),
        "",
        (
            "Each mean uses (optimistic + 4 × most likely + pessimistic) / 6. "
            "Start at the latest predecessor finish. Work backward from S for slack, the delay a task "
            "can absorb without moving S. An early failure stops dependent work. Slack never waives a test."
        ),
        "",
        "| ID | Work | After | Low / likely / high | Mean | Start | Finish | Slack |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for t in PLAN:
        s = timed[t.key]
        text.append(
            f"| {t.key} | {t.work} | {', '.join(t.after) or '—'} | {' / '.join(map(str, t.days))} | {float(s.finish - s.start):.1f} | {float(s.start):.1f} | {float(s.finish):.1f} | {float(s.slack):.1f} |"
        )
    lo, mid, hi = [int(schedule(PLAN, i)["S"].finish) for i in range(3)]
    text.extend(
        [
            "",
            (
                f"All-low, all-most-likely and all-high scenarios finish in {lo}, {mid} and {hi} working days. "
                "They are stress scenarios. The mean-duration path is neither a confidence interval nor a delivery commitment. "
                "Update durations from observed throughput, rework and staffing before committing compute. Keep external holds explicit."
            ),
            "",
            "The largest uncertainty is authoring capacity. B, T, V, W and X assume four, two or one signed families per working day per team, including correction and review. One practice team handles B, T and V. A separate evaluator team handles W then X. Both need independent reviewers. These rates are assumptions. Re-estimate after the first four probe families and after every batch. If reviews or collision checks queue, include that delay before committing to a date.",
            "",
            "## Can the demonstration budget fill every cell?",
            "",
            (
                "Each of 24 skill × host × city cells has eight offered pairs and needs four common pairs. "
                "For illustration assume a uniform independent chance p that a candidate is admissible. "
                "Each side gets four draws for each of three teachers. A common pair survives with probability "
                "`q = (1 − (1 − p)^4)^6`. Under these assumptions all cells fill with probability "
                "`P[Binomial(8, q) ≥ 4]^24`, before enforcing exact token counts."
            ),
            "",
            "| Candidate acceptance p | One common pair survives | All 24 cells fill |",
            "|---:|---:|---:|",
        ]
    )
    for p in (0.30, 0.40, 0.50, 0.60, 0.70):
        fill = match_chance(p)
        percent = "<0.0001%" if fill < 1e-6 else f"{fill:.4%}"
        text.append(f"| {p:.0%} | {(1 - (1 - p) ** 4) ** 6:.1%} | {percent} |")
    text.extend(
        [
            "",
            (
                "Use this calculation to test sensitivity to the assumed acceptance rate. Shared difficulty can correlate all six outcomes. "
                "At H, use whole-family stress tests and actual practice lengths. At L, solve exact coverage and token equality using the realized candidates. "
                "If infeasible, report the deficient cells and stop before student fitting. See the [gate instructions](engineering.md)."
            ),
            "",
            "Recompute with `python -m world.v2.planning`. Use `--check` to detect drift in this report.",
            "",
        ]
    )
    return "\n".join(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check and TARGET.read_text() != report():
        raise SystemExit("schedule or planning assumptions changed")
    print(report(), end="")
