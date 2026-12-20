"""Offline tests of staged dispatch, metering and restart behavior."""

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier, Event
from types import SimpleNamespace

import pytest

from scripts import run_experiment as runner


@pytest.fixture
def scenario(tmp_path):
    args = SimpleNamespace(
        root=tmp_path / "private", model="mock", jobs=9, stage="probe"
    )
    route = SimpleNamespace(
        rate=SimpleNamespace(input_rate=0.1, output_rate=0.5, cached_rate=0.01),
        limit=1024,
        effort="low",
    )

    def generate(key, messages, tools):
        return {}, {"input_tokens": 1000, "output_tokens": 800, "cached_tokens": 100}

    provider = SimpleNamespace(
        ROUTES={"mock": route, "other": route}, generate=generate
    )
    return args, provider


def query(args, sql):
    with closing(sqlite3.connect(args.root / "ledger.sqlite")) as db:
        return db.execute(sql).fetchall()


def play(case, generate, snapshot=None):
    if snapshot is not None:
        assert snapshot.is_file()
    turns = []
    for i, ref in enumerate(case["turns"]):
        read = i == 0 and case["id"] in ("T01", "CHI-L1A")
        events = (
            [{"kind": "read"}, {"kind": "decide"}] if read else [{"kind": "decide"}]
        )
        for _ in events:
            generate([], [])
        turns.append(
            {
                "prompt": ref["prompt"],
                "answer": "mock",
                "decision": "recommend",
                "reads": ["search"] if read else [],
                "events": events,
                "tools": [{"result_ids": ["fixture"]}] if read else [],
            }
        )
    return {"passed": False, "turns": turns}


def test_gates_full_schedule_and_resume(scenario):
    args, provider = scenario
    args.stage = "pilot"
    with pytest.raises(runner.StopRun, match="probe_required"):
        runner.run(args, provider, play, play)
    args.stage = "probe"
    assert runner.run(args, provider, play, play) == 2
    assert args.root.stat().st_mode & 0o077 == 0
    sql = "SELECT case_id,phase,trace FROM experiments ORDER BY case_id"
    probes = query(args, sql)
    assert [r[:2] for r in probes] == [("CHI-L1A", "guided"), ("T01", "city")]
    for cid, _, raw in probes:
        trace = json.loads(raw)
        assert trace["model"] == args.model and trace["case_id"] == cid
        assert trace["turns"][0]["prompt"] and trace["latency_ms"] >= 0
        assert "cost_usd" not in trace["turns"][0]
        assert trace["cost_usd"] == trace["calls"] * 500_000 / 1e9
        assert trace["cache_adjusted_usd"] == trace["calls"] * 491_000 / 1e9
    args.stage = "full"
    with pytest.raises(runner.StopRun, match="pilot_required"):
        runner.run(args, provider, play, play)
    args.stage = "pilot"
    assert runner.run(args, provider, play, play) == 14
    assert set(query(args, "SELECT case_id FROM experiments")) == {
        (case["id"],) for _, case in runner.stages()[1]
    }
    args.stage = "full"
    assert runner.run(args, provider, play, play) == 184
    assert query(args, "SELECT phase, count(*) FROM experiments GROUP BY phase") == [
        ("city", 160),
        ("guided", 24),
    ]
    assert query(
        args,
        "SELECT DISTINCT status,reserved_nusd,cost_nusd,cache_adjusted_nusd FROM receipts",
    ) == [("settled", 25_512_000, 500_000, 491_000)]
    original = query(args, sql)
    assert set(probes) <= set(original)
    assert runner.run(args, provider, None, None) == 184
    assert query(args, sql) == original
    provider.ROUTES[args.model].effort = "high"
    with pytest.raises(runner.StopRun, match="route_changed"):
        runner.run(args, provider, play, play)


