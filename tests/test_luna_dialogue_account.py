"""No private data or network calls. Synthetic six-stage Luna meter."""

import json
import sqlite3
from contextlib import closing, nullcontext
from types import SimpleNamespace

import pytest

from scripts import luna_dialogue_account as audit
from scripts import run_experiment as meter


@pytest.fixture
def ledger(monkeypatch):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript(meter.SCHEMA)
        study = SimpleNamespace(db=lambda: nullcontext(db))
        rows = []
        final = {"kind": "decide", "calls": 1, "round": 1}
        direct = {"events": [final]}
        checked = {"events": [{"kind": "check", "round": 1, "calls": 1}, final]}

        def panel(split):
            return [
                {"id": f"{split}-{i}", "turns": [{}] * (10 if split == "fresh" else 8)}
                for i in range(audit.run.d.SPLITS[split])
            ]

        monkeypatch.setattr(audit.run.d, "load", panel)

        def add(phase, key, cid, n=0, native=False):
            model = f"lab-{phase}-{key}"
            trace = {"latency_ms": 150}
            if n:
                trace["turns"] = [checked if native else direct] + [direct] * (n - 1)
            else:
                trace["text"] = "writer"
            db.execute(
                "INSERT INTO experiments VALUES(?,?,?,?)",
                (model, cid, phase, json.dumps(trace)),
            )
            route = (
                audit.run.writer.WRITER
                if phase in ("dlgWrite", "dialProbe")
                else audit.lab.LOW
            )
            count = (n or 1) + int(native)
            usage = meter.prices(
                route, {"input_tokens": 10, "output_tokens": 1, "cached_tokens": 1}
            )
            for i in range(1, count + 1):
                db.execute(
                    """INSERT INTO receipts VALUES(?,?,?,?,'settled',?,?,?,?,?,?,?,1.5,200,'')""",
                    (model, cid, phase, i, meter.maximum_cost(route), *usage),
                )
            return {
                "calls": count,
                "cost_nano": count * usage[-2],
                "elapsed_ms": 150,
                "steps": [{}] * n,
            }

        for phase, (split, arms, repeats) in audit._GRID.items():
            for arm in arms:
                for c in panel(split):
                    for r in range(repeats):
                        row = add(
                            phase, arm, f"{c['id']}-{r}", len(c["turns"]), arm == "H"
                        )
                        if phase == "dlgEval":
                            rows.append(
                                {**row, "case_id": c["id"], "arm": arm, "repeat": r}
                            )

        for arm, (method, _, _) in audit.run.SETTINGS.items():
            # GEPA does four 6-case blocks and six paired minibatches.
            blocks = audit.search.TRIALS + 1 if method == "M" else 4
            writes = len(audit.search.TIPS) if method == "M" else 6
            for i in range(writes):
                add("dlgWrite", arm, f"{i:064x}-1")
            for split, repeats in (
                ("tune", blocks),
                ("train", 4 if method == "E" else 0),
            ):
                for c in panel(split):
                    for r in range(1, repeats + 1):
                        add("dlgTrain", arm, f"{c['id']}-{'a' * 64}-{r}", 8)
        add("dialProbe", "writer", "probe")
        yield study, rows, db


def test_complete_ledger(ledger):
    study, rows, db = ledger
    fees = audit.account(study, rows)
    json.dumps(fees, allow_nan=False)
    assert fees["phases"]["dlgPilot"]["visits"] == 18
    assert fees["phases"]["dlgSelect"]["visits"] == 33
    assert fees["phases"]["dlgEval"]["visits"] == 264
    assert fees["phases"]["dlgEval"]["calls"] == 2640 + 24
    assert fees["phases"]["dlgTrain"]["visits"] == 2 * (78 + 48)
    assert fees["phases"]["dlgWrite"]["calls"] == 22
    assert fees["phases"]["dialProbe"]["calls"] == 1
    assert fees["native_continuations"]["H"]["calls"] == 24
    assert fees["native_continuations"]["B"]["calls"] == 0
    assert fees["evaluation"]["H"]["calls"] == 264
    assert fees["total_usd"] == meter.spent(db) / 1e9
    assert fees["total_nano"] == sum(v["cost_nano"] for v in fees["phases"].values())
    assert (
        fees["settled_calls"]
        == db.execute("SELECT count(*) FROM receipts").fetchone()[0]
    )
    assert (
        fees["total_cache_adjusted_nano"]
        == db.execute("SELECT sum(cache_adjusted_nusd) FROM receipts").fetchone()[0]
    )


