"""Offline reconciliation of the gated dialogue study, including partial spend.

A model dispatch can batch several reads. A native check's continuation is a
second dispatch, already included in actor spend. Archive totals are separate
from the successful-visit phase counts and included once in the grand total.
"""

import json
import math
import re
from collections import Counter, defaultdict

from scripts import luna_dialogue_run as run
from scripts import luna_dialogue_search as search
from scripts import luna_effort_export as export
from scripts import luna_lab as lab
from scripts import luna_recovery_account as costs

require = run.require
ARMS = tuple("BHKDSMECRNG")
_WRITERS = {"dlgWrite", "dialProbe"}
_GRID = {
    "dlgPilot": ("train", tuple(run.PILOT), 1),
    "dlgSelect": ("select", ARMS, 1),
    "dlgEval": ("fresh", ARMS, 2),
}
_ALLOWED = {phase: arms for phase, (_, arms, _) in _GRID.items()}
_ALLOWED.update(
    dlgTrain=tuple(run.SETTINGS), dlgWrite=tuple(run.SETTINGS), dialProbe=("writer",)
)
_TOKEN_FIELDS = ("input_tokens", "output_tokens", "cached_tokens")


def _route(phase, model):
    require(
        phase in _ALLOWED and model in {f"lab-{phase}-{k}" for k in _ALLOWED[phase]},
        "Unknown phase or arm",
    )
    return run.writer.WRITER if phase in _WRITERS else lab.LOW


def _archive(db):
    if not db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='interrupted'"
    ).fetchone():
        return []
    grouped = defaultdict(Counter)
    for r in db.execute(
        "SELECT * FROM interrupted ORDER BY phase, status, http_status"
    ):
        p, model, cid, status, code = (
            r[k] for k in ("phase", "model", "case_id", "status", "http_status")
        )
        route = _route(p, model)
        totals = grouped[p, status, code]
        if status == "settled":
            export._receipt(r, model, p, cid, r["seq"], route)
            costs._add(totals, r)
        elif status == "held":
            # Usage unavailable. Never convert a reserve into a paid or free call.
            amount = lab.meter.maximum_cost(route)
            require(
                code is None
                and r["reserved_nusd"] == amount
                and type(r["latency_ms"]) in (int, float)
                and math.isfinite(r["latency_ms"])
                and r["latency_ms"] > 0
                and all(
                    r[k] is None
                    for k in (
                        *_TOKEN_FIELDS,
                        "cache_write_tokens",
                        "cost_nusd",
                        "cache_adjusted_nusd",
                    )
                ),
                "Unverified reserve",
            )
            totals.update(
                calls=1,
                cost_nano=amount,
                cache_adjusted_nano=amount,
                unresolved_nano=amount,
            )
        else:
            require(
                status == "rejected"
                and code in (400, 429)
                and r["cost_nusd"] == r["cache_adjusted_nusd"] == 0
                and all(r[k] is None for k in (*_TOKEN_FIELDS, "cache_write_tokens")),
                "Unknown or charged archived rejection",
            )
            totals["calls"] += 1
            totals["cost_nano"] += 0
            totals["cache_adjusted_nano"] += 0
    return [
        {"phase": p, "status": s, "http_status": h, **v}
        for (p, s, h), v in grouped.items()
    ]


def _check_optimizer(train, tune, visited, writers):
    for arm, (method, _, _) in run.SETTINGS.items():
        n = visited[arm]
        blocks = n[next(iter(tune))]
        require(
            blocks and all(n[k] == blocks for k in tune), "Incomplete validation block"
        )
        reflections = sum(n[k] for k in train)
        if method == "M":
            require(
                blocks == search.TRIALS + 1
                and not reflections
                and writers[arm] == len(search.TIPS),
                "MIPROv2 budget drift",
            )
        else:
            total = n.total()
            require(
                search.TARGET <= total < search.TARGET + 2 * search.BATCH + len(tune)
                and writers[arm] > 0
                and reflections == 2 * search.BATCH * writers[arm]
                and all(n[k] % 2 == 0 for k in train),
                "GEPA budget drift",
            )


def _match(v, data, usage):
    optional = [field for field in _TOKEN_FIELDS if field in v]
    require(
        isinstance(v["steps"], list)
        and len(v["steps"]) == len(data["turns"])
        and type(v["elapsed_ms"]) is int
        and v["elapsed_ms"] == export._elapsed(data)
        and usage["latency_ms"] <= v["elapsed_ms"] + 0.5 + usage["calls"] * 0.00005
        and all(
            type(v[k]) is int and v[k] == usage[k]
            for k in ("calls", "cost_nano", *optional)
        ),
        "Projection usage mismatch",
    )


