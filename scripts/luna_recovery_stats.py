"""Paired Luna Low analysis, separating draft recovery from whole conversations.

Only the delivered, evidence-graded M vs H and E vs H comparisons form the
Holm family. Intervals resample situations with both states, both row orders
and all repeats intact. Other contrasts and skill breakdowns are exploratory.
"""

from collections import Counter, defaultdict

from scripts import analyze_gepa as paired
from scripts import luna_evidence_report as report
from scripts import luna_precision_stats as prior

ARMS = ("U", "A", "B", "H", "L", "M", "E")
PRIMARY = ("M_vs_H", "E_vs_H")
COUNTS = (
    "native_checks",
    "inline_checks",
    "bound",
    "recovered",
    "regressed",
    "draft_critical",
    "resolved_critical",
    "new_critical",
    "draft_passes",
)
require = prior.require


def _validate_recovery(row):
    """Check transitions at the turn level before counting critical episodes."""
    n = row["turns"]
    require(
        all(type(row.get(k)) is int and 0 <= row[k] <= n for k in COUNTS),
        "Invalid recovery count",
    )
    checks = row["native_checks"] + row["inline_checks"]
    require(row["bound"] <= checks <= n, "Invalid check count")
    require(row["arm"] not in ("U", "A", "B") or not checks, "Check on control")
    draft = row["draft_passes"]
    final = row["shadow"]
    require(
        row["regressed"] <= draft
        and row["recovered"] <= n - draft
        and row["regressed"] + row["recovered"] <= checks
        and draft + row["recovered"] - row["regressed"] == final["turn_passes"],
        "Inconsistent pass transition",
    )
    initial = row["draft_critical"]
    critical = initial + row["new_critical"] - row["resolved_critical"]
    require(
        initial + draft <= n
        and row["resolved_critical"] <= initial
        and row["new_critical"] <= n - initial
        and row["resolved_critical"] + row["new_critical"] <= checks
        and critical + final["turn_passes"] <= n
        and bool(critical) == final["critical"],
        "Inconsistent critical transition",
    )


def _validated(rows, items):
    cases = {c["id"]: c for c in items}
    groups = defaultdict(set)
    for c in items:
        groups[c["group"]].add((c["side"], c["render"]))
    require(
        len(cases) == len(items) == 144
        and len(groups) == 36
        and all(s == {(0, 0), (0, 1), (1, 0), (1, 1)} for s in groups.values()),
        "Wrong recovery panel",
    )
    names = (*ARMS, "G") if any(r.get("arm") == "G" for r in rows) else ARMS
    original, n, repeats = paired._panel(rows, names)
    require(n == len(cases) and repeats == prior.REPEATS, "Wrong sample size")
    revised = []
    for row in rows:
        case = cases.get(row["case_id"])
        require(
            case is not None
            and row["repeat"] in range(prior.REPEATS)
            and row["turns"] == len(case["turns"])
            and all(row[k] == case[k] for k in ("skill", "group", "side", "render")),
            "Case metadata mismatch",
        )
        require(row["effort"] == "low" and row["calls"] > 0, "Wrong host")
        require(row["answer_review"] in prior.LABELS, "Unknown answer review")
        shadow = row["shadow"]
        require(shadow["abstain"] is False, "Unresolved safety review")
        for grade in (row, shadow):
            require(
                type(grade["passed"]) is bool
                and type(grade["critical"]) is bool
                and grade["passed"] == (grade["turn_passes"] == row["turns"])
                and not (grade["critical"] and grade["passed"]),
                "Inconsistent grade",
            )
        _validate_recovery(row)
        revised.append(
            {
                **row,
                **{
                    k: shadow[k]
                    for k in ("passed", "critical", "turn_passes", *prior.MISSES)
                },
            }
        )
    return original, paired._panel(revised, names)[0]


def _recovery(rows):
    """Every field is a count of turns. A resolved critical need not pass."""
    result = {k: sum(v[k] for v in rows) for k in ("turns", *COUNTS)}
    result["served_passes"] = sum(v["shadow"]["turn_passes"] for v in rows)
    result["served_critical"] = (
        result["draft_critical"] + result["new_critical"] - result["resolved_critical"]
    )
    return result


def _arm(original, revised, skills):
    def breakdown(keys):
        sample = {k: original[k] for k in keys}
        shadow = {k: revised[k] for k in keys}
        rows = sample.values()
        return {
            **prior._descriptive(sample),
            "shadow": {
                **prior._descriptive(shadow),
                "critical_types": prior._critical_types(shadow.values()),
            },
            "recovery": _recovery(rows),
            "answer_review": prior._counts(rows, "answer_review", prior.LABELS),
        }

    rows = original.values()
    return {
        **report.summary(original),
        "n": len(rows),
        "shadow": {
            **report.summary(revised),
            "critical_types": prior._critical_types(revised.values()),
        },
        # These two fields compare graders on the same delivered answers.
        # All draft-versus-delivery transitions live under 'recovery'.
        "recovered": sum(v["shadow"]["passed"] and not v["passed"] for v in rows),
        "lost": sum(v["passed"] and not v["shadow"]["passed"] for v in rows),
        "issues": dict(
            sorted(Counter(i for v in rows for i in v["shadow"]["issues"]).items())
        ),
        "answer_review": prior._counts(rows, "answer_review", prior.LABELS),
        "passed_and_ok": sum(
            v["shadow"]["passed"] and v["answer_review"] == "ok" for v in rows
        ),
        "cost_per_1000_usd": sum(v["cost_nano"] for v in rows)
        / (1_000_000 * len(rows)),
        "recovery": _recovery(rows),
        "by_skill": {name: breakdown(keys) for name, keys in skills.items()},
    }


def _adjust_primary(comparisons):
    """Holm step-down adjustment of two-sided tests of net signs per situation."""
    scores = [comparisons[name]["shadow"] for name in PRIMARY]
    scores.sort(key=lambda c: c["sign_test"]["p_two_sided"])
    adjusted = 0.0
    for i, score in enumerate(scores):
        raw = score["sign_test"]["p_two_sided"]
        adjusted = max(adjusted, min(1.0, raw * (len(scores) - i)))
        score["p_holm"] = adjusted


def analyze(rows):
    """Return the matched grid statistics without model answers or case content."""
    from scripts.luna_recovery_run import fresh

    original, revised = _validated(rows, fresh())
    skills = defaultdict(list)
    for k, row in original["H"].items():
        skills[row["skill"]].append(k)
    groups = {"by_skill": dict(sorted(skills.items()))}
    names = tuple(original)
    prose = {
        a: {
            k: {**r, "passed": r["passed"] and r["answer_review"] == "ok"}
            for k, r in panel.items()
        }
        for a, panel in revised.items()
    }
    arms = {arm: _arm(original[arm], revised[arm], groups["by_skill"]) for arm in names}
    comparisons = {
        f"{arm}_vs_{base}": {
            "primary": f"{arm}_vs_{base}" in PRIMARY,
            **prior._contrast(original[arm], original[base], groups),
            "shadow": prior._contrast(revised[arm], revised[base], groups),
            "passed_and_ok": paired._compare(prose[arm], prose[base]),
        }
        for i, arm in enumerate(names)
        for base in names[:i]
    }
    _adjust_primary(comparisons)
    return {
        "bootstrap_draws": paired.DRAWS,
        "bootstrap_seed": paired.SEED,
        "panels": {"P": {"arms": arms, "comparisons": comparisons}},
        "gates": {
            name: prior._gates(comparisons[name]["shadow"], arms[name.split("_vs_")[0]])
            for name in PRIMARY
        },
    }
