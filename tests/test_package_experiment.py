"""Package complete synthetic measurements against the two real frozen panels."""

import csv
import io
import json
from shutil import copyfile
from zipfile import ZipFile

import pytest

from scripts import package_experiment as pack
from scripts.build_release import NOTICE_DIR

DATA = pack.DATA


def receipt(cid, phase, model="trial", rejected=False):
    return {
        "model": model,
        "case_id": cid,
        "phase": phase,
        "seq": 1,
        "status": "rejected" if rejected else "settled",
        "input_tokens": "" if rejected else 1000,
        "output_tokens": "" if rejected else 100,
        "cached_tokens": "" if rejected else 100,
        "cache_write_tokens": "" if rejected else 0,
        "latency_ms": 11,
        "http_status": 429 if rejected else 200,
        "cost_usd": 0 if rejected else 0.00015,
        "cache_adjusted_usd": 0 if rejected else 0.000141,
        "reserved_usd": 0.025256,
    }


def csv_bytes(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=pack.COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def totals(n, rejected=0):
    return {
        "calls": n + rejected,
        "cost_usd": n * 150 / 1e6,
        "cache_adjusted_usd": n * 141 / 1e6,
    }


def spend(settled, rejected, completed):
    return {
        **totals(settled, rejected),
        "settled": settled,
        "rejected": rejected,
        "held": 0,
        "held_usd": 0,
        "pending": 0,
        "completed": completed,
    }


@pytest.fixture(scope="module")
def files():
    models = [
        {
            "key": k,
            "profile": "revised",
            "limit": 512,
            "input_rate": 0.1,
            "output_rate": 0.5,
            "cached_rate": 0.01,
        }
        for k in ("trial", "rejected")
    ]
    sources = {name: (pack.ROOT / name).read_bytes() for name in pack.BASELINE}
    city = [json.loads(line) for line in sources["docs/data/cases.jsonl"].splitlines()]
    guided = json.loads(sources["docs/data/local/cases.json"])
    receipts = [
        receipt("T01", "interrupted1_city", rejected=True),
        receipt("CHI-L1A", "interrupted1_guided"),
        receipt("T01", "city", "rejected", rejected=True),
    ]
    results = []
    for phase, cases in (("city", city), ("guided", guided)):
        field = "rounds" if phase == "city" else "events"
        for case in cases:
            cid = case["id"]
            turns = []
            for seq, _ in enumerate(case["turns"], 1):
                receipts.append({**receipt(cid, phase), "seq": seq})
                turns.append(
                    {**totals(1), field: [{**totals(1), "round": 1, "kind": "decide"}]}
                )
            results.append(
                dict(
                    model="trial",
                    phase=phase,
                    case_id=cid,
                    turns=turns,
                    **totals(len(turns)),
                )
            )
    summary = {
        "total": spend(506, 2, 184),
        "models": {"trial": spend(506, 1, 184), "rejected": spend(0, 1, 0)},
    }
    return {
        **sources,
        DATA + "models.json": json.dumps(models).encode(),
        DATA + "results.json": json.dumps(results).encode(),
        DATA + "spend.json": json.dumps(summary).encode(),
        DATA + "receipts.csv": csv_bytes(receipts),
        DATA + "review.json": b"{}",
        DATA + "analysis.json": b"{}",
    }


@pytest.fixture
def root(files, tmp_path, monkeypatch):
    for name, raw in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    for name in pack.NOTICES:
        path = tmp_path / NOTICE_DIR / name
        path.parent.mkdir(parents=True, exist_ok=True)
        copyfile(pack.ROOT / NOTICE_DIR / name, path)
    monkeypatch.setattr(
        pack, "PINNED", {k: pack.sha(files[DATA + k]) for k in pack.PINNED}
    )
    return tmp_path


def test_pinned_download_is_deterministic_and_allowlisted(root):
    (root / DATA / "private.sqlite").write_text("must not appear")
    outputs = pack.release(root)
    assert outputs == pack.release(root)
    blob = outputs[pack.ZIP]
    assert (
        outputs[pack.ZIP + ".sha256"] == f"{pack.sha(blob)}  experiment.zip\n".encode()
    )
    manifest = json.loads(outputs[pack.MANIFEST])
    assert manifest["counts"] == {
        "cases": 184,
        "city_conversations": 160,
        "guided_conversations": 24,
        "conversations": 184,
        "turns": 505,
        "complete_routes": 1,
        "receipts": 508,
        "interrupted_receipts": 2,
        "rejected": 2,
        "held": 0,
    }
    expected = set(pack.BASELINE) | set(pack.NOTICES) | {DATA + k for k in pack.PINNED}
    assert {f["path"] for f in manifest["files"]} == expected
    with ZipFile(io.BytesIO(blob)) as z:
        assert z.namelist() == sorted(expected | {pack.MANIFEST})
        assert z.read(pack.MANIFEST) == outputs[pack.MANIFEST]
        for info in manifest["files"]:
            raw = z.read(info["path"])
            assert (len(raw), pack.sha(raw)) == (info["bytes"], info["sha256"])


def test_check_mode_never_replaces_stale_files(root):
    with pytest.raises(ValueError, match="Stale download"):
        pack.package(root, check=True)
    assert not (root / pack.MANIFEST).exists()
    pack.package(root)
    pack.package(root, check=True)
    before = (root / pack.ZIP).read_bytes()
    (root / "LICENSE.md").write_text("New notice")
    pack.package(root, check=True)
    (root / NOTICE_DIR / "LICENSE.md").write_text("Modified archived terms")
    with pytest.raises(ValueError, match="Unapproved notice"):
        pack.package(root, check=True)
    with pytest.raises(ValueError, match="Unapproved notice"):
        pack.package(root)
    assert (root / pack.ZIP).read_bytes() == before


def test_unapproved_or_linked_files_cannot_enter_release(root):
    (root / pack.ZIP).symlink_to(root / NOTICE_DIR / "LICENSE.md")
    with pytest.raises(ValueError, match="Unsafe output"):
        pack.package(root)
    assert not (root / pack.MANIFEST).exists()
    path = root / DATA / "analysis.json"
    path.unlink()
    path.symlink_to(root / NOTICE_DIR / "LICENSE.md")
    with pytest.raises(ValueError, match="unsafe file"):
        pack.release(root)
    path.unlink()
    path.write_text("changed")
    with pytest.raises(ValueError, match="Unapproved snapshot"):
        pack.release(root)


@pytest.mark.parametrize(
    "change", ["incomplete", "duplicate", "wrong_panel", "round", "turn"]
)
def test_coverage_and_costs_are_checked_per_case(files, change):
    path = DATA + "results.json"
    results = json.loads(files[path])
    if change == "incomplete":
        results.pop()
    elif change == "duplicate":
        results.append(results[0])
    elif change == "wrong_panel":
        results[0]["phase"] = "guided"
    elif change == "round":
        results[0]["turns"][0]["rounds"][0]["cost_usd"] = 0
    else:
        results[-1]["turns"][0]["cache_adjusted_usd"] = 0
    with pytest.raises(ValueError):
        pack.coverage({**files, path: json.dumps(results).encode()})


@pytest.mark.parametrize(
    "change", ["phase", "orphan", "price", "order", "rejected", "unsafe"]
)
def test_dispatch_integrity_including_interrupted_attempts(files, change):
    path = DATA + "receipts.csv"
    rows = list(csv.DictReader(io.StringIO(files[path].decode())))
    if change == "phase":
        rows[0]["phase"] = "interrupted0_city"
    elif change == "orphan":
        rows[1]["phase"] = "interrupted2_guided"
    elif change == "price":
        rows[1]["cached_tokens"] = "0"
    elif change == "order":
        rows[3]["seq"] = "2"
    elif change == "rejected":
        rows[3] = receipt("T01", "city", rejected=True)
    else:
        rows[0]["model"] = "=formula"
    with pytest.raises(ValueError):
        pack.coverage({**files, path: csv_bytes(rows)})


@pytest.mark.parametrize(
    "field", ["completed", "cost_usd", "calls", "rejected", "held_usd"]
)
def test_model_spend_counts_every_attempt(files, field):
    path = DATA + "spend.json"
    summary = json.loads(files[path])
    summary["models"]["trial"][field] += 1
    with pytest.raises(ValueError, match="ismatch"):
        pack.coverage({**files, path: json.dumps(summary).encode()})


def timeout():
    return {
        **receipt("T01", "interrupted2_city", rejected=True),
        "status": "held",
        "http_status": "",
        "latency_ms": 60_000,
        "cost_usd": "",
        "cache_adjusted_usd": "",
    }


@pytest.fixture
def archived(files):
    rows = list(csv.DictReader(io.StringIO(files[DATA + "receipts.csv"].decode())))
    rows.extend({**receipt("T01", "interrupted2_city"), "seq": n} for n in range(1, 4))
    rows.append({**timeout(), "seq": 4})
    summary = json.loads(files[DATA + "spend.json"])
    for item in (summary["total"], summary["models"]["trial"]):
        item["settled"] += 3
        item["held"] = 1
        item["held_usd"] = 0.025256
        item["calls"] += 4
        item["cost_usd"] = item["settled"] * 150 / 1e6
        item["cache_adjusted_usd"] = item["settled"] * 141 / 1e6
    return {
        **files,
        DATA + "spend.json": json.dumps(summary).encode(),
        DATA + "receipts.csv": csv_bytes(rows),
    }


def test_timeout_retains_three_paid_requests_and_full_hold(archived):
    counts = pack.coverage(archived)
    assert counts["held"] == 1
    assert counts["interrupted_receipts"] == 6
    assert counts["receipts"] == 512
    assert counts["conversations"] == 184


def test_guided_timeout_requires_exact_vertex_reservation():
    route = {"limit": 1024, "input_rate": 2, "output_rate": 12, "cached_rate": 0.2}
    row = {**timeout(), "phase": "interrupted1_guided", "reserved_usd": "0.512288"}
    pack.check_receipt(row, route)
    with pytest.raises(ValueError, match="Reservation"):
        pack.check_receipt({**row, "reserved_usd": "0.512287"}, route)


@pytest.mark.parametrize("target", ["trial", "total"])
@pytest.mark.parametrize(
    "change", [{"held_usd": 0.025255}, {"held": 0}, {"cost_usd": 0}]
)
def test_hold_and_paid_costs_reconcile_at_both_levels(archived, target, change):
    path = DATA + "spend.json"
    summary = json.loads(archived[path])
    row = summary["total"] if target == "total" else summary["models"][target]
    row.update(change)
    with pytest.raises(ValueError, match="ismatch"):
        pack.coverage({**archived, path: json.dumps(summary).encode()})


@pytest.mark.parametrize(
    "change",
    [
        {"status": "pending"},
        {"phase": "city"},
        {"phase": "guided"},
        {"phase": "interrupted0_city"},
        {"latency_ms": "59999.9999"},
        {"latency_ms": ""},
        {"latency_ms": "NaN"},
        {"http_status": "504"},
        {"input_tokens": "0"},
        {"output_tokens": "0"},
        {"cached_tokens": "0"},
        {"cache_write_tokens": "0"},
        {"cost_usd": "0"},
        {"cache_adjusted_usd": "0"},
        {"reserved_usd": "0.025255"},
    ],
)
def test_block_unresolved_or_altered_timeout(archived, change):
    path = DATA + "receipts.csv"
    rows = list(csv.DictReader(io.StringIO(archived[path].decode())))
    rows[-1].update(change)
    with pytest.raises(ValueError):
        pack.coverage({**archived, path: csv_bytes(rows)})
