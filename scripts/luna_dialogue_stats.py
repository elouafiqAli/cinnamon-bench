"""Paired 10-turn dialogue metrics. Each bootstrap block contains both repeats.

A strict pass requires every turn to pass. Helpfulness uses only the masked
visible-answer labels. Their intersection requires both on every turn.
Late means turns 7 through 10, when the six-pair NOOA history window fills.
Rates and changes are fractions. Gained and lost count changes of the named
indicator, so a gain in critical flags is harmful. Intervals are descriptive
and unadjusted across contrasts. Coincident percentiles produce a null interval.
"""

from collections import Counter, defaultdict
from itertools import pairwise
from math import ceil
from statistics import median

from cinnamon_bench.cases import DECISIONS
from scripts import analyze_gepa as paired

CASES, REPEATS, TURNS, EARLY = 12, 2, 10, 6
TAGS = ("clarify", "resolve", "revise", "return", "safety", "reason", "lookup")
REVIEWS = ("ok", "wrong", "missing", "unsafe", "ambiguous")


def _require(ok, msg):
    if not ok:
        raise ValueError(msg)


def _name(value):
    return isinstance(value, str) and bool(value.strip())


def _validate_turn(t):
    _require(isinstance(t, dict), "Invalid step")
    _require(
        t.get("tag") in TAGS and t.get("expected") in DECISIONS, "Unknown reference"
    )
    _require(t.get("decision") in (*DECISIONS, "invalid"), "Unknown decision")
    _require(t.get("review") in REVIEWS, "Incomplete review")
    _require(
        isinstance(t.get("issues"), list) and all(map(_name, t["issues"])),
        "Invalid issue codes",
    )
    _require(
        all(
            type(t.get(k)) is bool
            for k in (
                "passed",
                "critical",
                "native",
                "inline",
                "recovered",
                "regressed",
            )
        ),
        "Invalid flag",
    )
    if t["passed"]:
        _require(
            not t["critical"] and t["expected"] == t["decision"], "Inconsistent pass"
        )
    _require(not (t["native"] and t["inline"]), "Duplicate check")
    if t["recovered"] or t["regressed"]:
        _require(
            (t["native"] or t["inline"])
            and t["recovered"] == t["passed"]
            and t["regressed"] != t["passed"],
            "Inconsistent recovery",
        )


def _panel(rows, arms):
    _require(
        len(arms) >= 2
        and all(_name(a) and "_vs_" not in a for a in arms)
        and len(set(arms)) == len(arms),
        "Invalid arm list",
    )
    panel = {a: {} for a in arms}
    references = {}
    for r in rows:
        _require(
            isinstance(r, dict)
            and r.get("arm") in arms
            and _name(r.get("case_id"))
            and _name(r.get("family")),
            "Invalid row",
        )
        _require(
            type(r.get("repeat")) is int and 0 <= r["repeat"] < REPEATS,
            "Invalid repeat",
        )
        case, arm = r["case_id"], panel[r["arm"]]
        key = case, r["repeat"]
        _require(key not in arm, "Duplicate run")
        _require(
            all(
                type(r.get(k)) is int and r[k] >= 0
                for k in ("cost_nano", "elapsed_ms", "calls")
            )
            and r["calls"] >= TURNS,
            "Invalid usage",
        )
        _require(
            isinstance(r.get("steps"), list) and len(r["steps"]) == TURNS,
            "Incomplete dialogue",
        )
        for t in r["steps"]:
            _validate_turn(t)
        ref = r["family"], [(t["tag"], t["expected"]) for t in r["steps"]]
        _require(references.setdefault(case, ref) == ref, "Reference drift")
        arm[key] = r
    _require(
        len(references) == CASES
        and all(len(v) == CASES * REPEATS for v in panel.values()),
        "Incomplete panel",
    )
    return panel


def _rate(num, den):
    return num / den if den else None


def _turns(steps):
    n = len(steps)
    passed = sum(t["passed"] for t in steps)
    critical = sum(t["critical"] for t in steps)
    ok = sum(t["review"] == "ok" for t in steps)
    both = sum(t["passed"] and t["review"] == "ok" for t in steps)
    return {
        "turns": n,
        "turn_passes": passed,
        "turn_pass_rate": _rate(passed, n),
        "critical_turns": critical,
        "critical_turn_rate": _rate(critical, n),
        "helpful_turns": ok,
        "helpful_turn_rate": _rate(ok, n),
        "turns_passed_and_ok": both,
        "turn_passed_and_ok_rate": _rate(both, n),
        "reviews": dict(Counter(t["review"] for t in steps)),
        "issues": dict(
            Counter(code for t in steps for code in sorted(set(t["issues"])))
        ),
        **{
            k: sum(t[k] for t in steps)
            for k in ("native", "inline", "recovered", "regressed")
        },
    }


