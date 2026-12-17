"""Exercise the city extension with synthetic usage and no credentials."""

import csv
import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import extend_city as city


@dataclass(frozen=True)
class Direct:
    provider: str = "Anthropic"
    model_id: str = "claude-haiku-5-5"
    name: str = "Claude Haiku 5.5"
    input_rate: float = 0.10
    output_rate: float = 0.50
    cached_rate: float = 0.01


@pytest.fixture
def run(tmp_path):
    args = SimpleNamespace(
        root=tmp_path / "private", phase="probe", max_usd=Decimal(1), jobs=5
    )
    usage = {
        "input_tokens": 100,
        "output_tokens": 10,
        "cached_tokens": 40,
        "cache_write_tokens": 3,
    }
    return args, SimpleNamespace(
        MODELS={"haiku": Direct()}, generate=Mock(return_value=({}, usage))
    )


def play(case, generate, bounded=True):
    turns = []
    for ref in case["turns"]:
        reads = ref["required_reads"]
        events = []
        if reads:
            events.append({"kind": "read", "round": 1, "calls": len(reads)})
        events.append({"kind": "decide", "round": len(events) + 1, "calls": 1})
        for _ in events:
            generate([], [])
        turns.append(
            {
                "prompt": ref["prompt"],
                "events": events,
                "answer": "https://private.example"
                if case["id"] == "T01"
                else "Example",
                **ref["expected"],
                "reads": reads,
                "latency_ms": 20,
                "passed": True,
                "critical": False,
            }
        )
    return {"turns": turns, "passed": True, "internal_notes": "omit me"}


def test_probe_resume_and_budget_binding(run):
    args, provider = run
    args.phase = "full"
    with pytest.raises(city.StopRun, match="probe_required"):
        city.measure(*run, play)
    provider.generate.assert_not_called()
    args.phase = "probe"
    assert city.measure(*run, play) == city.measure(*run, play) == 2
    assert provider.generate.call_count == 4
    args.max_usd = Decimal(2)
    with pytest.raises(city.StopRun, match="campaign_changed"):
        city.measure(*run, play)
    assert provider.generate.call_count == 4


def test_provider_root_and_reservation_gate(run):
    args, provider = run
    provider.MODELS["haiku"] = replace(Direct(), provider="Vertex AI")
    with pytest.raises(city.StopRun, match="direct_haiku"):
        city.measure(*run, play)
    provider.MODELS["haiku"] = Direct()
    args.root.mkdir()
    (args.root / "ledger.sqlite").touch()
    with pytest.raises(city.StopRun, match="private"):
        city.measure(*run, play)
    args.root = args.root / "separate"
    args.max_usd = Decimal("0.001")
    with pytest.raises(city.StopRun, match="budget"):
        city.measure(*run, play)
    provider.generate.assert_not_called()


@pytest.mark.parametrize("status", [429, 503, None])
def test_no_implicit_retries_or_error_disclosure(run, status):
    args, provider = run
    failure = RuntimeError("private response")
    failure.status = status
    provider.generate.side_effect = failure
    with pytest.raises(city.StopRun) as error:
        city.measure(*run, play)
    assert "private response" not in str(error.value)
    with pytest.raises(city.StopRun, match="reconcile_before_resume"):
        city.measure(*run, play)
    provider.generate.assert_called_once()
    with closing(sqlite3.connect(city.private_ledger(args.root))) as db:
        state, cost = db.execute("SELECT status,cost_nusd FROM receipts").fetchone()
    assert (state, cost) == (("rejected", 0) if status == 429 else ("held", None))


def test_probe_and_pilot_reject_invalid_responses(run):
    args, _provider = run
    cases = city.schedule(city.panel(), "primary")
    with pytest.raises(city.StopRun, match="failed_probe"):
        city.validate_progress({"T01": {"turns": [{"reads": []}]}}, cases)
    city.measure(*run, play)

    def invalid(case, generate, bounded=True):
        trace = play(case, generate)
        trace["turns"][0]["decision"] = "invalid"
        return trace

    args.phase = "full"
    with pytest.raises(city.StopRun, match="failed_pilot"):
        city.measure(*run, invalid)
    with closing(sqlite3.connect(city.private_ledger(args.root))) as db:
        assert db.execute("SELECT count(*) FROM results").fetchone()[0] == 5


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    path = tmp_path_factory.mktemp("v030")
    for name, data in city.original_snapshot(city.release.DATA).items():
        assert city.release.sha(data) == city.BASE[name]
        (path / name).write_bytes(data)
    return path


