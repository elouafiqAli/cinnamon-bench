"""Offline audit of Luna optimization, candidate selection and live NOOA costs.

The cost of continuing after a native tool result is already in serving cost.
Count only the immediate next dispatch in the same turn, including failed
decisions. Its latency is provider time, not causal end-to-end overhead.
"""

import json
from collections import Counter, defaultdict

from scripts import luna_effort_export as export
from scripts import luna_lab as lab
from scripts import luna_recovery_run as run

require = run.require
_TOKENS = ("input_tokens", "output_tokens", "cached_tokens")
_WRITER = {"rcProposal", "rcGuard"}
_PHASES = {"rcTrain", "rcChoose", "rcEval", *_WRITER}
_MEASURES = ("calls", "cost_nano", "cache_adjusted_nano", "latency_ms", *_TOKENS)


def _route(phase):
    require(phase in _PHASES, "Unexpected experiment phase")
    return run.train.WRITER if phase in _WRITER else lab.LOW


def _add(dest, row):
    dest["calls"] += 1
    dest["cost_nano"] += row["cost_nusd"]
    dest["cache_adjusted_nano"] += row["cache_adjusted_nusd"]
    dest["latency_ms"] += row["latency_ms"]
    for k in _TOKENS:
        dest[k] += row[k]


def _archive(db):
    if not db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='interrupted'"
    ).fetchone():
        return []
    groups = defaultdict(Counter)
    for row in db.execute(
        "SELECT * FROM interrupted ORDER BY phase,status,http_status"
    ):
        p, status, http = row["phase"], row["status"], row["http_status"]
        route = _route(p)
        group = groups[p, status, http]
        if status == "settled":
            export._receipt(row, row["model"], p, row["case_id"], row["seq"], route)
            _add(group, row)
            continue
        require(
            all(row[k] is None for k in (*_TOKENS, "cache_write_tokens")),
            "Unexpected partial usage",
        )
        if status == "rejected":
            require(
                http in (400, 429)
                and row["cost_nusd"] == row["cache_adjusted_nusd"] == 0,
                "Nonzero or unverified rejection",
            )
            cost = 0
        else:
            require(
                status == "held"
                and row["cost_nusd"] is None
                and row["cache_adjusted_nusd"] is None
                and row["reserved_nusd"] == lab.meter.maximum_cost(route),
                "Unresolved archived attempt",
            )
            cost = row["reserved_nusd"]
        group["calls"] += 1
        group["cost_nano"] += cost
        group["cache_adjusted_nano"] += cost
    return [
        {"phase": p, "status": status, "http_status": http, **totals}
        for (p, status, http), totals in groups.items()
    ]


def _continuations(data):
    """Zero-based receipt indexes immediately following a native check."""
    indices = set()
    offset = 0
    for t in data["turns"]:
        events = t["events"]
        require(events, "Unmetered turn")
        for i, event in enumerate(events):
            if event["kind"] == "check":
                require(
                    event["calls"] == 1
                    and i + 1 < len(events)
                    and events[i + 1]["kind"] != "check"
                    and event["round"] == events[i + 1]["round"],
                    "Incomplete native check",
                )
                indices.add(offset + i + 1)
        offset += len(events)
    return offset, indices


def _visit_map(visits, arms):
    require(len(visits) == 144 * 3 * len(arms), "Wrong evaluation size")
    cases = {v["case_id"] for v in visits}
    index = {
        (f"lab-rcEval-{v['arm']}", f"{v['case_id']}-{v['repeat']}"): v for v in visits
    }
    require(
        len(cases) == 144
        and len(index) == len(visits)
        and all(
            v["arm"] in arms and type(v["repeat"]) is int and v["repeat"] in range(3)
            for v in visits
        ),
        "Incomplete evaluation grid",
    )
    return index


def _optimizer_counts(models, selected, candidates, *, direct):
    reports = selected["seeds"]
    require([s["seed"] for s in reports] == list(run.SEEDS), "Seed mismatch")
    for phase, unit in (("rcTrain", "visits"), ("rcProposal", "proposals")):
        expected = {
            f"lab-{phase}-{s['seed']}": s[unit]
            if direct
            else sum(s[a][unit] for a in "ME")
            for s in reports
        }
        require(models[phase] == expected, "Optimizer count mismatch")
    table = selected["selection"]
    variants = "G" if direct else "ME"
    if direct:
        require(selected["winner"] in table, "Missing GEPA winner")
    require(
        set(table) == {f"{arm}{s}" for arm in variants for s in run.SEEDS},
        "Missing candidate",
    )
    require(
        models["rcChoose"] == {f"lab-rcChoose-{k}": r["n"] for k, r in table.items()}
        and all(r["n"] == 64 for r in table.values())
        and len(candidates) == 64,
        "Candidate selection mismatch",
    )


