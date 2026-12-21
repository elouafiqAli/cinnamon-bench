"""Check offline reconstruction, publication boundaries and reconciliation."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from scripts import (
    luna_effort,
    luna_effort_report,
    luna_effort_stats,
    luna_stages,
    luna_stages_stats,
)
from scripts import run_experiment as meter

DATA = luna_effort.DATA


@pytest.mark.parametrize(
    ("module", "stats", "folder", "size"),
    [
        (luna_effort, luna_effort_stats, DATA, 1728),
        (luna_stages, luna_stages_stats, DATA / "stages", 576),
    ],
)
def test_published_experiment(module, stats, folder, size):
    def load(name):
        return json.loads((folder / (name + ".json")).read_bytes())

    rows = load("runs")
    assert len(rows) == size
    assert module.contract() == load("protocol")
    assert stats.analyze(rows) == load("stats")
    totals = load("accounting")
    for key in ("calls", "cost_nano", "audits", "empty_checks", "checks_at_limit"):
        assert sum(row[key] for row in rows) == totals[key]
    assert totals["checks_at_limit"] <= totals["output_at_limit"]
    for (case, arm, effort, *checker, repeat), row in zip(
        module.schedule(), rows, strict=True
    ):
        assert row["arm"] == arm and row["effort"] == effort
        assert row.get("checker") == (checker[0] if checker else None)
        assert row["repeat"] == repeat and row["group"] == case["group"]
        assert row["case_id"] == case["id"] and row["turns"] == len(case["turns"])
        assert set(row) == set(luna_effort_report.PUBLIC) | {
            "decision_correct_misses",
            "evidence_grounded_misses",
            "required_reads_misses",
            "checks_at_limit",
        } | ({"checker"} if checker else set())
        assert 0 <= row["empty_checks"] <= row["audits"]
        assert 0 <= row["checks_at_limit"] <= row["audits"]
        for key, value in row.items():
            if key not in {"arm", "effort", "checker", "case_id", "group"}:
                assert type(value) in (bool, int) and value >= 0


def test_private_replacement_and_symlink_guard(tmp_path):
    path = tmp_path / "luna-effort.html"
    path.write_text("test")
    luna_effort_report._write_private(path, "private")
    assert path.stat().st_mode & 0o777 == 0o600
    alias = tmp_path / "alias"
    alias.symlink_to(path)
    for unsafe in [alias, Path(__file__).resolve()]:
        with pytest.raises(ValueError, match="outside"):
            luna_effort_report._write_private(unsafe, "refuse")
    assert path.read_text() == "private"


def test_missing_trace_or_unmatched_receipts_fail_closed():
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(meter.SCHEMA)
        with pytest.raises(ValueError, match="Incomplete study"):
            luna_effort_report.collect(db, luna_effort)
        rows = [{"calls": 2, "cost_nano": 43000}]
        with pytest.raises(ValueError, match="Unmatched receipt"):
            luna_effort_report._ledger_totals(db, "effort", rows)


def test_reader_has_no_remote_dependency():
    template = (DATA / "reader.html").read_text()
    assert template.count("__LUNA_DATA__") == 1
    assert "default-src 'none'" in template
    assert "https://" not in template
    assert "http://" not in template
