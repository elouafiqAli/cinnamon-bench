"""Offline projection from a shared ledger, including unfinished conversations."""

import csv
import json
import sqlite3
from contextlib import closing
from copy import deepcopy
from types import SimpleNamespace

import pytest

from cinnamon_bench import agent, local_agent
from scripts import export_experiment as exporter
from scripts import run_experiment as runner

PRICE = 500_000
ADJUSTED = 491_000
RESERVED = 25_512_000


@pytest.fixture(scope="module")
def examples(tmp_path_factory):
    path = tmp_path_factory.mktemp("local") / "directory.sqlite"
    exporter.local.database(path, exporter.frozen("records.json"))
    city = next(c for c in exporter.panel() if c["id"] == "T01")
    guided = next(c for c in exporter.frozen("cases.json") if c["id"] == "CHI-L1A")
    return [
        ("city", city["id"], agent.replay(city)),
        ("guided", guided["id"], local_agent.replay(guided, path)),
    ]


def insert(db, key, cid, phase, seq, status):
    values = {
        "settled": (1000, 800, 100, 0, PRICE, ADJUSTED, 11.0, 200),
        "held": (None, None, None, None, None, None, 11.0, 503),
        "pending": (None,) * 8,
        "rejected": (None, None, None, None, 0, 0, 11.0, 429),
    }
    db.execute(
        """INSERT INTO receipts(model,case_id,phase,seq,status,reserved_nusd,
        input_tokens,output_tokens,cached_tokens,cache_write_tokens,cost_nusd,
        cache_adjusted_nusd,latency_ms,http_status)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (key, cid, phase, seq, status, RESERVED, *values[status]),
    )


@pytest.fixture
def experiment(examples, tmp_path, monkeypatch):
    rate = SimpleNamespace(input_rate=0.1, output_rate=0.5, cached_rate=0.01)
    variant = SimpleNamespace(rate=rate, limit=1024)
    monkeypatch.setattr(exporter, "ROUTES", {"trial": variant, "ongoing": variant})
    root, out = tmp_path / "private", tmp_path / "review"
    root.mkdir(mode=0o700)
    with closing(sqlite3.connect(root / "ledger.sqlite")) as db, db:
        db.executescript(runner.SCHEMA)
        db.executemany(
            "INSERT INTO variants VALUES (?,?)",
            [(k, runner.fingerprint(route)) for k, route in exporter.ROUTES.items()],
        )
        for phase, cid, raw in deepcopy(examples):
            n = sum(len(t["events"]) for t in raw["turns"])
            for seq in range(1, n + 1):
                insert(db, "trial", cid, phase, seq, "settled")
            raw.update(
                model="trial",
                case_id=cid,
                latency_ms=15.5,
                calls=n,
                cost_usd=PRICE * n / 1e9,
                cache_adjusted_usd=ADJUSTED * n / 1e9,
                private="never export",
            )
            raw["turns"][0]["events"][0]["raw"] = "never export"
            raw["turns"][0]["answer"] = "https://private.example"
            db.execute(
                "INSERT INTO experiments VALUES (?,?,?,?)",
                ("trial", cid, phase, json.dumps(raw)),
            )
        insert(db, "ongoing", "T01", "city", 1, "rejected")
        insert(db, "ongoing", "T02", "city", 1, "settled")
        insert(db, "ongoing", "T02", "city", 2, "held")
        insert(db, "ongoing", "T03", "city", 1, "pending")
        insert(db, "ongoing", "T04", "city", 1, "settled")
        db.execute("INSERT INTO experiments VALUES('ongoing','T04','city',NULL)")
    return root, out


def test_prices_projection_replay_and_pending_work(experiment):
    root, out = experiment
    spend = exporter.export(root, out)
    assert spend == json.loads((out / "spend.json").read_bytes())
    assert spend["models"]["ongoing"] == {
        "calls": 5,
        "completed": 0,
        "settled": 2,
        "rejected": 1,
        "held": 1,
        "pending": 1,
        "held_usd": 2 * RESERVED / 1e9,
        "cost_usd": 2 * PRICE / 1e9,
        "cache_adjusted_usd": 2 * ADJUSTED / 1e9,
    }
    assert spend["total"]["completed"] == 2
    assert (out.stat().st_mode & 0o077) == 0
    with (out / "receipts.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert tuple(rows[0]) == exporter.local.COLUMNS
    assert len(rows) == spend["total"]["calls"]
    assert next(r for r in rows if r["status"] == "held")["cost_usd"] == ""
    assert next(r for r in rows if r["status"] == "rejected")["cost_usd"] == "0.0"
    text = (out / "results.json").read_text()
    assert all(s not in text for s in ("never export", "private.example", '"prompt"'))
    results = json.loads(text)
    assert {r["phase"] for r in results} == {"city", "guided"}
    for result in results:
        assert result["model"] == "trial" and result["passed"]
        assert result["turns"][0]["answer_status"] == "withheld"
        assert result["turns"][0]["answer"] == ""
        assert result["cost_usd"] == result["calls"] * PRICE / 1e9
        for t in result["turns"]:
            assert t["passed"] and t["evidence_grounded"] and t["required_reads"]
            assert t["cache_adjusted_usd"] == t["calls"] * ADJUSTED / 1e9
            assert t["cost_usd"] == t["calls"] * PRICE / 1e9
            if result["phase"] == "city":
                assert t["rounds"][0]["views"] == ["search"]
                assert t["rounds"][0]["latency_ms"] == 11.0
                assert t["rounds"][1]["cost_usd"] == PRICE / 1e9
            else:
                assert t["events"][0]["cost_usd"] == PRICE / 1e9
                assert t["tools"][0]["result_ids"]


def test_filter_selects_results_and_receipts(experiment):
    root, out = experiment
    report = exporter.export(root, out, "ongoing")
    assert list(report["models"]) == ["ongoing"]
    assert report["total"] == report["models"]["ongoing"]
    assert json.loads((out / "results.json").read_text()) == []
    report = exporter.export(root, out, "trial")
    assert report["total"] == report["models"]["trial"]
    assert report["total"]["held_usd"] == 0
    assert "ongoing" not in (out / "receipts.csv").read_text()
    with pytest.raises(ValueError):
        exporter.export(root, out, "unknown")


def test_verify_selected_route_identity_without_blocking_other_models(experiment):
    root, out = experiment
    with closing(sqlite3.connect(root / "ledger.sqlite")) as db, db:
        db.execute("UPDATE variants SET fingerprint='stale' WHERE model='ongoing'")
    assert exporter.export(root, out, "trial")["total"]["completed"] == 2
    with pytest.raises(ValueError):
        exporter.export(root, out)


def add_interrupted(db):
    db.execute(
        "CREATE TABLE IF NOT EXISTS interrupted AS SELECT *, 0 AS attempt FROM receipts WHERE 0"
    )
    # One paid call in each panel. The guided case was a peer that stopped
    # before another call, the city case encountered an HTTP 429.
    db.execute(
        "INSERT INTO interrupted SELECT *, 1 FROM receipts WHERE model='trial' AND seq=1"
    )
    db.execute(
        "INSERT INTO interrupted SELECT *, 1 FROM receipts WHERE model='ongoing' AND case_id='T01'"
    )
    db.execute("UPDATE interrupted SET model='trial',seq=2 WHERE status='rejected'")
    # A second interrupted attempt, then a successful conversation in receipts.
    db.execute(
        "INSERT INTO interrupted SELECT *, 2 FROM receipts WHERE model='ongoing' AND case_id='T01'"
    )
    db.execute("UPDATE interrupted SET model='trial',http_status=400 WHERE attempt=2")


def test_interrupted_attempts_count_toward_spend_only(experiment):
    root, out = experiment
    before = exporter.export(root, out)
    results = (out / "results.json").read_bytes()
    with closing(sqlite3.connect(root / "ledger.sqlite")) as db, db:
        add_interrupted(db)
    after = exporter.export(root, out)
    assert results == (out / "results.json").read_bytes()
    assert after["models"]["ongoing"] == before["models"]["ongoing"]
    for old, new in [
        (before["total"], after["total"]),
        (before["models"]["trial"], after["models"]["trial"]),
    ]:
        assert new["completed"] == old["completed"] == 2
        assert new["calls"] == old["calls"] + 4
        assert new["settled"] == old["settled"] + 2
        assert new["rejected"] == old["rejected"] + 2
        assert new["cost_usd"] == pytest.approx(old["cost_usd"] + 2 * PRICE / 1e9)
        assert new["cache_adjusted_usd"] == pytest.approx(
            old["cache_adjusted_usd"] + 2 * ADJUSTED / 1e9
        )
    selected = exporter.export(root, out, "trial")
    assert selected["total"] == after["models"]["trial"]
    with (out / "receipts.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == selected["total"]["calls"]
    assert {
        (r["phase"], r["seq"], r["http_status"])
        for r in rows
        if r["phase"].startswith("interrupted")
    } == {
        ("interrupted1_city", "1", "200"),
        ("interrupted1_city", "2", "429"),
        ("interrupted2_city", "1", "400"),
        ("interrupted1_guided", "1", "200"),
    }
    assert exporter.export(root, out, "ongoing")["total"] == before["models"]["ongoing"]
    assert "interrupted" not in (out / "receipts.csv").read_text()


def test_interrupted_charges_count_against_global_cap_even_with_filter(
    experiment, monkeypatch
):
    root, out = experiment
    with closing(sqlite3.connect(root / "ledger.sqlite")) as db, db:
        used = db.execute(
            "SELECT sum(coalesce(cost_nusd,reserved_nusd)) FROM receipts"
        ).fetchone()[0]
        add_interrupted(db)
    monkeypatch.setattr(exporter, "CAP", used)
    with pytest.raises(ValueError):
        exporter.export(root, out, "ongoing")
    assert not out.exists()


@pytest.mark.parametrize("change", ["attempt=0", "cost_nusd=1", "seq=2"])
def test_reject_malformed_interrupted_attempts(experiment, change):
    root, out = experiment
    with closing(sqlite3.connect(root / "ledger.sqlite")) as db, db:
        add_interrupted(db)
        db.execute("UPDATE interrupted SET " + change + " WHERE phase='guided'")
    with pytest.raises(ValueError):
        exporter.export(root, out)
    assert not out.exists()


@pytest.mark.parametrize(
    "problem",
    [
        "usage",
        "phase",
        "reservation",
        "price",
        "views",
        "prompt",
        "answer_key",
        "guided_ids",
    ],
)
def test_invalid_receipt_or_trace_is_not_exported(experiment, problem):
    root, out = experiment
    edits = {
        "usage": "output_tokens=1025",
        "phase": "phase='guided'",
        "reservation": "reserved_nusd=0",
        "price": "cost_nusd=1",
    }
    with closing(sqlite3.connect(root / "ledger.sqlite")) as db, db:
        if problem in edits:
            db.execute(
                "UPDATE receipts SET "
                + edits[problem]
                + " WHERE model='trial' AND case_id='T01'"
            )
        else:
            cid = "CHI-L1A" if problem == "guided_ids" else "T01"
            row = db.execute(
                "SELECT trace FROM experiments WHERE model='trial' AND case_id=?",
                (cid,),
            ).fetchone()
            raw = json.loads(row[0])
            t = raw["turns"][0]
            if problem == "views":
                t["events"][0]["views"] = ["unauthorized"]
            elif problem == "answer_key":
                t["passed"] = False
            elif problem == "prompt":
                t["prompt"] = "another question"
            else:
                t["tools"][0]["result_ids"] = ["forged"]
            db.execute(
                "UPDATE experiments SET trace=? WHERE model='trial' AND case_id=?",
                (json.dumps(raw), cid),
            )
    with pytest.raises(ValueError):
        exporter.export(root, out)
    assert not out.exists()