def test_failed_probe_and_pilot_cannot_advance(scenario):
    args, provider = scenario

    def invalid(*a):
        trace = play(*a)
        for turn in trace["turns"]:
            turn["decision"] = "invalid"
        return trace

    with pytest.raises(runner.StopRun, match="failed_probe"):
        runner.run(args, provider, invalid, play)
    assert query(args, "SELECT case_id FROM experiments") == [("T01",)]
    args.model = "other"
    runner.run(args, provider, play, play)
    args.stage = "pilot"
    with pytest.raises(runner.StopRun, match="failed_pilot"):
        runner.run(args, provider, invalid, invalid)
    args.stage = "full"
    with pytest.raises(runner.StopRun, match="failed_pilot"):
        runner.run(args, provider, play, play)


@pytest.mark.parametrize(
    "error,status",
    [
        (429, "rejected"),  # No opt-in.
        (400, "rejected"),
        (408, "held"),
        (503, "held"),
        ("timeout", "held"),
        ("write", "held"),
        ("missing", "held"),
    ],
)
def test_unresolved_usage_is_not_retried_or_exposed(scenario, error, status):
    args, provider = scenario
    if error != 429:
        args.retry_429 = 5
    calls = 0

    def fail(*a):
        nonlocal calls
        calls += 1
        if error == "timeout":
            raise TimeoutError("private timeout")
        if isinstance(error, int):
            exc = RuntimeError("private error")
            exc.status = error
            raise exc
        if error == "write":
            return {}, {
                "input_tokens": 1000,
                "output_tokens": 500,
                "cache_write_tokens": 1,
            }
        return {}, {}

    provider.generate = fail
    with pytest.raises(runner.StopRun) as caught:
        runner.run(args, provider, play, play)
    assert "private" not in str(caught.value)
    with pytest.raises(runner.StopRun, match="reconcile_before_resume"):
        runner.run(args, provider, play, play)
    assert calls == 1
    assert query(args, "SELECT name FROM sqlite_master WHERE name='interrupted'") == []
    assert query(args, "SELECT trace FROM experiments") == [(None,)]
    assert query(args, "SELECT status,cost_nusd,reserved_nusd FROM receipts") == [
        (status, 0 if status == "rejected" else None, 25_512_000)
    ]


@pytest.fixture
def backoff(monkeypatch):
    waits = []

    class Clock(Event):
        def wait(self, timeout):
            waits.append(timeout)
            return self.is_set()

    monkeypatch.setattr(runner, "Event", Clock)
    return waits


def throttle():
    exc = RuntimeError("private throttle")
    exc.status = 429
    raise exc


def test_retries_archive_only_throttled_dispatches(scenario, backoff):
    args, provider = scenario
    args.retry_429 = 2
    success = provider.generate
    pending = []

    def generate(*a):
        pending.extend(
            query(
                args,
                "SELECT case_id,seq,reserved_nusd FROM receipts WHERE status='pending'",
            )
        )
        # Throttle after a successful read so earlier paid work must survive.
        if len(pending) in (2, 3):
            throttle()
        return success(*a)

    provider.generate = generate
    assert runner.run(args, provider, play, play) == 2
    assert backoff == [2, 4]
    assert pending[:4] == [("T01", 1, 25_512_000)] + [("T01", 2, 25_512_000)] * 3
    assert query(
        args,
        """SELECT attempt,model,case_id,phase,seq,status,http_status,
                 cost_nusd,cache_adjusted_nusd,input_tokens,output_tokens
                 FROM interrupted ORDER BY attempt""",
    ) == [
        (attempt, "mock", "T01", "city", 1, "rejected", 429, 0, 0, None, None)
        for attempt in (1, 2)
    ]
    traces = [
        json.loads(raw) for (raw,) in query(args, "SELECT trace FROM experiments")
    ]
    calls = sum(t["calls"] for t in traces)
    assert calls == len(pending) - 2
    assert query(args, "SELECT status,count(*) FROM receipts GROUP BY status") == [
        ("settled", calls)
    ]
    with closing(sqlite3.connect(args.root / "ledger.sqlite")) as db:
        assert runner.spent(db) == calls * 500_000


