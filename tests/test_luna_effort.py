"""Exercise the paired runner with synthetic Luna responses and temporary SQLite."""

import json
import sqlite3
from collections import Counter
from contextlib import closing
from itertools import product
from threading import Event
from types import SimpleNamespace

import httpx
import pytest

from scripts import luna_effort as runner
from scripts import run_experiment as meter


def test_frozen_paired_schedule():
    runner.check()
    cases = runner.panel()
    assert len(cases) == 72 and sum(len(c["turns"]) for c in cases) == 92
    assert runner.contract()["cases"] == (
        "b15cc4359155235b5ec19b41e07853bc9c302bb0be71eb88222cfc4c3597f1e6"
    )
    items = [(c["id"], a, e, r) for c, a, e, r in runner.schedule()]
    assert len(items) == len(set(items)) == 1728
    assert set(items) == set(
        product([c["id"] for c in cases], "GMVH", ("off", "low"), range(3))
    )
    for start in range(0, len(items), 8):
        block = items[start : start + 8]
        assert len({cid for cid, *_ in block}) == 1
        assert {repeat for *_, repeat in block} == {start // 576}
    # Pin the order as well as membership, including the 16-visit probe.
    assert runner.g.digest(json.dumps(items).encode()) == (
        "eaacd2a989434c5b977129f00e128bf62a12e3c5514a6048a8c0d1e198f110e1"
    )


@pytest.fixture
def study(monkeypatch, tmp_path):
    case = {
        "id": "fixture",
        "family": "lookup",
        "interruptions": [],
        "turns": [
            {
                "prompt": "How far is the library?",
                "views": {"trip": [{"id": "distance", "meters": 200}]},
                "required_reads": ["trip"],
                "expected": {"decision": "recommend", "evidence": ["distance"]},
            }
        ],
    }
    root = tmp_path / "private"
    requests, waits, failures = [], [], {}

    class Clock(Event):
        def wait(self, timeout):
            waits.append(timeout)
            return self.is_set()

    def send(req):
        requests.append(req.content)
        if status := failures.get(len(requests)):
            return httpx.Response(status, text="private error")
        body = json.loads(req.content)
        data = {
            "model": "gpt-6-luna",
            "usage": {"input_tokens": 100, "output_tokens": 10},
            "status": "completed",
        }
        if "tools" not in body:
            data.update(
                status="incomplete",
                incomplete_details={"reason": "max_output_tokens"},
                usage={"input_tokens": 100, "output_tokens": 512},
            )
        else:
            name, args = "read", {"view": "trip"}
            if any(m.get("type") == "function_call_output" for m in body["input"]):
                name, args = (
                    "give_result",
                    {"answer": "200 m.", "evidence": ["distance"]},
                )
            data["output"] = [
                {
                    "type": "function_call",
                    "call_id": name,
                    "name": name,
                    "arguments": json.dumps(args),
                }
            ]
        return httpx.Response(200, json=data)

    def query(sql):
        with closing(sqlite3.connect(root / "ledger.sqlite")) as db:
            return db.execute(sql).fetchall()

    monkeypatch.setenv("OPENAI_API_KEY", "mock")
    monkeypatch.setattr(runner, "panel", lambda: [case])
    monkeypatch.setattr(runner, "Event", Clock)
    with httpx.Client(transport=httpx.MockTransport(send)) as client:
        monkeypatch.setattr(runner.providers, "_CLIENT", client)
        yield SimpleNamespace(
            root=root,
            case=case,
            query=query,
            requests=requests,
            waits=waits,
            failures=failures,
        )


def test_probe_then_resume_metered_empty_verifiers(study, monkeypatch):
    runner.execute(study.root, jobs=3, probe=True)
    sql = "SELECT model,case_id,trace FROM experiments"
    probe = study.query(sql)
    assert len(probe) == 16 and len(study.requests) == 40
    assert {cid for _, cid, _ in probe} == {"fixture-0", "fixture-1"}
    runner.execute(study.root, jobs=3)
    all_rows = study.query(sql)
    assert len(all_rows) == 24 and set(probe) <= set(all_rows)
    for model, _, raw in all_rows:
        trace = json.loads(raw)
        assert trace["passed"] and trace["latency_ms"] >= 0
        audit = int(model.split("-")[2] in ("V", "H"))
        assert trace.get("audit_count", 0) == trace["empty_checks"] == audit
        assert "No checklist available" not in raw
    assert Counter(
        json.loads(raw)["reasoning"]["effort"] for raw in study.requests
    ) == {
        "low": 30,
        "none": 30,
    }
    assert study.query(
        "SELECT status, cost_nusd, count(*) FROM receipts GROUP BY status,cost_nusd ORDER BY cost_nusd"
    ) == [("settled", 15_000, 48), ("settled", 266_000, 12)]
    runner.execute(study.root, jobs=2)
    assert study.query(sql) == all_rows
    monkeypatch.setattr(runner, "SEED", runner.SEED + 1)
    with pytest.raises(meter.StopRun, match="Study changed"):
        runner.execute(study.root, jobs=1)
    assert len(study.requests) == 60


@pytest.fixture
def single(study, monkeypatch):
    monkeypatch.setattr(runner, "schedule", lambda: [(study.case, "H", "low", 0)])
    return study


@pytest.mark.parametrize("codes", [(400,), (429, 400)])
def test_clean_rejection_retries_only_current_call(single, codes):
    single.failures.update(enumerate(codes, 2))
    runner.execute(single.root, jobs=1)
    assert single.waits == [1, 2][: len(codes)]
    assert len(single.requests) == 3 + len(codes)
    assert len(set(single.requests[1:-1])) == 1
    assert "tools" not in json.loads(single.requests[1])
    assert "No checklist available" in single.requests[-1].decode()
    assert single.query(
        """SELECT attempt,case_id,status,http_status,input_tokens,output_tokens,
        cost_nusd,cache_adjusted_nusd FROM interrupted ORDER BY attempt"""
    ) == [
        (i, "fixture-0", "rejected", code, None, None, 0, 0)
        for i, code in enumerate(codes, 1)
    ]
    assert single.query("SELECT seq,status,cost_nusd FROM receipts ORDER BY seq") == [
        (1, "settled", 15_000),
        (2, "settled", 266_000),
        (3, "settled", 15_000),
    ]


@pytest.mark.parametrize(
    "codes,opt_in,status",
    [
        ((400, 400), True, "rejected"),
        ((400,), False, "rejected"),
        ((503,), True, "held"),
    ],
)
def test_unresolved_dispatch_blocks_resume(single, monkeypatch, codes, opt_in, status):
    if not opt_in:
        monkeypatch.delattr(runner.Provider, "retry_clean_400")
    single.failures.update(enumerate(codes, 2))
    with pytest.raises(meter.StopRun, match=f"^http_{codes[-1]}$"):
        runner.execute(single.root, jobs=1)
    assert single.waits == [1] * (len(codes) - 1)
    assert single.query("SELECT trace FROM experiments") == [(None,)]
    assert single.query(
        "SELECT seq,status,http_status,cost_nusd FROM receipts ORDER BY seq"
    ) == [
        (1, "settled", 200, 15_000),
        (2, status, codes[-1], 0 if status == "rejected" else None),
    ]
    with pytest.raises(meter.StopRun, match="Reconcile incomplete"):
        runner.execute(single.root, jobs=1)
    assert len(single.requests) == 1 + len(codes)


def test_shared_budget_before_first_dispatch(single, monkeypatch):
    assert runner.Provider.cap_nusd == 5_000_000_000
    monkeypatch.setattr(runner.Provider, "cap_nusd", 25_256_000 - 1)
    with pytest.raises(meter.StopRun, match="budget"):
        runner.execute(single.root, jobs=1)
    assert not single.requests
    assert not single.query("SELECT * FROM receipts")
    assert not single.query("SELECT * FROM experiments")


def test_retry_reserves_again_without_losing_earlier_charges(single, monkeypatch):
    single.failures[2] = 400

    class CapReached(Event):
        def wait(self, timeout):
            monkeypatch.setattr(runner.Provider, "cap_nusd", 25_256_000)
            return False

    monkeypatch.setattr(runner, "Event", CapReached)
    with pytest.raises(meter.StopRun, match="budget"):
        runner.execute(single.root, jobs=1)
    assert len(single.requests) == 2
    assert single.query("SELECT trace FROM experiments") == [(None,)]
    assert single.query("SELECT seq,status,cost_nusd FROM receipts") == [
        (1, "settled", 15_000)
    ]
    assert single.query("SELECT status,http_status,cost_nusd FROM interrupted") == [
        ("rejected", 400, 0)
    ]


def test_offline_recovery_keeps_cost_of_previous_read(single):
    single.failures.update({2: 400, 3: 400})
    with pytest.raises(meter.StopRun, match="http_400"):
        runner.execute(single.root, jobs=1)
    assert meter.recover(single.root, "luna-round-H-low") == {
        "attempt": 2,
        "cases": 1,
        "receipts": 2,
    }
    assert len(single.requests) == 3
    assert single.query(
        "SELECT attempt,http_status,cost_nusd FROM interrupted ORDER BY attempt,seq"
    ) == [(1, 400, 0), (2, 200, 15_000), (2, 400, 0)]
    runner.execute(single.root, jobs=1)
    assert len(single.requests) == 6
    with closing(sqlite3.connect(single.root / "ledger.sqlite")) as db:
        assert meter.spent(db) == 15_000 + 15_000 + 266_000 + 15_000