@pytest.mark.parametrize(
    "tamper",
    ["calls", "cost_nano", "elapsed_ms", "repeat", "steps", "duplicate", "missing"],
)
def test_reject_mismatched_projection(ledger, tamper):
    study, rows, _ = ledger
    if tamper == "steps":
        rows[0]["steps"].pop()
    elif tamper == "duplicate":
        rows.append(rows[0])
    elif tamper == "missing":
        rows.pop()
    else:
        rows[0][tamper] += 1
        rows[-1][tamper] -= 1
    with pytest.raises(ValueError):
        audit.account(study, rows)


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE receipts SET reserved_nusd=(SELECT reserved_nusd FROM receipts WHERE phase='dlgTrain' LIMIT 1) WHERE phase='dialProbe'",
        "UPDATE receipts SET cost_nusd=1 WHERE phase='dlgWrite'",
        "UPDATE receipts SET seq=3 WHERE phase='dialProbe'",
        "UPDATE experiments SET trace=NULL WHERE phase='dlgTrain'",
        "UPDATE experiments SET phase='anotherLedger' WHERE phase='dlgPilot'",
        "DELETE FROM receipts WHERE phase='dlgPilot' AND seq=9",
        "INSERT INTO receipts(model,case_id,phase,seq) VALUES('extra','id','dlgPilot',1)",
        "DELETE FROM experiments WHERE phase='dlgWrite' AND model='lab-dlgWrite-G'",
        "DELETE FROM experiments WHERE phase='dlgTrain' AND model='lab-dlgTrain-M'",
        "DELETE FROM experiments WHERE phase='dlgSelect'",
        "DELETE FROM experiments WHERE phase='dialProbe'",
    ],
)
def test_tamper(ledger, sql):
    study, rows, db = ledger
    db.execute(sql)
    with pytest.raises(ValueError):
        audit.account(study, rows)


def test_interrupted(ledger):
    study, rows, db = ledger
    before = meter.spent(db)
    db.execute(
        "CREATE TABLE interrupted AS SELECT *,1 AS attempt FROM receipts LIMIT 1"
    )
    db.execute("""INSERT INTO interrupted(model,case_id,phase,status,http_status,cost_nusd,cache_adjusted_nusd)
               VALUES('lab-dlgEval-D','partial','dlgEval','rejected',429,0,0)""")
    fees = audit.account(study, rows)
    assert len(fees["interrupted"]) == 2
    assert fees["completed_calls"] == sum(d["calls"] for d in fees["phases"].values())
    assert fees["settled_calls"] == fees["completed_calls"] + 1
    assert fees["total_attempts"] == fees["settled_calls"] + 1
    assert fees["total_nano"] == meter.spent(db) > before
    assert sum(stage["cost_nano"] for stage in fees["phases"].values()) == before
    db.execute("UPDATE interrupted SET status='held' WHERE status='rejected'")
    with pytest.raises(ValueError, match="Unverified reserve"):
        audit.account(study, rows)


def test_duplicate_probe_is_billed_once_per_actual_visit(ledger):
    study, rows, db = ledger
    db.execute(
        "INSERT INTO experiments SELECT model,'rerun',phase,trace FROM experiments WHERE phase='dialProbe'"
    )
    db.execute(
        "INSERT INTO receipts SELECT model,'rerun',phase,seq,status,reserved_nusd,input_tokens,output_tokens,cached_tokens,cache_write_tokens,cost_nusd,cache_adjusted_nusd,latency_ms,http_status,started_utc FROM receipts WHERE phase='dialProbe'"
    )
    fees = audit.account(study, rows)
    assert fees["phases"]["dialProbe"]["visits"] == 2
    assert fees["phases"]["dialProbe"]["calls"] == 2
    assert fees["total_nano"] == meter.spent(db)


def test_actor_elapsed_cannot_be_less_than_dispatch_time(ledger):
    study, rows, db = ledger
    db.execute("UPDATE receipts SET latency_ms=500 WHERE phase='dlgEval'")
    with pytest.raises(ValueError, match="Projection usage"):
        audit.account(study, rows)


def test_interruption_retains_reserve_and_completed_visits(ledger):
    from scripts import luna_dialogue_resume as resume

    study, rows, db = ledger
    before = meter.spent(db)
    amount = meter.maximum_cost(audit.lab.LOW)
    db.execute(
        "INSERT INTO experiments VALUES('lab-dlgTrain-M','unknown','dlgTrain',NULL)"
    )
    db.execute(
        """INSERT INTO receipts(model,case_id,phase,status,latency_ms,reserved_nusd,seq)
              VALUES('lab-dlgTrain-M','unknown','dlgTrain','held',2000,?,1)""",
        (amount,),
    )
    db.commit()
    assert resume.archive(db) == (1, 1, before + amount)
    a = audit.account(study, rows)
    assert a["held_usd"] == amount / 1e9 and a["settled_usd"] == before / 1e9
    assert a["total_nano"] == before + amount
    with pytest.raises(ValueError, match="No incomplete"):
        resume.archive(db)
