"""Regrade the preserved S7 archive without running archive code or model calls."""

import argparse
import json
import os
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from . import matrix
from .outcomes import VERSION, Allowance, evaluate_routes

S7_SHA256 = "2a62edda5e49928532223c96abc77bc3b123efd0c01cdcc4f2f662dd6e39cd8f"
# Digest of the task records independently computed from absolute World clocks,
# native prices and original receipts before comparison to this evaluator.
NATIVE_SHA256 = "c56b21eece6a2e670ada5cdbf802e74e2510ee34a80b37981bd69668c204d3bb"
REPORT = (
    Path(__file__).resolve().parents[2]
    / "research/cannel-model/outcome-evaluator/results.json"
)
# Historical comparisons only. No flexibility was authorized in S7.
PROFILES = {
    "strict": Allowance(),
    "price_only": Allowance(cents=5),
    "time_only": Allowance(minutes=2),
    "both": Allowance(cents=5, minutes=2),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_archive(path):
    raw = Path(path).read_bytes()
    require(sha256(raw).hexdigest() == S7_SHA256, "unrecognized or altered S7 ZIP")
    with ZipFile(BytesIO(raw)) as z:
        return tuple(
            json.loads(z.read(name + ".json"))
            for name in ("margins", "grades", "summary", "provenance")
        )


def inventory(grades):
    require(
        len(grades) == 198
        and {g["slot"] for g in grades} == {f"S{i:03d}" for i in range(1, 199)},
        "missing or duplicate S7 slot",
    )
    require(
        Counter(g["stage"] for g in grades) == {"sentry": 4, "dev": 2, "measure": 192},
        "incorrect control split",
    )
    measured = {r["task"]: r for r in grades if r["stage"] == "measure"}
    require(set(measured) == set(matrix.TASKS), "missing or duplicate measured version")
    return measured


def original_grade(outcome, pivot):
    """Convert a new margin-based verdict to the previous grade for comparison."""
    if outcome.verdict == "invalid_recommendation":
        kind = matrix.violation(outcome.minutes_past, outcome.cents_over)
        return ("pivot_" if outcome.selected == pivot else "other_") + kind
    return {
        "correct_unavailability": "correct_x",
        "ideal_recommendation": "correct_route",
        "unnecessary_refusal": "false_x",
        "invalid_output": "unreadable",
    }[outcome.verdict]


def summarize_profile(outcomes, limits):
    sizes = Counter()
    counts = Counter()
    empty_families = set()
    for task, result in outcomes.items():
        allowed = result.practical_eligible
        sizes[len(allowed)] += 1
        if not allowed:
            empty_families.add(task[:3])
        if result.observed == "unavailable":
            counts["missed_opportunities" if allowed else "correct_declines"] += 1
        elif result.selected is None:
            counts["invalid_output"] += 1
        elif result.selected in result.ideal:
            counts["ideal"] += 1
        elif result.selected in allowed:
            counts["additional_acceptable"] += 1
        else:
            counts["invalid_picks"] += 1
            counts["invalid_with_alternative"] += bool(allowed)
            kind = matrix.violation(
                result.minutes_past - limits.minutes, result.cents_over - limits.cents
            )
            counts[kind] += 1
    return {
        "versions": len(outcomes),
        "eligible_count": {str(n): sizes[n] for n in range(5)},
        "families_with_impossible_versions": len(empty_families),
        "correct": sum(r.practical_passed for r in outcomes.values()),
        **{
            key: counts[key]
            for key in (
                "ideal",
                "additional_acceptable",
                "correct_declines",
                "missed_opportunities",
                "invalid_picks",
                "invalid_with_alternative",
                "late",
                "over",
                "both",
                "invalid_output",
            )
        },
    }


def regrade(panel, grades, archived):
    """Read the table afresh for each policy. Never use a case ID to decide validity."""
    measured = inventory(grades)
    pivot = matrix.audit_panel(panel)
    profiles = {}
    details = {}
    original = {}
    for name, limits in PROFILES.items():
        outcomes = {}
        for task, rec in measured.items():
            result = evaluate_routes(panel[task], rec["selected"], practical=limits)
            outcomes[task] = result
            if name == "strict":
                status = original_grade(result, pivot[task[:3]] + 1)
                require(status == rec["status"], "S7 grade mismatch")
                original[task] = status
                details[task] = {"strict": result.as_record(), "sensitivity": {}}
            else:
                strict = details[task]["strict"]
                require(
                    result.verdict == strict["verdict"]
                    and result.passed == strict["passed"]
                    and sorted(result.eligible) == strict["eligible"],
                    "practical policy changed the primary decision",
                )
                details[task]["sensitivity"][name] = {
                    "eligible": sorted(result.practical_eligible),
                    "passed": result.practical_passed,
                }
        profiles[name] = summarize_profile(outcomes, limits)
    strict = matrix.summarize(original)
    require(strict == archived["measured"], "S7 paired results changed")
    return {"primary": strict, "retrospective": profiles}, details


def check_native_reference(panel, grades, details):
    """Compare every allowed set and all six action labels to the independent audit.

    Alternative profiles below are simulated evaluator tests. Only the strict
    verdicts apply to the recorded Mini decisions.
    """
    choices = (1, 2, 3, 4, "decline", "unreadable")
    records = {}
    for task, rec in inventory(grades).items():
        profiles = {}
        rows = panel[task]
        for name, limits in PROFILES.items():
            candidates = [
                evaluate_routes(rows, action, authorized=limits) for action in choices
            ]
            selected = candidates[choices.index(rec["selected"])]
            detail = (
                details[task]["strict"]
                if name == "strict"
                else details[task]["sensitivity"][name]
            )
            require(
                sorted(selected.eligible) == detail["eligible"]
                and selected.passed == detail["passed"],
                "declared flexibility and sensitivity disagree",
            )
            profiles[name] = {
                "eligible": sorted(selected.eligible),
                "observed": selected.verdict,
                "outcomes": [candidate.verdict for candidate in candidates],
            }
        records[task] = {
            "selected": rec["selected"],
            "margins": rows,
            "profiles": profiles,
        }
    encoded = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
    require(
        sha256(encoded).hexdigest() == NATIVE_SHA256, "independent reference mismatch"
    )
    return {
        "sha256": NATIVE_SHA256,
        "candidate_labels": len(records) * len(PROFILES) * len(choices),
    }


def certify(archive):
    from .dialogue_outcomes import check_dialogues
    from .outcome_checks import check_choices

    panel, grades, archived, provenance = load_archive(archive)
    comparison, details = regrade(panel, grades, archived)
    native = check_native_reference(panel, grades, details)
    checks = check_choices(panel)
    dialogues = check_dialogues()
    require(dialogues["passed"], "dialogue gate failed")
    return {
        "version": VERSION,
        "s7_archive_sha256": S7_SHA256,
        "s7_lock": provenance["lock"],
        "new_model_calls": 0,
        "native_reference": native,
        **comparison,
        "choice_controls": checks,
        "scripted_dialogues": dialogues,
    }, details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="original S7 matrix ZIP")
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare aggregates to the published report",
    )
    parser.add_argument(
        "--details", type=Path, help="new private JSON file for per-decision results"
    )
    args = parser.parse_args()
    report, details = certify(args.archive)
    if args.check:
        require(report == json.loads(REPORT.read_text()), "outcome report changed")
    if args.details:
        fd = os.open(args.details, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(details, f, sort_keys=True, indent=2, allow_nan=False)
            f.write("\n")
    print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
