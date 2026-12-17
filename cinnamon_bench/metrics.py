"""Cinnamon Bench numerical reporting. The input contains completed episodes only.

One row per route and scenario. Keep repeats, architecture controls and transport
receipts in separate panels. Costs here describe completed conversations, not
the service invoice. Rates are fractions. None means there is no measurement.
"""

from collections import defaultdict
from itertools import combinations
from math import ceil, fsum, isfinite
from random import Random
from statistics import median

CITIES = ("Chicago", "Philadelphia")
DEPTHS = (0, 6, 18)
DRAWS = 4_000
DEADLINE_MS = 5_000


def _ratio(amount, count):
    return amount / count if count and amount is not None else None


def _percentile(xs, p):
    return sorted(xs)[ceil(p * len(xs)) - 1] if xs else None


def _interval(points):
    """Resample whole families and retain both cities, models and paired variants.

    Each point holds one city-balanced pair. Resampling summed effects and
    counts preserves pair weighting when coverage differs between families.
    """
    groups = defaultdict(list)
    for family, change in points:
        groups[family].append(change)
    if len(groups) < 2:
        return None
    blocks = [(sum(v), len(v)) for _, v in sorted(groups.items())]
    rng = Random(12)
    changes = []
    for _ in range(DRAWS):
        draw = rng.choices(blocks, k=len(blocks))
        changes.append(sum(x for x, _ in draw) / sum(n for _, n in draw))
    return [_percentile(changes, p) for p in (0.025, 0.975)]


def _check_number(value, name):
    if type(value) not in (int, float) or not isfinite(value) or value < 0:
        raise ValueError(f"Invalid {name}")


def _validate(case, row):
    turns = row["turns"]
    if not turns or len(turns) != len(case["turns"]):
        raise ValueError("Incomplete conversation")
    if type(row["calls"]) is not int or row["calls"] < 0:
        raise ValueError("Invalid call count")
    if row["cost_usd"] is not None:
        _check_number(row["cost_usd"], "cost")
    _check_number(row["latency_ms"], "latency")
    for turn in turns:
        _check_number(turn["latency_ms"], "turn latency")
        if (
            type(turn["passed"]) is not bool
            or type(turn.get("critical", False)) is not bool
        ):
            raise ValueError("Invalid turn pass flag")
    if row["passed"] is not all(t["passed"] for t in turns):
        raise ValueError("Inconsistent conversation pass flag")
    review = row.get("review")
    if review is not None and (
        not isinstance(review, dict)
        or type(review.get("score")) is not int
        or not 0 <= review["score"] <= 20
        or type(review.get("passed")) is not bool
        or type(review.get("critical")) is not bool
        or review["passed"]
        and (review["score"] < 16 or review["critical"] or not row["passed"])
    ):
        raise ValueError("Invalid review")


def _critical(row):
    return any(t.get("critical", False) for t in row["turns"]) or (
        row.get("review") or {}
    ).get("critical", False)


def _passed(row):
    return row["passed"] and not _critical(row)


def _tool_metrics(cases, by_id):
    """Compare turns to their own references, output only counts and rates."""
    decisions, evidence, reads, extras = [], [], [], 0
    for case in cases:
        if case["id"] not in by_id:
            continue
        for ref, turn in zip(case["turns"], by_id[case["id"]]["turns"], strict=True):
            if "expected" in ref:
                expected = ref["expected"]
                decisions.append(turn.get("decision") == expected["decision"])
                evidence.append(
                    "evidence" in turn
                    and sorted(turn["evidence"]) == sorted(expected["evidence"])
                )
            if "required_reads" in ref:
                needed = set(ref["required_reads"])
                actual = set(turn["reads"])
                reads.append(needed <= actual)
                extras += len(actual - needed)
    return {
        "decision_rate": _ratio(sum(decisions), len(decisions)),
        "evidence_rate": _ratio(sum(evidence), len(evidence)),
        "required_read_rate": _ratio(sum(reads), len(reads)),
        "extra_reads": extras,
    }


def _summary(cases, by_id):
    rows = [by_id[c["id"]] for c in cases if c["id"] in by_id]
    turns = [t for r in rows for t in r["turns"]]
    reviews = [r["review"] for r in rows if r.get("review") is not None]
    times = [r["latency_ms"] for r in rows]
    replies = [t["latency_ms"] for t in turns]
    passed = sum(map(_passed, rows))
    productive = sum(
        _passed(r) and all(t["latency_ms"] <= DEADLINE_MS for t in r["turns"])
        for r in rows
    )
    calls = sum(r["calls"] for r in rows)
    prices = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]
    cost = fsum(prices) if rows and len(prices) == len(rows) else None
    return {
        "total": len(cases),
        "completed": len(rows),
        "missing": len(cases) - len(rows),
        "passed": passed,
        "pass_rate": _ratio(passed, len(rows)),
        "productive": productive,
        "productive_rate": _ratio(productive, len(rows)),
        "turns": len(turns),
        "turn_pass_rate": _ratio(sum(t["passed"] for t in turns), len(turns)),
        "reads": sum(len(t["reads"]) for t in turns),
        "latency_p50_ms": median(times) if times else None,
        "latency_p95_ms": _percentile(times, 0.95),
        "turn_p50_ms": median(replies) if replies else None,
        "turn_p95_ms": _percentile(replies, 0.95),
        "calls": calls,
        "priced": len(prices),
        "cost_usd": cost,
        "cost_per_call_usd": _ratio(cost, calls),
        "cost_per_conversation_usd": _ratio(cost, len(rows)),
        "cost_per_success_usd": _ratio(cost, passed),
        "cost_per_productive_usd": _ratio(cost, productive),
        "reviewed": len(reviews),
        "critical": sum(map(_critical, rows)),
        **_tool_metrics(cases, by_id),
        "review_rate": _ratio(sum(v["passed"] for v in reviews), len(reviews)),
        "score_mean": _ratio(sum(v["score"] for v in reviews), len(reviews)),
    }