def account(study, rows):
    """Validate the completed six-phase study and return answer-free usage."""
    panels = {
        s: {c["id"]: len(c["turns"]) for c in run.d.load(s)} for s in run.d.SPLITS
    }
    grid = {
        (phase, arm, f"{key}-{r}"): length
        for phase, (split, arms, repeats) in _GRID.items()
        for arm in arms
        for key, length in panels[split].items()
        for r in range(repeats)
    }
    projected = {}
    for v in rows:
        arm, r = v["arm"], v["repeat"]
        k = ("dlgEval", arm, f"{v['case_id']}-{r}")
        require(
            type(r) is int and k in grid and k not in projected,
            "Invalid projected episode",
        )
        projected[k] = v
    optimizer = defaultdict(Counter)
    writers = Counter()
    phases = defaultdict(Counter)
    continuations = {k: Counter(calls=0, cost_nano=0) for k in ARMS}
    by_arm = defaultdict(Counter)
    training = panels["train"] | panels["tune"]
    with study.db() as db:
        for model, cid, p, raw in db.execute(
            "SELECT model,case_id,phase,trace FROM experiments ORDER BY phase,model,case_id"
        ):
            route = _route(p, model)
            arm = model.rsplit("-", 1)[1]
            require(raw is not None, "Incomplete experiment")
            data = json.loads(raw, object_pairs_hook=lab.cases.unique_fields)
            if p in _WRITERS:
                require("turns" not in data, "Unexpected writer conversation")
                n, extra = 1, set()
                if p == "dlgWrite":
                    writers[arm] += 1
            else:
                n, extra = costs._continuations(data)
                if p == "dlgTrain":
                    key = cid.rsplit("-", 2)[0]
                    require(
                        key in training
                        and re.fullmatch(
                            r"[0-9a-f]{64}-[1-9][0-9]*", cid[len(key) + 1 :]
                        ),
                        "Invalid training key",
                    )
                    length = training[key]
                    optimizer[arm][key] += 1
                else:
                    length = grid.pop((p, arm, cid), None)
                require(
                    len(data["turns"]) == length and not (arm == "B" and extra),
                    "Unexpected actor episode",
                )
            charges = lab.meter.meter.receipts(db, model, cid)
            require(len(charges) == n and n > 0, "Missing or extra dispatch")
            usage = Counter(visits=1)
            for i, charge in enumerate(charges, 1):
                export._receipt(charge, model, p, cid, i, route)
                costs._add(usage, charge)
            phases[p].update(usage)
            if p == "dlgEval":
                v = projected.pop((p, arm, cid), None)
                require(v is not None, "Missing projection")
                _match(v, data, usage)
                by_arm[arm].update(usage)
                for i in sorted(extra):
                    costs._add(continuations[arm], charges[i])
        require(
            not grid and not projected and set(phases) == set(_ALLOWED),
            "Incomplete ledger",
        )
        _check_optimizer(panels["train"], panels["tune"], optimizer, writers)
        totals = Counter()
        for stage in phases.values():
            totals.update(stage)
        require(
            db.execute("SELECT count(*) FROM receipts").fetchone()[0]
            == totals["calls"],
            "Unmatched receipts",
        )
        interrupted = _archive(db)
        for event in interrupted:
            for k in ("cost_nano", "cache_adjusted_nano", *_TOKEN_FIELDS):
                totals[k] += event.get(k, 0)
        require(lab.meter.spent(db) == totals["cost_nano"], "Total cost mismatch")
    held = sum(x.get("unresolved_nano", 0) for x in interrupted)
    return {
        "held_usd": held / 1e9,
        "settled_usd": (totals["cost_nano"] - held) / 1e9,
        "total_usd": totals["cost_nano"] / 1e9,
        "total_nano": totals["cost_nano"],
        "total_cache_adjusted_nano": totals["cache_adjusted_nano"],
        "completed_calls": totals["calls"],
        "settled_calls": totals["calls"]
        + sum(event["calls"] for event in interrupted if event["status"] == "settled"),
        "total_attempts": totals["calls"]
        + sum(event["calls"] for event in interrupted),
        "completed_visits": totals["visits"],
        **{f"total_{k}": totals[k] for k in _TOKEN_FIELDS},
        "phases": dict(phases),
        "evaluation": dict(by_arm),
        "interrupted": interrupted,
        "native_continuations": continuations,
    }
