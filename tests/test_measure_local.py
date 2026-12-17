"""Offline accounting and safety checks. No provider credentials needed."""

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import measure_local as runner


@pytest.fixture
def run(tmp_path):
    cases = [{"id": f"PHL-{i}"} for i in range(6)]
    args = SimpleNamespace(
        cases=tmp_path / "cases.json",
        database=tmp_path / "source.sqlite",
        jobs=3,
        root=tmp_path / "private",
        model="model",
        phase="probe",
    )
    args.database.touch()
    args.cases.write_text(json.dumps(cases))
    rate = SimpleNamespace(input_rate=0.15, output_rate=0.50, cached_rate=0.015)
    usage = {
        "input_tokens": 100,
        "output_tokens": 10,
        "cached_tokens": 40,
        "cache_write_tokens": 3,
    }
    provider = SimpleNamespace(
        MODELS={"model": rate}, generate=Mock(return_value=({}, usage))
    )
    return args, cases, provider


def play(case, generate, database):
    result = []
    for kinds in [("read", "decide"), ("decide",)]:
        for _ in kinds:
            generate(["private prompt"], [])
        result.append(
            {
                "prompt": "private prompt",
                "decision": "recommend",
                "answer": "Go here",
                "tools": [{"result_ids": ["row"]}],
                "events": [{"kind": k, "latency_ms": 5} for k in kinds],
            }
        )
    return {"passed": True, "turns": result}


def result(args):
    return json.loads((args.root / "model/PHL-0.json").read_bytes())


def test_gate_costs_resume_and_concurrency(run):
    args, cases, provider = run
    args.phase = "full"
    with pytest.raises(runner.StopRun, match="probe_required"):
        runner.measure(*run, play)
    provider.generate.assert_not_called()
    args.phase = "probe"
    runner.measure(*run, play)
    row = result(args)
    assert row["state"] == "ready" and row["calls"] == 3
    assert "private prompt" not in json.dumps(row)
    assert row["cost_usd"] == 3 * 20750 / 1e9
    assert row["cache_adjusted_usd"] == 3 * 15350 / 1e9
    assert [t["calls"] for t in row["turns"]] == [2, 1]
    assert row["turns"][0]["events"][0]["cost_usd"] == 20750 / 1e9
    args.phase = "full"
    runner.measure(*run, play)
    runner.measure(*run, play)
    assert provider.generate.call_count == 3 * len(cases)
    assert len(list((args.root / "model").glob("*.json"))) == len(cases)
    args.database.write_bytes(b"changed")
    with pytest.raises(runner.StopRun, match="reconcile"):
        runner.measure(*run, play)


@pytest.mark.parametrize(
    "status,state", [(429, "rejected"), (503, "held"), (None, "held")]
)
def test_failed_probe_never_retried(run, status, state):
    args, _, provider = run
    exc = RuntimeError("never echo a secret")
    exc.status = status
    provider.generate.side_effect = exc
    with pytest.raises(runner.StopRun):
        runner.measure(*run, play)
    assert "secret" not in json.dumps(result(args))
    with closing(sqlite3.connect(args.root / "ledger.sqlite")) as db:
        row = db.execute(
            "select status,cost_nusd,reserved_nusd,latency_ms from receipts"
        ).fetchone()
    assert row[0] == state and row[1] == (None if state == "held" else 0)
    assert row[2] > 0 and row[3] >= 0
    with pytest.raises(runner.StopRun, match="reconcile"):
        runner.measure(*run, play)
    provider.generate.assert_called_once()


def test_invalid_probe_blocks_full(run):
    def invalid(*args):
        trace = play(*args)
        trace["turns"][0]["tools"] = []
        return trace

    with pytest.raises(runner.StopRun):
        runner.measure(*run, invalid)
    args, _, provider = run
    assert result(args)["state"] == "blocked"
    args.phase = "full"
    with pytest.raises(runner.StopRun, match="probe_required"):
        runner.measure(*run, play)
    assert provider.generate.call_count == 3


def test_shared_cap_includes_pending_across_models(tmp_path):
    path = tmp_path / "cost.sqlite"
    with closing(sqlite3.connect(path)) as db:
        db.executescript(runner.SCHEMA)

    def attempt(i):
        with closing(sqlite3.connect(path)) as db:
            try:
                runner.reserve(db, str(i), "case", "probe", 1, 1_000_000_000)
            except runner.StopRun:
                return False
            return True

    with ThreadPoolExecutor(12) as pool:
        assert sum(pool.map(attempt, range(20))) == 8


def test_validation_before_calls(run):
    args, cases, provider = run
    cases[0]["id"] = "../escape"
    with pytest.raises(runner.StopRun, match="case_ids"):
        runner.measure(*run, play)
    args.root = runner.REPO
    with pytest.raises(runner.StopRun, match="configuration"):
        runner.measure(*run, play)
    provider.generate.assert_not_called()


def test_route_cannot_change_between_probe_and_full(run):
    args, cases, provider = run
    model = provider.MODELS["model"]
    model.provider = "Direct"
    model.model_id = "test-model"
    runner.measure(args, cases, provider, play)
    provider.generate.reset_mock()
    model.provider = "Other"
    args.phase = "full"
    with pytest.raises(runner.StopRun, match="route_changed"):
        runner.measure(args, cases, provider, play)
    provider.generate.assert_not_called()