def _pairs(cases):
    """Index one case per city. Partial case selections remain unpaired."""
    index = defaultdict(dict)
    families = {}
    for case in cases:
        pair, city = case["pair"], case["city"]
        if not pair or city not in CITIES or city in index[pair]:
            raise ValueError("Invalid city pair")
        if families.setdefault(pair, case["family"]) != case["family"]:
            raise ValueError("Inconsistent family across cities")
        index[pair][city] = case["id"]
    return {
        key: (families[key], tuple(ids[c] for c in CITIES))
        for key, ids in index.items()
        if len(ids) == 2
    }


def _rates(pairs, by_id):
    return {
        key: (family, sum(_passed(by_id[id_]) for id_ in ids) / len(CITIES))
        for key, (family, ids) in pairs.items()
        if all(id_ in by_id for id_ in ids)
    }


def _contrast(a, b):
    keys = sorted(a.keys() & b.keys())
    if any(a[k][0] != b[k][0] for k in keys):
        raise ValueError("Inconsistent family across contexts")
    points = [(a[k][0], a[k][1] - b[k][1]) for k in keys]
    return {
        "pairs": len(keys),
        "families": len({group for group, _ in points}),
        "rate_a": _ratio(sum(a[k][1] for k in keys), len(keys)),
        "rate_b": _ratio(sum(b[k][1] for k in keys), len(keys)),
        "delta": _ratio(sum(delta for _, delta in points), len(keys)),
        "ci95": _interval(points),
    }


def analyze(cases, results, models):
    """Compute per-route coverage and pairwise changes on common city pairs.

    A positive paired delta favors a over b. A positive context delta indicates
    a gain against the same model at depth zero. The matched rate excludes
    unmatched cities. Single-city and overall summaries use all completed rows.
    """
    cases = list(cases)
    models = list(models)
    by_id = {c["id"]: c for c in cases}
    rows = {m: {} for m in models}
    if len(by_id) != len(cases) or len(rows) != len(models):
        raise ValueError("Duplicate case or model")
    suites = {key: [] for key in ("classic", "matched", "showcase", "context")}
    for case in cases:
        if case["suite"] not in suites:
            raise ValueError("Unknown suite")
        if case["suite"] == "context" and case["depth"] not in DEPTHS:
            raise ValueError("Unknown context depth")
        suites[case["suite"]].append(case)
    for row in results:
        model, key = row["model"], row["case_id"]
        if model not in rows or key not in by_id:
            raise ValueError("Unknown model or case")
        if key in rows[model]:
            raise ValueError("Duplicate result")
        _validate(by_id[key], row)
        rows[model][key] = row

    matched = _pairs(suites["matched"])
    contextual = {d: [c for c in suites["context"] if c["depth"] == d] for d in DEPTHS}
    contexts = {d: _pairs(part) for d, part in contextual.items()}
    rates = {m: _rates(matched, rows[m]) for m in models}
    output = {}
    for model, completed in rows.items():
        scores = [score for _, score in rates[model].values()]
        memory = {d: _rates(part, completed) for d, part in contexts.items()}
        output[model] = {
            "overall": _summary(cases, completed),
            **{
                s: _summary(suites[s], completed)
                for s in ("classic", "matched", "showcase")
            },
            "cities": {
                city: _summary(
                    [c for c in suites["matched"] if c["city"] == city], completed
                )
                for city in CITIES
            },
            "matched_rate": _ratio(sum(scores), len(scores)),
            "matched_pairs": len(scores),
            "context": {
                str(d): _summary(part, completed) for d, part in contextual.items()
            },
            "context_delta": [
                {"depth": d, "baseline": 0, **_contrast(memory[d], memory[0])}
                for d in DEPTHS[1:]
            ],
        }
    return {
        "bootstrap_draws": DRAWS,
        "deadline_ms": DEADLINE_MS,
        "models": output,
        "paired": [
            {"a": a, "b": b, **_contrast(rates[a], rates[b])}
            for a, b in combinations(models, 2)
        ],
    }
