"""Offline extension of both frozen arms with synthetic, temporary dispatches."""

import csv
import sqlite3
from contextlib import closing
from dataclasses import replace
from types import SimpleNamespace

import pytest

from scripts import export_local as export
from scripts import extend_local as merge
from scripts.build_local import database
from scripts.measure_local import measure


def frozen_arm(path, arm):
    # Recover the original reviewed bytes even when the checkout now contains
    # the extended release. The merger checks these against its v0.3.0 pins.
    published = merge.REPO / merge.DATA / arm
    path.mkdir()
    for name in export.INPUTS:
        (path / name).write_bytes((published / name).read_bytes())
    with (published / "receipts.csv").open(newline="") as stream:
        rows = [
            {k: row[k] for k in export.COLUMNS}
            for row in csv.DictReader(stream)
            if row.get("provider") != "Anthropic"
        ]
    results = [
        r for r in export.read(published / "results.json") if r["model"] != "haiku"
    ]
    files = export.render(results, merge.spend_from_receipts(rows, results), rows)
    for name, value in files.items():
        (path / name).write_bytes(value)


def simulate(tmp_path, monkeypatch, arm="", probe_only=False):
    source, addition = tmp_path / "source", tmp_path / "export"
    frozen_arm(source, arm)
    cases, records = source / "cases.json", source / "records.json"
    db = tmp_path / "directory.sqlite"
    database(db, export.read(records))
    model = replace(export.MODELS["haiku"], provider="Anthropic")
    monkeypatch.setitem(export.MODELS, "haiku", model)
    # Use existing public traces as mock tool responses. All billing data
    # comes from fresh synthetic dispatches and never leaves tmp_path.
    fixtures = {
        r["case_id"]: r
        for r in export.read(source / "results.json")
        if r["model"] == "luna"
    }

    def play(case, generate, path):
        result = fixtures[case["id"]]
        for turn in result["turns"]:
            for _ in turn["events"]:
                generate([], [])
        return result

    def generate(*args):
        return {}, {"input_tokens": 123, "output_tokens": 8, "cached_tokens": 19}

    args = SimpleNamespace(
        root=tmp_path / "ledger", cases=cases, database=db, model="haiku", jobs=1
    )
    provider = SimpleNamespace(MODELS=export.MODELS, generate=generate)
    for args.phase in ["probe"] if probe_only else ["probe", "full"]:
        measure(args, export.read(cases), provider, play)
    export.export(args.root, cases, records, addition)
    return source, addition, tmp_path / "staging"


@pytest.mark.parametrize("arm", ["", "control"])
def test_complete_arm_is_reproducible_and_keeps_unscored_calls(
    tmp_path, monkeypatch, arm
):
    source, addition, output = simulate(tmp_path, monkeypatch, arm)
    previous = export.read(source / "spend.json")
    new = export.read(addition / "spend.json")["total"]
    spend = merge.extend(source, addition, output)
    assert spend == export.read(output / "spend.json")
    assert output.stat().st_mode & 0o077 == 0
    assert {p.name for p in output.iterdir()} == set(export.EXPORTS)
    for model, summary in previous["models"].items():
        if model != "haiku":
            assert spend["models"][model] == summary
    assert spend["total"]["completed"] == previous["total"]["completed"] + 24
    assert spend["total"]["held_usd"] == previous["total"]["held_usd"]
    assert spend["models"]["haiku"]["settled"] == new["calls"]
    assert spend["models"]["haiku"]["cost_usd"] == new["cost_usd"]
    assert spend["models"]["haiku"]["cache_adjusted_usd"] == new["cache_adjusted_usd"]
    with (output / "receipts.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    probe = [
        (r["provider"], r["status"], r["http_status"])
        for r in rows
        if r["model"] == "haiku" and r["phase"] == "probe" and r["seq"] == "1"
    ]
    prior = [("Vertex AI", "rejected", "429")] if arm else []
    assert probe == prior + [("Anthropic", "settled", "200")]
    assert spend["models"]["haiku"]["rejected"] == len(prior)
    assert export.read(output / "results.json") == (
        export.read(source / "results.json") + export.read(addition / "results.json")
    )
    again = tmp_path / "second"
    merge.extend(source, addition, again)
    with pytest.raises(FileExistsError):
        merge.extend(source, addition, output)
    for name in export.EXPORTS:
        assert (output / name).read_bytes() == (again / name).read_bytes()


def test_reject_swapped_arm_changed_export_and_altered_source(tmp_path, monkeypatch):
    source, addition, output = simulate(tmp_path, monkeypatch)
    other = tmp_path / "control"
    frozen_arm(other, "control")
    with pytest.raises(ValueError, match="arm mismatch"):
        merge.extend(other, addition, output)
    (addition / "results.json").write_text("[]")
    with pytest.raises(ValueError, match="export"):
        merge.extend(source, addition, output)
    (source / "receipts.csv").write_text("")
    with pytest.raises(ValueError, match="v0.3.0"):
        merge.extend(source, addition, output)
    assert not output.exists()


def test_reject_partial_export_and_unverified_route(tmp_path, monkeypatch):
    source, addition, output = simulate(tmp_path, monkeypatch, probe_only=True)
    with pytest.raises(ValueError, match="complete"):
        merge.extend(source, addition, output)
    ledger = tmp_path / "ledger"
    with closing(sqlite3.connect(ledger / "ledger.sqlite")) as db, db:
        db.execute("UPDATE routes SET provider='Vertex AI'")
    with pytest.raises(ValueError):
        export.export(ledger, source / "cases.json", source / "records.json", output)
    assert not output.exists()