def test_exhausted_retries_leave_last_rejection_for_recovery(scenario, backoff):
    args, provider = scenario
    args.retry_429 = 5
    provider.generate = lambda *a: throttle()
    with pytest.raises(runner.StopRun, match="http_429"):
        runner.run(args, provider, play, play)
    assert backoff == [2, 4, 8, 16, 32]
    assert query(
        args, "SELECT attempt, cost_nusd FROM interrupted ORDER BY attempt"
    ) == [(n, 0) for n in range(1, 6)]
    assert query(args, "SELECT status,http_status,cost_nusd FROM receipts") == [
        ("rejected", 429, 0)
    ]
    assert runner.recover(args.root, args.model) == {
        "attempt": 6,
        "cases": 1,
        "receipts": 1,
    }


@pytest.mark.parametrize("failure", ["route_stopped", "budget"])
def test_retry_rechecks_stop_and_shared_budget(scenario, monkeypatch, failure):
    args, provider = scenario
    args.retry_429 = 1
    provider.generate = lambda *a: throttle()

    class Interrupt(Event):
        def wait(self, timeout):
            if failure == "route_stopped":
                self.set()
            else:
                monkeypatch.setattr(runner, "CAP", 1)
            return self.is_set()

    monkeypatch.setattr(runner, "Event", Interrupt)
    with pytest.raises(runner.StopRun, match=failure):
        runner.run(args, provider, play, play)
    assert query(args, "SELECT attempt,http_status FROM interrupted") == [(1, 429)]
    assert query(args, "SELECT * FROM receipts") == []


@pytest.mark.parametrize("retries", [-1, 6, True])
def test_invalid_retry_count_fails_before_dispatch(scenario, retries):
    args, provider = scenario
    args.retry_429 = retries
    with pytest.raises(runner.StopRun, match="configuration"):
        runner.run(args, provider, play, play)
    assert not args.root.exists()


@pytest.mark.parametrize("adjusted, tokens", [(1, None), (0, 123)])
def test_throttle_archive_requires_zero_charges_and_no_usage(
    scenario, adjusted, tokens
):
    args, provider = scenario
    path, _ = runner.initialize(args, provider.ROUTES[args.model])
    with closing(sqlite3.connect(path)) as db, db:
        rid = db.execute(
            """INSERT INTO receipts(model,case_id,phase,seq,status,http_status,
                           cost_nusd,cache_adjusted_nusd,input_tokens,reserved_nusd)
                           VALUES('mock','T01','city',1,'rejected',429,0,?,?,25512000)""",
            (adjusted, tokens),
        ).lastrowid
        with pytest.raises(runner.StopRun, match="throttle_archive_failed"):
            runner.archive_throttle(db, args.model, rid)
        assert db.execute("SELECT rowid FROM receipts").fetchall() == [(rid,)]


def test_shared_cap_serializes_pending_reservations(scenario, monkeypatch):
    args, provider = scenario
    path, _ = runner.initialize(args, provider.ROUTES[args.model])
    barrier = Barrier(2)
    monkeypatch.setattr(runner, "CAP", 99)

    def compete(key):
        with closing(sqlite3.connect(path)) as db:
            barrier.wait()
            try:
                runner.reserve(db, key, "T01", "city", 1, 60, Event())
            except runner.StopRun as exc:
                return str(exc)
            return "reserved"

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(compete, provider.ROUTES)) == ["budget", "reserved"]
    assert query(args, "SELECT status,reserved_nusd FROM receipts") == [("pending", 60)]


def test_reject_unsafe_paths_and_snapshot(scenario, monkeypatch):
    args, provider = scenario
    args.root.mkdir()
    args.root.chmod(0o755)
    with pytest.raises(runner.StopRun, match="private"):
        runner.run(args, provider, play, play)
    args.root.chmod(0o700)
    monkeypatch.setitem(runner.package.PINNED, "records.json", "unexpected")
    with pytest.raises(runner.StopRun, match="snapshot_changed"):
        runner.run(args, provider, play, play)
    assert query(args, "SELECT count(*) FROM receipts") == [(0,)]