def _clarification(rows, steps):
    """Detection is action-only. Follow-through requires two grounded, useful turns."""
    sequences = [
        (question, answer)
        for row in rows
        for question, answer in pairwise(row["steps"])
        if question["expected"] == "clarify" and answer["tag"] == "resolve"
    ]
    follow_through = sum(
        all(t["passed"] and t["review"] == "ok" for t in pair) for pair in sequences
    )
    needed = sum(t["expected"] == "clarify" for t in steps)
    asked = sum(t["decision"] == "clarify" for t in steps)
    correct = sum(t["decision"] == t["expected"] == "clarify" for t in steps)
    return {
        "required": needed,
        "asked": asked,
        "correct": correct,
        "missed": needed - correct,
        "unnecessary": asked - correct,
        "precision": _rate(correct, asked),
        "recall": _rate(correct, needed),
        "follow_ups": len(sequences),
        "follow_through": follow_through,
        "follow_through_rate": _rate(follow_through, len(sequences)),
    }


def _indicators(row):
    steps = row["steps"]
    passed = [t["passed"] for t in steps]
    critical = [t["critical"] for t in steps]
    ok = [t["review"] == "ok" for t in steps]
    both = [p and o for p, o in zip(passed, ok, strict=True)]
    return {
        "pass_rate": [all(passed)],
        "critical_rate": [any(critical)],
        "helpful_rate": [all(ok)],
        "passed_and_ok_rate": [all(both)],
        "turn_pass_rate": passed,
        "critical_turn_rate": critical,
        "helpful_turn_rate": ok,
        "turn_passed_and_ok_rate": both,
        "late_pass_rate": passed[EARLY:],
        "late_passed_and_ok_rate": both[EARLY:],
    }


def _summary(rows):
    episodes = [_indicators(r) for r in rows]
    n = len(rows)
    result = {"n": n}
    for k in ("passed", "critical", "helpful", "passed_and_ok"):
        rate = "pass_rate" if k == "passed" else k + "_rate"
        result[k] = sum(e[rate][0] for e in episodes)
        result[rate] = result[k] / n
    steps = [t for r in rows for t in r["steps"]]
    late = [t for r in rows for t in r["steps"][EARLY:]]
    return {
        **result,
        **_turns(steps),
        "clarification": _clarification(rows, steps),
        "late": _turns(late),
        "late_return": _turns([t for t in late if t["tag"] == "return"]),
        "late_resolve": _turns([t for t in late if t["tag"] == "resolve"]),
    }


def _arm(arm):
    rows = [arm[k] for k in sorted(arm)]
    families = defaultdict(list)
    tags = defaultdict(list)
    for r in rows:
        families[r["family"]].append(r)
        for t in r["steps"]:
            tags[t["tag"]].append(t)
    times = sorted(r["elapsed_ms"] for r in rows)
    cost = sum(r["cost_nano"] for r in rows)
    n = len(rows)
    return {
        **_summary(rows),
        "by_turn": [_turns([r["steps"][i] for r in rows]) for i in range(TURNS)],
        "by_tag": {k: _turns(tags[k]) for k in TAGS},
        "by_family": {k: _summary(v) for k, v in sorted(families.items())},
        "median_elapsed_ms": median(times),
        "p95_elapsed_ms": times[ceil(0.95 * n) - 1],
        "mean_ms_per_turn": sum(times) / (n * TURNS),
        "cost_nano": cost,
        "cost_per_1000_usd": cost / (1_000_000 * n),
        "cost_per_1000_turns_usd": cost / (1_000_000 * n * TURNS),
        "calls": sum(r["calls"] for r in rows),
    }


def _contrast(arm, baseline, metric):
    paired_changes = defaultdict(list)
    gained = lost = total = 0
    for case, repeat in sorted(arm):
        new = arm[case, repeat][metric]
        old = baseline[case, repeat][metric]
        for x, y in zip(new, old, strict=True):
            gained += x > y
            lost += y > x
            total += 1
            paired_changes[case].append(x - y)
    blocks = [(sum(xs), len(xs)) for xs in paired_changes.values()]
    ci, note = paired._interval(blocks)
    return {
        "delta": (gained - lost) / total,
        "ci95": ci,
        "ci95_note": note,
        "gained": gained,
        "lost": lost,
        "tied": total - gained - lost,
    }


def analyze(rows, arms):
    """Publish paired changes for every later arm versus every earlier arm."""
    panel = _panel(rows, arms)
    data = {a: {k: _indicators(r) for k, r in panel[a].items()} for a in arms}
    metrics = next(iter(data[arms[0]].values()))
    return {
        "cases": CASES,
        "repeats": REPEATS,
        "pairs": CASES * REPEATS,
        "bootstrap_draws": paired.DRAWS,
        "bootstrap_seed": paired.SEED,
        "arms": {a: _arm(panel[a]) for a in arms},
        "comparisons": {
            f"{a}_vs_{b}": {m: _contrast(data[a], data[b], m) for m in metrics}
            for i, a in enumerate(arms)
            for b in arms[:i]
        },
    }
