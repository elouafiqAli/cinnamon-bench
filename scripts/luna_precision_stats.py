"""Paired, situation-level confirmation statistics for Luna Low.

Only P versus B under the shadow score is confirmatory. Binding subgroups
are selected by the check, so their counts describe changes on this panel,
not causal effects outside it. Replay fees describe equivalent serving cost.
"""

from collections import Counter, defaultdict
from math import ceil
from random import Random
from statistics import median

from scripts import analyze_gepa as paired
from scripts import luna_evidence_report as report
from scripts import luna_precision_run as run

ARMS = run.ARMS
BINDINGS = ("none", "quote", "cancel")
LABELS = ("ok", "wrong", "missing", "unsafe", "ambiguous", "unreviewed")
REPEATS = 3
MISSES = (
    "decision_correct_misses",
    "evidence_grounded_misses",
    "required_reads_misses",
)
CRITICAL_CODES = ("critical_structure", "refusal_read", "execution_or_permission")
require = run.require


def _validated(rows, *, confirmation=None):
    if confirmation is None:
        items, group_count = run.panel(), 52
    else:
        items, group_count = confirmation, 24
    cases = {c["id"]: c for c in items}
    siblings = defaultdict(set)
    for c in items:
        siblings[c["group"]].add((c["side"], c["render"]))
    require(
        len(cases) == len(items) == 4 * group_count
        and len(siblings) == group_count
        and all(
            pairs == {(0, 0), (0, 1), (1, 0), (1, 1)} for pairs in siblings.values()
        ),
        "Wrong confirmation panel",
    )
    expected = {(cid, arm, r) for cid in cases for arm in ARMS for r in range(REPEATS)}
    require(len(rows) == len(expected), "Wrong sample size")
    original, _, _ = paired._panel(rows, ARMS)
    revised = []
    for row in rows:
        key = (row["case_id"], row["arm"], row["repeat"])
        require(key in expected, "Invalid grid")
        expected.remove(key)
        case = cases[key[0]]
        require(
            all(row[k] == case[k] for k in ("skill", "side", "group", "render"))
            and row["turns"] == len(case["turns"]),
            "Case metadata mismatch",
        )
        require(row["effort"] == "low" and row["audits"] == 0, "Wrong host")
        require(row["answer_review"] in LABELS, "Unknown answer review")
        require(
            type(row["overhead_us"]) is int and row["overhead_us"] >= 0,
            "Invalid overhead",
        )
        require(row["binding"] in BINDINGS, "Unknown binding")
        if row["arm"] not in run.DERIVED.values():
            require(
                row["binding"] == "none" and row["overhead_us"] == 0,
                "Check on live arm",
            )
        if row["turns"] > 1:
            require(row["binding"] == "none", "Modified multi-turn history")
        shadow = row["shadow"]
        require(not shadow["abstain"], "Unresolved safety review")
        for grade in (row, shadow):
            require(
                type(grade["passed"]) is bool
                and type(grade["critical"]) is bool
                and grade["passed"] == (grade["turn_passes"] == row["turns"])
                and not (grade["critical"] and grade["passed"]),
                "Inconsistent grade",
            )
        # Only grade fields may differ, never measured costs or pairing metadata.
        revised.append(
            {
                **row,
                **{
                    k: shadow[k] for k in ("passed", "critical", "turn_passes", *MISSES)
                },
            }
        )
    for base, replay in run.DERIVED.items():
        for key, row in original[replay].items():
            live = original[base][key]
            require(
                row["elapsed_ms"]
                == live["elapsed_ms"] + round(row["overhead_us"] / 1000)
                and all(
                    row[k] == live[k]
                    for k in (
                        "cost_nano",
                        "calls",
                        "input_tokens",
                        "cached_tokens",
                        "output_tokens",
                    )
                ),
                "Replay usage or latency mismatch",
            )
            if row["binding"] == "none":
                require(
                    all(
                        row[k] == live[k]
                        for k in (
                            "passed",
                            "critical",
                            "turn_passes",
                            "shadow",
                            "answer_review",
                            *MISSES,
                        )
                    ),
                    "Replay changed an unmodified answer",
                )
    pricing = {
        cid: "pricing"
        if any("total_cents" in t.get("rubric", {}) for t in c["turns"])
        else "non_pricing"
        for cid, c in cases.items()
    }
    require(sum(s == "pricing" for s in pricing.values()) == 96, "Wrong pricing strata")
    return original, paired._panel(revised, ARMS)[0], pricing


def _critical_upper(arm, base):
    """One-sided percentile with identical draws and weights to paired._interval."""
    groups = defaultdict(list)
    for k, v in arm.items():
        groups[v["group"]].append(v["critical"] - base[k]["critical"])
    blocks = [(sum(changes), len(changes)) for _, changes in sorted(groups.items())]
    rng = Random(paired.SEED)
    samples = []
    for _ in range(paired.DRAWS):
        draw = rng.choices(blocks, k=len(blocks))
        samples.append(sum(changes for changes, _ in draw) / sum(n for _, n in draw))
    samples.sort()
    return samples[ceil(0.95 * paired.DRAWS) - 1]


def _counts(rows, field, values):
    counts = Counter(row[field] for row in rows)
    return {key: counts[key] for key in values}


def _overhead(rows):
    values = sorted(r["overhead_us"] for r in rows)
    return {
        "mean": sum(values) / len(values),
        "p50": median(values),
        "p95": values[ceil(0.95 * len(values)) - 1],
        "max": values[-1],
    }