def test_gcloud_flag_selects_cli_auth_without_requesting_a_token(monkeypatch, tmp_path):
    from cinnamon_bench import experiment

    monkeypatch.setattr(experiment.api, "_access_token", None)
    monkeypatch.setattr(
        runner.sys,
        "argv",
        [
            "run_experiment",
            "--model",
            "gemini-flash",
            "--root",
            str(tmp_path),
            "--stage",
            "probe",
            "--gcloud",
        ],
    )
    calls = []

    def inspect(args, provider, city_play, guided_play):
        calls.append((args.model, provider.api._access_token))

    monkeypatch.setattr(runner, "run", inspect)
    runner.main()
    assert calls == [("gemini-flash", runner.meter.token)]


@pytest.fixture
def interrupted(scenario):
    args, provider = scenario
    runner.run(args, provider, play, play)
    args.stage = "pilot"
    args.jobs = 1

    def reject(*a):
        exc = RuntimeError("private")
        exc.status = 400
        raise exc

    rejected = SimpleNamespace(ROUTES=provider.ROUTES, generate=reject)
    with pytest.raises(runner.StopRun, match="http_400"):
        runner.run(args, rejected, play, play)
    # Model two concurrent peers at the stop: one had already made a
    # billable dispatch, the other had claimed its case but not yet called.
    with closing(sqlite3.connect(args.root / "ledger.sqlite")) as db, db:
        db.executemany(
            "INSERT INTO experiments VALUES (? ,?,'city',NULL)",
            [("mock", "T03"), ("mock", "T04"), ("other", "T03")],
        )
        db.execute("""INSERT INTO receipts(model,case_id,phase,seq,status,http_status,
                   cost_nusd,cache_adjusted_nusd,reserved_nusd)
                   VALUES('mock','T03','city',1,'settled',200,500000,491000,25512000),
                         ('other','T03','city',1,'rejected',429,0,0,25512000)""")
    return args, provider, rejected


def test_offline_recovery_keeps_completed_work_and_charges(interrupted, monkeypatch):
    args, provider, rejected = interrupted
    path = args.root / "ledger.sqlite"
    completed_sql = "SELECT * FROM experiments WHERE trace IS NOT NULL ORDER BY case_id"
    completed = query(args, completed_sql)
    original = query(args, "SELECT * FROM receipts ORDER BY model,case_id,seq")
    with closing(sqlite3.connect(path)) as db:
        used = runner.spent(db)
    monkeypatch.setattr(
        runner.sys,
        "argv",
        [
            "run_experiment",
            "--root",
            str(args.root),
            "--model",
            "mock",
            "--stage",
            "recover",
        ],
    )
    runner.main()
    assert query(args, completed_sql) == completed
    assert query(args, "SELECT model,case_id FROM experiments WHERE trace IS NULL") == [
        ("other", "T03")
    ]
    interrupted_rows = [
        row for row in original if row[0] == "mock" and row[1] in ("T02", "T03")
    ]
    assert query(args, "SELECT * FROM interrupted ORDER BY case_id") == [
        (*row, 1) for row in interrupted_rows
    ]
    assert query(args, "SELECT * FROM receipts ORDER BY model,case_id,seq") == [
        row for row in original if row not in interrupted_rows
    ]
    with closing(sqlite3.connect(path)) as db, monkeypatch.context() as patch:
        assert runner.spent(db) == used
        patch.setattr(runner, "CAP", used + 1)
        with pytest.raises(runner.StopRun, match="budget"):
            runner.reserve(db, "fresh", "T01", "city", 1, 2, Event())
    with pytest.raises(runner.StopRun, match="clean_rejection_required"):
        runner.recover(args.root, args.model)
    with pytest.raises(runner.StopRun, match="http_400"):
        runner.run(args, rejected, play, play)
    assert runner.recover(args.root, args.model) == {
        "attempt": 2,
        "cases": 1,
        "receipts": 1,
    }
    assert runner.recover(args.root, "other") == {
        "attempt": 1,
        "cases": 1,
        "receipts": 1,
    }
    assert runner.run(args, provider, play, play) == 14
    assert query(args, "SELECT count(*) FROM interrupted") == [(4,)]


