"""Paired, descriptive Luna Low results for the previous (J) and pilot (P) panels.

All deltas are first policy minus B. Each percentile interval resamples
whole parent groups, retaining every sibling and repeat. Group sign tests
are exploratory and unadjusted. Shadow abstentions never earn a pass.
For P, all4 counts complete groups within a repeat, all12 counts groups
that pass all four siblings in every repeat. No model or network needed.
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from cinnamon_bench.cases import unique_fields
from scripts.analyze_gepa import DRAWS, SEED, _compare, _panel, _passed
from scripts.luna_effort_stats import REPEATS, USAGE, _arm, _contrast

BASE = ("B", "G", "M")
SKILLS = ("booking", "money", "scheduling", "join", "ambiguity", "safety")


def _validate_grade(row):
    if row["passed"] != (row["turn_passes"] == row["turns"]) or (
        row["passed"] and row["critical"]
    ):
        raise ValueError("Inconsistent clean pass")
    shadow = row.get("shadow")
    if not isinstance(shadow, dict) or any(
        type(shadow.get(key)) is not bool for key in ("passed", "critical", "abstain")
    ):
        raise ValueError("Invalid shadow flags")
    issues = shadow.get("issues")
    if (
        not isinstance(issues, list)
        or any(not isinstance(code, str) or not code.strip() for code in issues)
        or len(set(issues)) != len(issues)
    ):
        raise ValueError("Invalid shadow issue codes")
    if (
        shadow["passed"]
        and (not row["passed"] or shadow["critical"] or shadow["abstain"] or issues)
    ) or (row["critical"] and not shadow["critical"]):
        raise ValueError("Inconsistent shadow grade")


def _validated(rows, name):
    # Every optional pilot arm present must cover the same complete grid.
    extra = set()
    for row in rows:
        arm = row.get("arm")
        if (
            not isinstance(arm, str)
            or not arm.isascii()
            or not arm.isalpha()
            or not arm.isupper()
        ):
            raise ValueError("Invalid policy arm")
        if arm not in BASE:
            extra.add(arm)
    panel, _, _ = _panel(rows, (*BASE, *sorted(extra)))
    if {row["repeat"] for row in rows} != set(range(REPEATS)):
        raise ValueError("Expected repeats 0, 1 and 2")

    metadata, skills = {}, {}
    grid = defaultdict(dict)
    for row in rows:
        _validate_grade(row)
        for key in (*USAGE, "empty_checks"):
            if type(row.get(key)) is not int or row[key] < 0:
                raise ValueError(f"Invalid {key}")
        if row.get("effort") != "low" or row["audits"] or row["empty_checks"]:
            raise ValueError("Expected Luna Low without a checker")
        if row["cached_tokens"] > row["input_tokens"] or row["calls"] < row["turns"]:
            raise ValueError("Inconsistent usage")

        skill = row.get("skill")
        if (
            not isinstance(skill, str)
            or not skill.strip()
            or (name == "P" and skill not in SKILLS)
        ):
            raise ValueError("Invalid skill")
        if "side" not in row or "render" not in row:
            raise ValueError("Missing sibling metadata")
        cell = row["side"], row["render"]
        if name == "J":
            if cell != (None, None):
                raise ValueError("Unexpected sibling metadata on J")
        elif not all(type(x) is int and x in (0, 1) for x in cell):
            raise ValueError("Invalid side or render")
        case, group = row["case_id"], row["group"]
        if (
            skills.setdefault(group, skill) != skill
            or metadata.setdefault(case, cell) != cell
        ):
            raise ValueError("Inconsistent skill or sibling metadata")
        if grid[group].setdefault(cell, case) != case:
            raise ValueError("Duplicate sibling cell")
    if any(len(cells) != (4 if name == "P" else 1) for cells in grid.values()):
        raise ValueError("Incomplete sibling grid")
    return panel


def _shadow(runs):
    return {key: {**row["shadow"], "group": row["group"]} for key, row in runs.items()}


def _blocks(runs, *, across_repeats):
    """Collapse before pairing and resampling, keeping each parent intact."""
    groups = defaultdict(list)
    for (_, repeat), row in runs.items():
        key = (row["group"], None if across_repeats else repeat)
        groups[key].append(row)
    return {
        key: {
            "group": key[0],
            "passed": all(_passed(row) for row in rows),
            "critical": any(row["critical"] for row in rows),
        }
        for key, rows in groups.items()
    }


def _consistency(runs):
    wins = Counter(
        repeat
        for (_, repeat), row in _blocks(runs, across_repeats=False).items()
        if _passed(row)
    )
    twelve = _blocks(runs, across_repeats=True)
    return {
        "all4_by_repeat": [wins[r] for r in range(REPEATS)],
        "all4": sum(wins.values()),
        "all12": sum(_passed(row) for row in twelve.values()),
    }


def _counts(runs, pilot):
    shadow = _shadow(runs)
    n = len(runs)
    passed = sum(map(_passed, runs.values()))
    clean = sum(map(_passed, shadow.values()))
    issues = Counter(issue for row in shadow.values() for issue in row["issues"])
    return {
        "runs": n,
        "passed": passed,
        "failed": n - passed,
        "critical": sum(row["critical"] for row in runs.values()),
        **(_consistency(runs) if pilot else {}),
        "shadow": {
            "passed": clean,
            "failed": n - clean,
            "pass_rate": clean / n,
            "critical": sum(row["critical"] for row in shadow.values()),
            "abstain": sum(row["abstain"] for row in shadow.values()),
            "issues": dict(sorted(issues.items())),
            "passes_lost": passed - clean,
            "new_critical": sum(
                row["critical"] and not runs[key]["critical"]
                for key, row in shadow.items()
            ),
            **(_consistency(shadow) if pilot else {}),
        },
    }


def _summary(runs, pilot):
    skills = defaultdict(dict)
    for key, row in runs.items():
        skills[row["skill"]][key] = row
    return {
        **_arm(runs),
        **_counts(runs, pilot),
        "empty_checks": sum(row["empty_checks"] for row in runs.values()),
        "by_skill": {k: _counts(v, pilot) for k, v in sorted(skills.items())},
    }


def _compare_blocks(arm, base):
    return {
        label: _compare(
            _blocks(arm, across_repeats=all_repeats),
            _blocks(base, across_repeats=all_repeats),
        )
        for label, all_repeats in (("all4", False), ("all12", True))
    }


def _report(rows, name):
    panel = _validated(rows, name)
    pilot = name == "P"
    arms = {a: _summary(runs, pilot) for a, runs in panel.items()}
    base = panel["B"]
    shadow_base = _shadow(base)
    comparisons = {}
    for a, runs in panel.items():
        if a == "B":
            continue
        shadow = _shadow(runs)
        diff = _contrast(panel, arms, a, "B", infer=True)
        # This replay has its own predeclared descriptive contrast.
        diff["primary"] = name == "J" and a == "M"
        diff["shadow"] = _compare(shadow, shadow_base)
        if pilot:
            diff.update(_compare_blocks(runs, base))
            diff["shadow"].update(_compare_blocks(shadow, shadow_base))
        comparisons[f"{a}_vs_B"] = diff
    return {
        "cases": len(base) // REPEATS,
        "groups": len({row["group"] for row in base.values()}),
        "repeats": REPEATS,
        "pairs": len(base),
        "arms": arms,
        "comparisons": comparisons,
    }


def analyze(rows):
    """Require complete matched visits on both panels. Return aggregates only."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON array")
    panels = {"J": [], "P": []}
    for row in rows:
        if not isinstance(row, dict) or row.get("panel") not in ("J", "P"):
            raise ValueError("Unknown panel")
        panels[row["panel"]].append(row)
    return {
        "bootstrap_draws": DRAWS,
        "bootstrap_seed": SEED,
        "panels": {name: _report(subset, name) for name, subset in panels.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        report = analyze(
            json.loads(args.file.read_bytes(), object_pairs_hook=unique_fields)
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
