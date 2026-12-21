"""Reconcile synthetic receipts, without network calls or private study files."""

import json
import sqlite3
from contextlib import contextmanager, nullcontext
from types import SimpleNamespace

import pytest

from scripts import luna_recovery_account as audit
from scripts import run_experiment as meter


@contextmanager
def _synthetic(*, direct=False):
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript(meter.SCHEMA)
    route_cost = meter.maximum_cost(audit.lab.LOW)
    writer_cost = meter.maximum_cost(audit.run.train.WRITER)
    decision = {"kind": "decide", "round": 2, "calls": 1}
    checked = [
        {"kind": "read", "round": 1, "calls": 2},
        {"kind": "check", "round": 2, "calls": 1},
        decision,
    ]
    details = []

    def add(phase, key, cid, native=False):
        model = f"lab-{phase}-{key}"
        trace = {"turns": [{"events": checked if native else [decision]}]}
        if phase == "rcGuard":
            trace = {"label": "CLEAR"}
        elif phase == "rcProposal":
            trace = {"text": "sample proposal"}
        con.execute(
            "INSERT INTO experiments VALUES(?,?,?,?)",
            (model, cid, phase, json.dumps(trace)),
        )
        n = 3 if native else 1
        route = writer_cost if phase in {"rcGuard", "rcProposal"} else route_cost
        for i in range(1, n + 1):
            con.execute(
                """INSERT INTO receipts VALUES(?,?,?,?,'settled',?,?,?,1,0,?,?,?,200,'')""",
                (
                    model,
                    cid,
                    phase,
                    i,
                    route,
                    10 * i,
                    i,
                    1500 * i,
                    1500 * i - 90,
                    1.5 * i,
                ),
            )
        factor = 6 if native else 1
        return {
            "input_tokens": 10 * factor,
            "output_tokens": factor,
            "cached_tokens": n,
            "calls": n,
            "cost_nano": 1500 * factor,
        }

    for arm in ("G",) if direct else audit.run.ARMS:
        for i in range(144):
            for r in range(3):
                row = add(
                    "rcEval", arm, f"t{i}-{r}", native=arm in {"E", "G"} and i == 12
                )
                details.append({**row, "case_id": f"t{i}", "arm": arm, "repeat": r})
    selected = {"seeds": [], "selection": {}}
    for seed in audit.run.SEEDS:
        s = {"seed": seed}
        for variant in "G" if direct else "ME":
            if direct:
                s.update(visits=1, proposals=1, validation=[], best=0, child=1)
            else:
                s[variant] = {"visits": 1, "proposals": 1}
            add("rcTrain", seed, variant)
            add("rcProposal", seed, variant)
            name = f"{variant}{seed}"
            for i in range(64):
                add("rcChoose", name, f"c{i}-0")
            selected["selection"][name] = {"n": 64}
        selected["seeds"].append(s)
    if direct:
        selected.update(winner="G141", text="synthetic")
    else:
        add("rcGuard", "safety", "one")
    try:
        yield SimpleNamespace(db=lambda: nullcontext(con)), details, selected, con
    finally:
        con.close()


@pytest.fixture
def ledger():
    with _synthetic() as value:
        yield value


@pytest.fixture
def direct_ledger():
    with _synthetic(direct=True) as value:
        yield value


def test_receipts_and_native_follow_up(ledger):
    study, rows, selected, con = ledger
    report = audit.account(study, rows, selected)
    assert report["phases"]["rcEval"]["visits"] == 3024
    assert report["phases"]["rcEval"]["calls"] == 3030
    assert report["phases"]["rcChoose"]["visits"] == 384
    assert report["native_continuations"]["E"] == {
        "calls": 3,
        "cost_nano": 13500,
        "cache_adjusted_nano": 13230,
        "latency_ms": 13.5,
        "input_tokens": 90,
        "output_tokens": 9,
        "cached_tokens": 3,
    }
    assert report["native_continuations"]["B"]["calls"] == 0
    assert report["total_nano"] == meter.spent(con)
    assert report["settled_calls"] == 3030 + 384 + 6 + 6 + 1
    assert (
        report["total_cache_adjusted_nano"]
        == report["total_nano"] - 90 * report["settled_calls"]
    )
    assert report["total_input_tokens"] == 10 * (report["settled_calls"] + 9)
    assert report["interrupted"] == []


@pytest.mark.parametrize(
    "field", ["cost_nano", "calls", "input_tokens", "output_tokens", "cached_tokens"]
)
def test_rejects_projected_usage_mismatch_even_if_overall_cost_balances(ledger, field):
    study, rows, selected, _ = ledger
    rows[0][field] += 1
    rows[1][field] -= 1
    with pytest.raises(ValueError, match="usage mismatch"):
        audit.account(study, rows, selected)


def test_archived_cost_not_dropped(ledger):
    study, rows, selected, con = ledger
    prior = meter.spent(con)
    con.execute(
        "CREATE TABLE interrupted AS SELECT *,1 AS attempt FROM receipts LIMIT 1"
    )
    con.execute("""INSERT INTO interrupted(model,case_id,phase,status,http_status,cost_nusd,cache_adjusted_nusd)
                   VALUES('lab-rcEval-B','sample','rcEval','rejected',429,0,0)""")
    report = audit.account(study, rows, selected)
    assert report["total_nano"] == prior + 1500
    assert (
        report["total_input_tokens"]
        == con.execute("SELECT sum(input_tokens) FROM receipts").fetchone()[0] + 10
    )
    assert len(report["interrupted"]) == 2
    con.execute("UPDATE interrupted SET cost_nusd=1 WHERE status='rejected'")
    with pytest.raises(ValueError, match="unverified rejection"):
        audit.account(study, rows, selected)