@pytest.mark.parametrize("status", ["pending", "held"])
def test_recovery_requires_idle_ledger_and_resolved_usage(interrupted, status):
    args, _, _ = interrupted
    original = query(args, "SELECT * FROM experiments")
    with (
        runner.ledger_lock(args.root),
        pytest.raises(runner.StopRun, match="active_jobs"),
    ):
        runner.recover(args.root, args.model)
    with closing(sqlite3.connect(args.root / "ledger.sqlite")) as db, db:
        db.execute("UPDATE receipts SET status=? WHERE model='other'", (status,))
    with pytest.raises(runner.StopRun, match="unresolved_usage"):
        runner.recover(args.root, args.model)
    assert query(args, "SELECT * FROM experiments") == original
    assert query(args, "SELECT name FROM sqlite_master WHERE name='interrupted'") == []


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE receipts SET http_status=403 WHERE model='mock' AND status='rejected'",
        "UPDATE receipts SET cost_nusd=1 WHERE model='mock' AND status='rejected'",
        "UPDATE experiments SET trace='{}' WHERE model='mock' AND case_id='T02'",
        "UPDATE receipts SET phase='guided' WHERE model='mock' AND case_id='T03'",
    ],
)
def test_unsafe_archives_roll_back(interrupted, change):
    args, _, _ = interrupted
    with closing(sqlite3.connect(args.root / "ledger.sqlite")) as db, db:
        db.execute(change)
    original = query(args, "SELECT * FROM receipts")
    with pytest.raises(runner.StopRun):
        runner.recover(args.root, args.model)
    assert query(args, "SELECT * FROM receipts") == original
    assert query(args, "SELECT name FROM sqlite_master WHERE name='interrupted'") == []


def test_manually_hold_only_full_duration_unmetered_requests(interrupted):
    args, provider, _ = interrupted
    route = provider.ROUTES[args.model]
    with closing(sqlite3.connect(args.root / "ledger.sqlite")) as db, db:
        db.execute("""UPDATE receipts SET status='held', latency_ms=59999,
         cost_nusd=NULL, cache_adjusted_nusd=NULL, http_status=NULL
         WHERE status='rejected' AND model='mock'""")
    with pytest.raises(runner.StopRun, match="unverified_hold"):
        runner.recover(args.root, args.model, timeout_route=route)
    with closing(sqlite3.connect(args.root / "ledger.sqlite")) as db, db:
        db.execute("UPDATE receipts SET latency_ms=60124 WHERE status='held'")
        before = runner.spent(db)
    with pytest.raises(runner.StopRun, match="unresolved_usage"):
        runner.recover(args.root, args.model)
    assert runner.recover(args.root, args.model, timeout_route=route)["receipts"] == 2
    with closing(sqlite3.connect(args.root / "ledger.sqlite")) as db:
        assert runner.spent(db) == before
        assert db.execute(
            "SELECT reserved_nusd,cost_nusd FROM interrupted WHERE status='held'"
        ).fetchone() == (runner.maximum_cost(route), None)
    runner.run(args, provider, play, play)


def test_pilot_cap_releases_only_a_claim_with_no_request(scenario):
    args, provider = scenario
    provider.cap_nusd = 1
    with pytest.raises(runner.StopRun, match="budget"):
        runner.run(args, provider, play, play)
    assert query(args, "SELECT * FROM experiments") == []
    assert query(args, "SELECT * FROM receipts") == []
    provider.cap_nusd = runner.maximum_cost(provider.ROUTES[args.model])
    with pytest.raises(runner.StopRun, match="budget"):
        runner.run(args, provider, play, play)
    assert query(args, "SELECT trace FROM experiments") == [(None,)]
    assert query(args, "SELECT status FROM receipts") == [("settled",)]
    with pytest.raises(runner.StopRun, match="reconcile_before_resume"):
        runner.run(args, provider, play, play)