def test_reject_changed_sources(base, tmp_path):
    for name in city.BASE:
        (tmp_path / name).write_bytes((base / name).read_bytes())
    with (tmp_path / "receipts.csv").open("ab") as stream:
        stream.write(b"extra")
    with pytest.raises(city.StopRun, match="original_city_snapshot"):
        city.original_snapshot(tmp_path)


def test_export_preserves_vertex_attempts_and_reconciles(run, base):
    args, provider = run
    city.measure(*run, play)
    with pytest.raises(city.StopRun, match="incomplete_panel"):
        city.export(args.root, base)
    args.phase = "full"
    assert city.measure(*run, play) == 160
    calls = provider.generate.call_count
    assert city.measure(*run, play) == 160
    assert provider.generate.call_count == calls
    city.export(args.root, base)
    review = args.root / "review"
    original = json.loads((base / "study.json").read_bytes())
    study = json.loads((review / "study.json").read_bytes())
    assert study["results"][: len(original["results"])] == original["results"]
    assert study["controls"] == original["controls"]
    assert study["withheld"] == original["withheld"] + 1
    assert b"omit me" not in (review / "study.json").read_bytes()
    assert b"private.example" not in (review / "study.json").read_bytes()
    assert (
        (review / "receipts.csv")
        .read_bytes()
        .startswith((base / "receipts.csv").read_bytes())
    )
    with (review / "receipts.csv").open() as f:
        rows = list(csv.DictReader(f))
    first = rows[-calls]
    assert first["attempt"] == "primary/haiku/T01/8" and first["input_tokens"] == "105"
    assert first["cost_usd"] == "1.55e-05"
    assert first["cache_adjusted_usd"] == "1.19e-05"
    assert len(rows) == study["budget"]["calls"] == original["budget"]["calls"] + calls
    assert study["budget"]["rejected"] == original["budget"]["rejected"]
    assert study["metrics"]["models"]["haiku"]["overall"]["passed"] == 160
    roster = next(m for m in study["models"] if m["key"] == "haiku")
    assert roster["provider"] == "Anthropic"
    assert roster["prior_rejections"]["receipt_ids"] == [11, 27, 5619, 8374]
    with closing(sqlite3.connect(city.private_ledger(args.root))) as db, db:
        db.execute("UPDATE receipts SET cost_nusd=0 WHERE rowid=1")
    with pytest.raises(city.StopRun, match="inconsistent"):
        city.export(args.root, base)


def test_controls_require_primary_and_use_full_history_only_for_context(run, base):
    args, provider = run
    args.phase = "controls"
    with pytest.raises(city.StopRun, match="primary_required"):
        city.measure(*run, play)
    provider.generate.assert_not_called()
    args.phase = "probe"
    city.measure(*run, play)
    args.phase = "full"
    city.measure(*run, play)
    args.phase, args.jobs = "controls", 9
    play_mock = Mock(side_effect=play)
    assert city.measure(*run, play_mock) == 216
    assert city.measure(*run, play_mock) == 216
    assert play_mock.call_count == 56
    assert [call.kwargs["bounded"] for call in play_mock.call_args_list] == [
        False
    ] * 16 + [True] * 40
    city.export(args.root, base)
    study = json.loads((args.root / "review/study.json").read_bytes())
    context = study["controls"]["context"]["haiku"]
    repeat = study["controls"]["repeat"]["haiku"]
    roster = next(m for m in study["models"] if m["key"] == "haiku")
    assert roster["status"] == "160 / 160 complete"
    assert context["comparisons"] == context["observations"] == 16
    assert context["turns"] == 48
    assert (
        repeat["comparisons"]
        == repeat["control_passes"]
        == repeat["baseline_passes"]
        == 40
    )
    assert repeat["observations"] == 50
    assert repeat["wins"] == repeat["losses"] == 0
    assert repeat["turn_p50_ms"] == repeat["turn_p95_ms"] == 20
    assert study["metrics"]["models"]["haiku"]["overall"]["completed"] == 160