@pytest.mark.parametrize(
    "failure", ["candidate", "seed", "proposal", "repair", "orphan", "partial"]
)
def test_malformed_ledger_rejected(ledger, failure):
    study, rows, selected, db = ledger
    if failure == "candidate":
        selected["selection"]["M141"]["n"] -= 1
    if failure == "seed":
        selected["seeds"][0]["E"]["visits"] += 1
        selected["seeds"][1]["E"]["visits"] -= 1
    if failure == "proposal":
        selected["seeds"][0]["M"]["proposals"] += 1
    if failure == "repair":
        db.execute(
            "DELETE FROM receipts WHERE model='lab-rcEval-E' AND case_id='t12-0' AND seq=3"
        )
    if failure == "orphan":
        db.execute(
            "INSERT INTO receipts(model,case_id,phase,seq) VALUES('ghost','sample','rcEval',1)"
        )
    if failure == "partial":
        db.execute("UPDATE experiments SET trace=NULL WHERE phase='rcGuard'")
    with pytest.raises(ValueError):
        audit.account(study, rows, selected)


def test_cross_turn_check_never_counted():
    trace = {
        "turns": [
            {"events": [{"kind": "check", "calls": 1, "round": 1}]},
            {"events": [{"kind": "decide", "calls": 1, "round": 1}]},
        ]
    }
    with pytest.raises(ValueError, match="Incomplete native check"):
        audit._continuations(trace)


def test_direct_and_combined_totals(ledger, direct_ledger):
    study, rows, selected, con = direct_ledger
    direct = audit.direct_account(study, rows, selected)
    assert direct["phases"]["rcEval"]["visits"] == 432
    assert direct["phases"]["rcEval"]["calls"] == 438
    assert direct["phases"]["rcChoose"]["visits"] == 192
    assert direct["phases"]["rcProposal"]["visits"] == 3
    assert direct["phases"]["rcTrain"]["visits"] == 3
    assert direct["total_nano"] == meter.spent(con)
    assert set(direct["native_continuations"]) == {"G"}
    assert direct["native_continuations"]["G"]["calls"] == 3
    assert "rcGuard" not in direct["phases"]
    original = audit.account(*ledger[:3])
    combined = audit.combine(original, direct)
    assert combined["phases"]["rcGuard"] == original["phases"]["rcGuard"]
    assert combined["phases"]["rcEval"]["visits"] == 3456
    assert combined["phases"]["rcEval"]["calls"] == 3468
    assert combined["phases"]["rcChoose"]["visits"] == 576
    assert (
        combined["native_continuations"]["E"] == combined["native_continuations"]["G"]
    )
    assert original["phases"]["rcEval"]["visits"] == 3024
    assert combined["interrupted"] == []
    for name in (
        "total_nano",
        "total_cache_adjusted_nano",
        "total_input_tokens",
        "total_output_tokens",
        "total_cached_tokens",
        "settled_calls",
    ):
        assert combined[name] == direct[name] + original[name]
    with pytest.raises(ValueError, match="Overlapping"):
        audit.combine(original, original)


def test_combine_preserves_archived_attempts(ledger, direct_ledger):
    for *_, db in (ledger, direct_ledger):
        db.execute(
            "CREATE TABLE interrupted AS SELECT *,1 AS attempt FROM receipts LIMIT 1"
        )
    original = audit.account(*ledger[:3])
    direct = audit.direct_account(*direct_ledger[:3])
    combined = audit.combine(original, direct)
    assert len(combined["interrupted"]) == 2
    assert combined["total_nano"] == sum(
        meter.spent(db) for db in (ledger[-1], direct_ledger[-1])
    )
    assert (
        combined["total_nano"]
        == sum(data["cost_nano"] for data in combined["phases"].values()) + 3000
    )


@pytest.mark.parametrize(
    "defect", ["winner", "arm", "train", "choose", "duplicate_guard"]
)
def test_direct_detects_wrong_counts_or_duplicate_guard(direct_ledger, defect):
    study, rows, selected, db = direct_ledger
    if defect == "winner":
        selected["winner"] = "M141"
    if defect == "arm":
        rows[-1]["arm"] = "E"
    if defect == "train":
        selected["seeds"][1]["visits"] += 1
    if defect == "choose":
        selected["selection"]["G141"]["n"] -= 1
    if defect == "duplicate_guard":
        for name in ("experiments", "receipts"):
            db.execute(
                f"UPDATE {name} SET phase='rcGuard',model='lab-rcGuard-safety' WHERE phase='rcProposal' AND model='lab-rcProposal-141'"
            )
        db.execute(
            "UPDATE experiments SET trace=? WHERE phase='rcGuard'",
            (json.dumps({"label": "CLEAR"}),),
        )
    with pytest.raises(ValueError):
        audit.direct_account(study, rows, selected)
