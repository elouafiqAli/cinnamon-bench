"""Accounting preservation across interrupted Luna Low studies."""

import sqlite3
from contextlib import closing

import pytest

from scripts import luna_recovery_resume as resume
from scripts import run_experiment as meter


def test_throttle_recovery_retains_settled_spend_and_completed_siblings():
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(meter.SCHEMA)
        for key, status, code, cost, trace in [
            ("G", "rejected", 429, 0, None),
            ("L", "settled", 200, 20, None),
            ("B", "settled", 200, 30, "{}"),
            ("E", "held", None, None, None),
        ]:
            model = f"lab-rcEval-{key}"
            db.execute(
                "INSERT INTO experiments VALUES(?, 'c','rcEval',?)", (model, trace)
            )
            db.execute(
                "INSERT INTO receipts(model,case_id,phase,seq,status,http_status,cost_nusd,cache_adjusted_nusd,reserved_nusd) VALUES(?,'c','rcEval',1,?,?,?,?,50)",
                (model, status, code, cost, cost),
            )
        db.commit()
        with pytest.raises(ValueError, match="unknown"):
            resume.archive(db)
        assert meter.spent(db) == 100
        with db:
            db.execute(
                "UPDATE receipts SET status='settled', http_status=200,cost_nusd=40,cache_adjusted_nusd=40 WHERE status='held'"
            )
        assert resume.archive(db) == (3, 3, 90)
        assert db.execute("SELECT model FROM experiments").fetchall() == [
            ("lab-rcEval-B",)
        ]
        assert db.execute("SELECT count(*) FROM interrupted").fetchone() == (3,)
        with pytest.raises(ValueError, match="throttle"):
            resume.archive(db)
