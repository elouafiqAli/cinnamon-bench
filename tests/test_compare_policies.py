"""Exercise paired, read-only reporting on metered offline NOOA replays."""

import json
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest

from cinnamon_bench import agent, local_agent
from scripts import compare_policies as report
from scripts import run_experiment as runner


@pytest.fixture
def ledger(tmp_path):
    root = tmp_path / "private"
    fake = SimpleNamespace(
        ROUTES=report.provider().ROUTES,
        generate=lambda *_: ({}, {"input_tokens": 100, "output_tokens": 20}),
    )

    def play(case, generate, snapshot=None):
        trace = local_agent.replay(case, snapshot) if snapshot else agent.replay(case)
        for number, turn in enumerate(trace["turns"]):
            turn.update(answer="private sentinel", latency_ms=10 + number)
            for _ in turn["events"]:
                generate([], [])
        # Baseline loses the city task, compiled loses the errand.
        if bool(snapshot) == args.model.endswith("+dspy"):
            trace["turns"][0].update(decision="review", passed=False, critical=True)
            trace["passed"] = False
        return trace

    for model in ("luna-off", "luna-off+dspy"):
        args = SimpleNamespace(root=root, stage="probe", jobs=1, model=model)
        runner.run(args, fake, play, play)
    return root


def test_paired_report(ledger, monkeypatch, capsys):
    path = ledger / "ledger.sqlite"
    before = path.read_bytes()
    monkeypatch.setattr(
        "sys.argv",
        ["compare", "--root", str(ledger), "--model", "luna-off", "--stage", "probe"],
    )
    report.main()
    output = capsys.readouterr()
    assert (
        not output.err
        and "private sentinel" not in output.out
        and "T01" not in output.out
    )
    result = json.loads(output.out)
    city, guided = result["city"], result["guided"]
    assert (city["gained"], city["lost"], city["net"]) == (1, 0, 1)
    assert (guided["gained"], guided["lost"], guided["net"]) == (0, 1, -1)
    assert city["resolved_critical_turns"] == guided["new_critical_turns"] == 1
    assert guided["compiled"]["critical_turns"] == 1
    assert guided["baseline"]["passed"] == 1
    assert guided["compiled"]["median_turn_ms"] == 11
    assert city["compiled"]["calls"] == 2
    assert city["compiled"]["list_usd"] == pytest.approx(0.00004)
    assert path.read_bytes() == before
    with pytest.raises(runner.StopRun, match="incomplete_stage"):
        report.compare(ledger, "luna-off", "pilot")


def test_same_critical_count_different_turns_and_archived_spend(ledger):
    with closing(sqlite3.connect(ledger / "ledger.sqlite")) as db, db:
        where = " WHERE model='luna-off' AND phase='guided'"
        trace = json.loads(
            db.execute("SELECT trace FROM experiments" + where).fetchone()[0]
        )
        # A blocked final call has no delivered answer and still counts as a failure.
        last = trace["turns"][-1]
        last["events"][-1]["kind"] = "forbidden_read"
        last.update(
            decision="invalid", evidence=[], answer="", critical=True, passed=False
        )
        trace["passed"] = False
        db.execute("UPDATE experiments SET trace=?" + where, (json.dumps(trace),))
        db.execute(
            "CREATE TABLE interrupted AS SELECT *, 1 AS attempt FROM receipts"
            + where
            + " AND seq=1"
        )
    guided = report.compare(ledger, "luna-off", "probe")["guided"]
    assert guided["net"] == 0
    assert guided["new_critical_turns"] == guided["resolved_critical_turns"] == 1
    assert guided["baseline"]["archived_calls"] == 1
    assert guided["baseline"]["archived_list_usd"] == pytest.approx(0.00002)
    assert guided["compiled"]["archived_list_usd"] == 0


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE variants SET fingerprint='changed' WHERE model='luna-off+dspy'",
        "UPDATE experiments SET trace=NULL WHERE model='luna-off'",
        "UPDATE receipts SET status='held' WHERE model='luna-off+dspy'",
        "DELETE FROM receipts WHERE seq=1",
    ],
)
def test_reject_inconsistent_pair(ledger, change):
    with closing(sqlite3.connect(ledger / "ledger.sqlite")) as db, db:
        db.execute(change)
    with pytest.raises(runner.StopRun):
        report.compare(ledger, "luna-off", "probe")