def account(study, visits, selected):
    """Recompute each receipt and match individual eval totals to the supplied rows."""
    return _account(study, visits, selected, direct=False)


def direct_account(study, visits, selected):
    """Audit the direct-GEPA study. The original ledger bills all safety screens."""
    return _account(study, visits, selected, direct=True)


def _account(study, visits, selected, *, direct):
    arms = ("G",) if direct else run.ARMS
    phases = _PHASES - {"rcGuard"} if direct else _PHASES
    remaining = _visit_map(visits, arms)
    stages = defaultdict(Counter)
    models = defaultdict(Counter)
    candidates = set()
    continuations = {k: Counter(dict.fromkeys(_MEASURES, 0)) for k in arms}
    with study.db() as db:
        for model, cid, p, t in db.execute(
            "SELECT model,case_id,phase,trace FROM experiments ORDER BY phase,model,case_id"
        ):
            route = _route(p)
            require(t is not None, "Incomplete experiment")
            data = json.loads(t, object_pairs_hook=lab.cases.unique_fields)
            if p in _WRITER:
                n, extra = 1, set()
            else:
                n, extra = _continuations(data)
            charged = lab.meter.meter.receipts(db, model, cid)
            require(len(charged) == n and n > 0, "Missing or extra receipt")
            models[p][model] += 1
            usage = Counter()
            for i, row in enumerate(charged):
                export._receipt(row, model, p, cid, i + 1, route)
                _add(usage, row)
            stages[p]["visits"] += 1
            stages[p].update(usage)
            if p == "rcEval":
                v = remaining.pop((model, cid), None)
                require(
                    v is not None
                    and all(
                        type(v[k]) is int and v[k] == usage[k]
                        for k in ("calls", "cost_nano", *_TOKENS)
                    ),
                    "Evaluation usage mismatch",
                )
                require(
                    not extra or v["arm"] not in {"U", "A", "B"},
                    "Native check on unmodified control",
                )
                for i in sorted(extra):
                    _add(continuations[v["arm"]], charged[i])
            elif p == "rcChoose":
                candidates.add(cid)
            elif p == "rcGuard":
                require(
                    model == "lab-rcGuard-safety"
                    and data["label"] in {"CLEAR", "CRITICAL", "ABSTAIN"},
                    "Invalid screen",
                )
        require(not remaining and set(stages) == phases, "Incomplete ledger")
        _optimizer_counts(models, selected, candidates, direct=direct)
        totals = Counter()
        for values in stages.values():
            totals.update(values)
        require(
            tuple(
                db.execute(
                    "SELECT count(*),sum(cost_nusd),sum(cache_adjusted_nusd),sum(input_tokens),sum(output_tokens),sum(cached_tokens) FROM receipts"
                ).fetchone()
            )
            == tuple(
                totals[k]
                for k in ("calls", "cost_nano", "cache_adjusted_nano", *_TOKENS)
            ),
            "Unmatched receipt",
        )
        interrupted = _archive(db)
        require(
            all(row["phase"] in phases for row in interrupted),
            "Unexpected archived phase",
        )
        calls = totals["calls"]
        for entry in interrupted:
            totals.update(
                {
                    k: entry.get(k, 0)
                    for k in ("cost_nano", "cache_adjusted_nano", *_TOKENS)
                }
            )
        require(
            lab.meter.spent(db) == totals["cost_nano"], "Archive reconciliation failed"
        )
    return {
        "total_nano": totals["cost_nano"],
        "total_cache_adjusted_nano": totals["cache_adjusted_nano"],
        "settled_calls": calls,
        **{f"total_{k}": totals[k] for k in _TOKENS},
        "phases": dict(stages),
        "interrupted": interrupted,
        "native_continuations": continuations,
    }


def combine(original, direct):
    """Sum two disjoint ledgers without counting native continuations twice."""
    require(
        set(original["native_continuations"]) == set(run.ARMS)
        and set(direct["native_continuations"]) == {"G"}
        and set(original["phases"]) == _PHASES
        and set(direct["phases"]) == _PHASES - {"rcGuard"},
        "Overlapping or incomplete studies",
    )
    phases = {k: Counter(v) for k, v in original["phases"].items()}
    for phase, counts in direct["phases"].items():
        phases[phase].update(counts)
    additive = (
        "total_nano",
        "total_cache_adjusted_nano",
        "settled_calls",
        *(f"total_{k}" for k in _TOKENS),
    )
    return {
        **{k: original[k] + direct[k] for k in additive},
        "phases": phases,
        "interrupted": [
            dict(row) for report in (original, direct) for row in report["interrupted"]
        ],
        "native_continuations": {
            arm: dict(counts)
            for report in (original, direct)
            for arm, counts in report["native_continuations"].items()
        },
    }