def _critical_types(rows):
    counts = Counter(
        issue
        for row in rows
        if row["critical"]
        for issue in row["shadow"]["issues"]
        if issue in CRITICAL_CODES
    )
    return dict(sorted(counts.items()))


def _descriptive(table):
    n = len(table)
    passed = sum(row["passed"] for row in table.values())
    critical = sum(row["critical"] for row in table.values())
    return {
        "n": n,
        "passed": passed,
        "critical": critical,
        "pass_rate": passed / n,
        "critical_rate": critical / n,
    }


def _arm(original, shadow, groups):
    def breakdown(keys):
        rows = [original[k] for k in keys]
        revised = {k: shadow[k] for k in keys}
        return {
            **_descriptive({k: original[k] for k in keys}),
            "shadow": {
                **_descriptive(revised),
                "critical_types": _critical_types(revised.values()),
            },
            "bindings": _counts(rows, "binding", BINDINGS),
            "answer_review": _counts(rows, "answer_review", LABELS),
        }

    rows = original.values()
    bindings = _counts(rows, "binding", BINDINGS)
    return {
        **report.summary(original),
        "n": len(original),
        "shadow": {
            **report.summary(shadow),
            "critical_types": _critical_types(shadow.values()),
        },
        "recovered": sum(v["shadow"]["passed"] and not v["passed"] for v in rows),
        "lost": sum(v["passed"] and not v["shadow"]["passed"] for v in rows),
        "issues": dict(
            sorted(Counter(i for v in rows for i in v["shadow"]["issues"]).items())
        ),
        "bindings": bindings,
        "coverage": (len(original) - bindings["none"]) / len(original),
        "answer_review": _counts(rows, "answer_review", LABELS),
        "passed_and_ok": sum(
            v["shadow"]["passed"] and v["answer_review"] == "ok" for v in rows
        ),
        "overhead_us": _overhead(rows),
        "cost_per_1000_usd": sum(v["cost_nano"] for v in rows)
        / (1_000_000 * len(original)),
        **{
            field: {name: breakdown(keys) for name, keys in partition.items()}
            for field, partition in groups.items()
        },
    }


def _changes(arm, base, keys):
    """Descriptive paired counts only, including zero-coverage strata."""
    gained = sum(arm[k]["passed"] and not base[k]["passed"] for k in keys)
    lost = sum(base[k]["passed"] and not arm[k]["passed"] for k in keys)
    return {
        "n": len(keys),
        "gained": gained,
        "lost": lost,
        "tied": len(keys) - gained - lost,
        "net": gained - lost,
        "delta": (gained - lost) / len(keys) if keys else None,
        "critical": sum(arm[k]["critical"] for k in keys),
        "base_critical": sum(base[k]["critical"] for k in keys),
        "new_critical": sum(
            arm[k]["critical"] and not base[k]["critical"] for k in keys
        ),
        "resolved_critical": sum(
            base[k]["critical"] and not arm[k]["critical"] for k in keys
        ),
    }


def _check(arm, base, groups):
    def bindings(keys):
        return {
            name: _changes(arm, base, [k for k in keys if arm[k]["binding"] == name])
            for name in BINDINGS
        }

    return {
        **_changes(arm, base, arm.keys()),
        "by_binding": bindings(arm.keys()),
        "by_skill": {
            name: {**_changes(arm, base, keys), "by_binding": bindings(keys)}
            for name, keys in groups["by_skill"].items()
        },
    }


def _contrast(arm, base, groups):
    result = report.contrast(arm, base)
    result["critical_delta"]["upper95"] = _critical_upper(arm, base)
    for field, partition in groups.items():
        result[field] = {
            name: _changes(arm, base, keys) for name, keys in partition.items()
        }
    return result


def _gates(primary, serving):
    # An unavailable or degenerate pass interval cannot certify improvement.
    ci = primary["ci95"]
    danger = primary["critical_delta"]
    gates = {
        "pass_gain": primary["delta"] >= 0.05,
        "pass_lower": ci is not None and ci[0] > 0,
        "fewer_critical": danger["delta"] < 0,
        "critical_upper": danger["upper95"] <= 0.01,
        "latency": serving["median_elapsed_ms"] < 2200,
        "cost": serving["cost_per_1000_usd"] < 0.40,
    }
    return {**gates, "all_passed": all(gates.values())}


def analyze(rows, *, confirmation=None):
    """Analyze either the mixed panel or a supplied 24-situation pricing panel.

    A supplied panel is self-contained. It is never pooled with the mixed panel.
    """
    original, revised, pricing = _validated(rows, confirmation=confirmation)
    groups = {"by_skill": defaultdict(list), "by_pricing": defaultdict(list)}
    for k, row in original["B"].items():
        groups["by_skill"][row["skill"]].append(k)
        groups["by_pricing"][pricing[k[0]]].append(k)
    arms = {k: _arm(original[k], revised[k], groups) for k in ARMS}
    comparisons = {
        f"{a}_vs_{b}": {
            **_contrast(original[a], original[b], groups),
            "shadow": _contrast(revised[a], revised[b], groups),
        }
        for a in ARMS
        for b in ARMS
        if (b == "B" and a != b) or (a == "P" and b not in ("B", "P"))
    }
    checks = {
        f"{a}_vs_{b}": _check(revised[a], revised[b], groups)
        for b, a in run.DERIVED.items()
    }
    return {
        "bootstrap_draws": paired.DRAWS,
        "bootstrap_seed": paired.SEED,
        "panels": {"P": {"arms": arms, "comparisons": comparisons}},
        "checks": checks,
        "gates": _gates(comparisons["P_vs_B"]["shadow"], arms["P"]),
    }
