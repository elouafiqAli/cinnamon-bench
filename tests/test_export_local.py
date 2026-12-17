"""Synthetic private-run export. No live providers or release artifacts needed."""

import csv
import json
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest

from scripts.build_local import database
from scripts.export_local import MODELS, export
from scripts.measure_local import measure


@pytest.fixture
def scenario(tmp_path):
    root = tmp_path / "private"
    db = tmp_path / "city.sqlite"
    cases = tmp_path / "cases.json"
    records = tmp_path / "records.json"
    output = tmp_path / "review"
    row = {"place_id": "cafe", "category": "coffee", "id": "r1", "name": "Station cafe"}
    tables = {
        "Chicago": {
            "a": {
                "nearby": [row],
                "directory": [{**row, "id": "r2"}],
                "trip": [],
                "availability": [],
            }
        }
    }
    records.write_text(json.dumps(tables))
    database(db, tables)
    action = {"tool": "nearby", "args": {"category": "coffee"}}
    turn = {
        "anchor_id": "a",
        "expected": {"decision": "recommend", "evidence": ["r1"]},
        "required_reads": [action],
    }
    panel = [{"id": "CHI-1", "city": "Chicago", "turns": [turn]}]
    cases.write_text(json.dumps(panel))

    def play(case, generate, path):
        events = []
        for index, kind in enumerate(("read", "decide"), 1):
            generate([], [])
            events.append(
                {
                    "round": index,
                    "kind": kind,
                    "calls": 1,
                    "latency_ms": 1,
                    "private": "never export",
                }
            )
        call = {
            **action,
            "result_ids": ["r1"],
            "round": 1,
            "latency_ms": 0.1,
            "raw": "never export",
        }
        item = {
            "decision": "recommend",
            "answer": "Station cafe",
            "evidence": ["r1"],
            "events": events,
            "tools": [call],
            "reads": ["nearby"],
            "latency_ms": 3,
            "passed": True,
            "critical": False,
            "hidden": "never export",
        }
        return {"turns": [item], "passed": True}

    args = SimpleNamespace(
        root=root, cases=cases, database=db, model="luna", jobs=1, phase="probe"
    )

    def fake(*args):
        return {}, {"input_tokens": 125, "output_tokens": 12, "cached_tokens": 20}

    measure(args, panel, SimpleNamespace(MODELS=MODELS, generate=fake), play)
    return root, cases, records, output


def test_public_projection(scenario):
    spend = export(*scenario)
    output = scenario[-1]
    text = (output / "results.json").read_text()
    assert "never export" not in text
    result = json.loads(text)[0]
    turn = result["turns"][0]
    assert all(
        turn[k]
        for k in ("passed", "required_reads", "decision_correct", "evidence_grounded")
    )
    assert spend["models"]["luna"] == spend["total"]
    assert spend["total"]["settled"] == 2
    assert result["cost_usd"] == spend["total"]["cost_usd"]
    with (output / "receipts.csv").open() as stream:
        receipts = list(csv.DictReader(stream))
    assert len(receipts) == 2
    assert "started_utc" not in receipts[0]


def test_only_same_city_citations_retained(scenario):
    file = scenario[0] / "luna/CHI-1.json"
    raw = json.loads(file.read_text())
    raw["passed"] = False
    raw["turns"][0].update(passed=False, critical=True, evidence=["r2", "rffffee000"])
    file.write_text(json.dumps(raw))
    export(*scenario)
    turn = json.loads((scenario[-1] / "results.json").read_text())[0]["turns"][0]
    assert turn["evidence"] == ["r2", "unverified"]
    assert turn["critical"] and not turn["evidence_grounded"]


@pytest.mark.parametrize("kind", ["ids", "grade", "price", "panel", "cost", "round"])
def test_detect_tampering(scenario, kind):
    root, cases, _, output = scenario
    path = root / "luna/CHI-1.json"
    raw = json.loads(path.read_text())
    turn = raw["turns"][0]
    if kind == "ids":
        turn["tools"][0]["result_ids"] = ["r2"]
    elif kind == "round":
        turn["tools"][0]["round"] = 2
    elif kind == "grade":
        turn["passed"] = False
    elif kind == "price":
        with closing(sqlite3.connect(root / "ledger.sqlite")) as db, db:
            db.execute("UPDATE receipts SET cost_nusd=1")
    elif kind == "panel":
        cases.write_text(cases.read_text() + "\n")
    else:
        turn["cost_usd"] = 1
    path.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        export(*scenario)
    assert not output.exists()
