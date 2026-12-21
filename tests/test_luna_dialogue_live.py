"""Exercise failure accounting with synthetic requests, local SQLite and no traffic."""

import sqlite3
from contextlib import closing

import pytest

from scripts import luna_dialogue_account as audit
from scripts import luna_dialogue_live as live
from scripts import luna_dialogue_resume as resume
from scripts import run_experiment as meter

MODEL, CID, PHASE = "lab-dlgTrain-M", "sample", "dlgTrain"
LOW = live.lab.LOW
MAXIMUM = meter.maximum_cost(LOW)
USAGE = {"input_tokens": 10, "output_tokens": 1, "cached_tokens": 0}
PAID = meter.prices(LOW, USAGE)[-2]


@pytest.fixture
def db():
    with closing(sqlite3.connect(":memory:")) as con:
        con.row_factory = sqlite3.Row
        con.executescript(meter.SCHEMA)
        with con:
            con.execute(
                "INSERT INTO experiments VALUES(?,?,?,NULL)", (MODEL, CID, PHASE)
            )
            con.execute(
                "INSERT INTO receipts(model,case_id,phase,seq,status,reserved_nusd) VALUES(?,?,?,1,'pending',?)",
                (MODEL, CID, PHASE, MAXIMUM),
            )
        yield con


def book(db, ms=12.34):
    live.book_retry(db, MODEL, CID, PHASE, LOW, ms)


def test_booking_keeps_pending_request_and_reserves_each_extra_call(db):
    assert meter.spent(db) == MAXIMUM
    book(db)
    book(db)
    assert meter.spent(db) == 3 * MAXIMUM
    assert [tuple(r) for r in db.execute("SELECT status,seq FROM receipts")] == [
        ("pending", 1)
    ]
    assert [
        tuple(r)
        for r in db.execute(
            "SELECT attempt,status,latency_ms FROM interrupted ORDER BY attempt"
        )
    ] == [(1, "held", 12.34), (2, "held", 12.34)]
    assert audit._archive(db)[0]["unresolved_nano"] == 2 * MAXIMUM


@pytest.mark.parametrize("which", ["meter", "transport"])
def test_booking_obeys_lower_budget_including_archives(db, monkeypatch, which):
    if which == "meter":
        monkeypatch.setattr(meter, "CAP", 2 * MAXIMUM)
    else:
        monkeypatch.setattr(live.lab.Transport, "cap_nusd", 2 * MAXIMUM)
    book(db)
    with pytest.raises(meter.StopRun, match="budget"):
        book(db)
    assert meter.spent(db) == 2 * MAXIMUM
    assert db.execute("SELECT COUNT(*) FROM interrupted").fetchone()[0] == 1


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE receipts SET status='settled'",
        "UPDATE receipts SET phase='dlgWrite'",
        "UPDATE receipts SET reserved_nusd=0",
        "UPDATE receipts SET output_tokens=1",
        "INSERT INTO receipts SELECT model,case_id,phase,2,status,reserved_nusd,input_tokens,output_tokens,cached_tokens,cache_write_tokens,cost_nusd,cache_adjusted_nusd,latency_ms,http_status,started_utc FROM receipts",
    ],
)
def test_bad_pending_claim_never_gets_archived(db, change):
    with db:
        db.execute(change)
    before = meter.spent(db)
    with pytest.raises(ValueError):
        book(db)
    assert meter.spent(db) == before
    assert audit._archive(db) == []


@pytest.mark.parametrize("ms", [0, -1, float("inf"), float("nan"), True])
def test_bad_duration_never_creates_an_unverifiable_hold(db, ms):
    with pytest.raises(ValueError):
        book(db, ms)
    assert meter.spent(db) == MAXIMUM


@pytest.fixture
def study(tmp_path):
    active = live.ResilientStudy(tmp_path / "synthetic.sqlite")
    with active.db() as db:
        db.executescript(meter.SCHEMA)
    return active


def call_writer(study, send):
    return study.transaction(
        "dlgWrite",
        "E",
        "key",
        lambda call: call([{"role": "user", "content": "sample"}], []),
        live.run.writer.WRITER,
        send,
    )


@pytest.mark.parametrize("failures", [0, 1, 2, 3])
def test_only_dispatched_retries_count(study, monkeypatch, failures):
    monkeypatch.setattr(study.stop, "wait", lambda _delay: False)
    seen = []

    def send(model, messages, tools):
        seen.append((model, messages, tools))
        if len(seen) <= failures:
            raise TimeoutError
        return {"text": "synthetic"}, USAGE

    if failures == 3:
        with pytest.raises(meter.StopRun):
            call_writer(study, send)
    else:
        assert call_writer(study, send)["text"] == "synthetic"
        assert call_writer(study, send)["text"] == "synthetic"
    assert len(seen) == min(failures + 1, 3)
    assert all(x == seen[0] for x in seen)
    with study.db() as con:
        reserve = failures * meter.maximum_cost(live.run.writer.WRITER)
        if failures == 3:
            assert resume.archive(con) == (1, 1, reserve)
        assert meter.spent(con) == reserve + (PAID if failures < 3 else 0)
        assert sum(t["calls"] for t in audit._archive(con)) == failures


@pytest.mark.parametrize("stop_after", [1, 2])
def test_cancel_during_backoff_keeps_only_actual_attempts(
    study, monkeypatch, stop_after
):
    seen = []

    def send(*_):
        seen.append(1)
        raise TimeoutError

    monkeypatch.setattr(study.stop, "wait", lambda _delay: len(seen) >= stop_after)
    with pytest.raises(meter.StopRun):
        call_writer(study, send)
    with study.db() as con:
        assert len(seen) == stop_after
        reserve = stop_after * meter.maximum_cost(live.run.writer.WRITER)
        assert resume.archive(con) == (1, 1, reserve)
        assert audit._archive(con)[0]["calls"] == stop_after


def test_pending_dispatch_blocks_resume_without_releasing_cost(db):
    with pytest.raises(ValueError):
        resume.archive(db)
    assert meter.spent(db) == MAXIMUM
    assert db.execute("SELECT COUNT(*) FROM experiments").fetchone()[0] == 1
    assert db.execute("SELECT status FROM receipts").fetchone()[0] == "pending"


def test_unknown_then_429_preserves_hold_and_rejection(study, monkeypatch):
    monkeypatch.setattr(study.stop, "wait", lambda _delay: False)
    seen = []

    class Busy(Exception):
        status = 429

    def send(*_):
        seen.append(1)
        if len(seen) == 1:
            raise TimeoutError
        if len(seen) == 2:
            raise Busy
        return {"text": "ok"}, USAGE

    call_writer(study, send)
    with study.db() as con:
        assert meter.spent(con) == meter.maximum_cost(live.run.writer.WRITER) + PAID
        assert [(t["status"], t["calls"]) for t in audit._archive(con)] == [
            ("held", 1),
            ("rejected", 1),
        ]
        assert len(seen) == 3


def test_no_room_for_retry_preserves_one_hold(study, monkeypatch):
    amount = meter.maximum_cost(live.run.writer.WRITER)
    monkeypatch.setattr(study.stop, "wait", lambda _delay: False)
    monkeypatch.setattr(live.lab.Transport, "cap_nusd", amount)
    seen = []

    def send(*_):
        seen.append(1)
        raise TimeoutError

    with pytest.raises(meter.StopRun):
        call_writer(study, send)
    assert len(seen) == 1
    with study.db() as con:
        assert resume.archive(con) == (1, 1, amount)
        assert meter.spent(con) == amount
        assert audit._archive(con)[0]["calls"] == 1
