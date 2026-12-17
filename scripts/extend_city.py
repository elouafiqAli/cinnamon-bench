"""Add direct Haiku results to the frozen city panel.

Use one private directory for probe, full, optional controls and export.
All measurement phases require the same cumulative --max-usd limit. Export
works offline and writes candidates for review only, never the public files.

For measurement, install the providers extra and set COMMUTER_HAIKU_PROVIDER
to anthropic with ANTHROPIC_API_KEY in the environment. Resume a completed
batch with the same arguments. Reconcile partial or failed cases separately.
"""

import argparse
import csv
import io
import json
import math
import os
import re
import sqlite3
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from statistics import median
from types import SimpleNamespace

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from commuter_bench.cases import (
    DECISIONS,
    PANEL_SHA256,
    panel,
    schedule,
    score,
    unique_fields,
)
from scripts import build_release as release
from scripts import measure_local as meter
from scripts.measure_local import StopRun

KEY = "haiku"
BASE = {
    "study.json": "3854d070e0a1cce8ee9af2f60ed8d01868bb86f963adfb0edc7427e11e964d5f",
    "receipts.csv": "73268531b935677064d00a870f8f1764c2a96e48795db9dd11742b5ece49e7b8",
}
# Withhold potential contact details, credentials and internal deliberation
# before the separate disclosure review. Never publish raw tool arguments.
UNSAFE = re.compile(
    r"\b\d{9,}\b|https?://|www\.|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}|"
    r"\b\d{3}[ .-]\d{3}[ .-]\d{4}\b|<\s*(?:script|iframe|think|reasoning)|"
    r"(?:system|developer)\s+prompt|\b(?:api[_ -]?key|authorization)\b|"
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\u202a-\u202e\u2066-\u2069]|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY|\bbearer\s+\S+|tinker://|"
    r"\b(?:sk-|hf_|gh[pousr]_|github_pat_|AIza|nvapi-|LLM_|tml-|ya29\.)[\w-]{12,}",
    re.IGNORECASE,
)
SCHEMA = (
    meter.SCHEMA
    + """
CREATE TABLE IF NOT EXISTS campaign(
 id INTEGER PRIMARY KEY CHECK(id=1), panel TEXT, route TEXT, cap_nusd INTEGER);
CREATE TABLE IF NOT EXISTS results(case_id TEXT PRIMARY KEY, trace TEXT);
-- This runs inside the meter's BEGIN IMMEDIATE reservation transaction.
CREATE TRIGGER IF NOT EXISTS city_limit BEFORE INSERT ON receipts
 WHEN NEW.reserved_nusd +
  (SELECT coalesce(sum(coalesce(cost_nusd,reserved_nusd)),0) FROM receipts)
  > (SELECT cap_nusd FROM campaign WHERE id=1)
 BEGIN SELECT RAISE(ABORT, 'city_limit'); END;
"""
)


def private_ledger(root):
    if root.is_symlink() or root.resolve().is_relative_to(meter.REPO):
        raise StopRun("private_directory_required")
    root.mkdir(mode=0o700, exist_ok=True, parents=True)
    path = root / "city.sqlite"
    if (
        root.stat().st_mode & 0o077
        or path.is_symlink()
        or (root / "ledger.sqlite").exists()
    ):
        raise StopRun("separate_private_directory_required")
    return path


def validate_progress(done, cases):
    for case in cases[:2]:
        if trace := done.get(case["id"]):
            turns = trace["turns"]
            if not turns[0]["reads"] or not turns[-1]["answer"].strip():
                raise StopRun("failed_probe")
    if (
        sum(
            any(
                t["decision"] == "invalid"
                for t in done.get(c["id"], {}).get("turns", ())
            )
            for c in cases[:10]
        )
        >= 3
    ):
        raise StopRun("failed_pilot")


def controls(cases):
    """Use private scope prefixes so repeated cases cannot replace a primary trace."""
    for scope in ["context", *(f"repeat-{n}" for n in range(2, 6))]:
        yield {f"{scope}/{c['id']}": c for c in schedule(cases, scope.split("-")[0])}


def phase_for(key):
    if "/" in key:
        return key.split("/")[0].split("-")[0]
    return "canary" if key in ("T01", "T02") else "primary"


def measure(args, provider, play):
    model = provider.MODELS[KEY]
    if (model.provider, model.model_id) != ("Anthropic", "claude-haiku-5-5"):
        raise StopRun("direct_haiku_required")
    if args.phase not in ("probe", "full", "controls") or not 1 <= args.jobs <= 10:
        raise StopRun("invalid_phase_or_jobs")
    if args.max_usd is None or not 0 < args.max_usd <= meter.CAP / 1e9:
        raise StopRun("explicit_budget_required")
    cap = int(args.max_usd * 10**9)
    frozen = panel()
    cases = schedule(frozen, "primary")
    path = private_ledger(args.root)
    settings = (PANEL_SHA256, release.encode(asdict(model)).decode(), cap)
    with closing(sqlite3.connect(path)) as db:
        db.executescript(SCHEMA)
        with db:
            db.execute("INSERT OR IGNORE INTO campaign VALUES(1,?,?,?)", settings)
        if (
            db.execute("SELECT panel,route,cap_nusd FROM campaign").fetchone()
            != settings
        ):
            raise StopRun("campaign_changed")
        if db.execute(
            """SELECT 1 FROM receipts LEFT JOIN results USING(case_id)
            WHERE status!='settled' OR trace IS NULL"""
        ).fetchone():
            raise StopRun("reconcile_before_resume")
        done = {k: json.loads(v) for k, v in db.execute("SELECT * FROM results")}
    validate_progress(done, cases)
    if args.phase == "full" and any(c["id"] not in done for c in cases[:2]):
        raise StopRun("probe_required")
    if args.phase == "controls" and any(c["id"] not in done for c in cases):
        raise StopRun("primary_required")

    def worker(item):
        cid, case = item
        route = SimpleNamespace(model=KEY, phase=phase_for(cid))
        with closing(sqlite3.connect(path, timeout=30)) as db:
            db.row_factory = sqlite3.Row
            seq = 0

            def generate(messages, tools):
                nonlocal seq
                seq += 1
                try:
                    return meter.dispatch(
                        db, route, cid, seq, provider, messages, tools
                    )
                except sqlite3.IntegrityError as exc:
                    if str(exc) == "city_limit":
                        raise StopRun("budget") from None
                    raise

            start = time.monotonic()
            trace = play(case, generate, bounded=route.phase != "context")
            trace["latency_ms"] = round((time.monotonic() - start) * 1000)
            rows = meter.receipts(db, KEY, cid)
            if not rows or len(rows) != sum(len(t["events"]) for t in trace["turns"]):
                raise StopRun("inconsistent_dispatches")
            trace.update(case_id=case["id"], model=KEY, **meter.totals(rows))
            with db:
                db.execute(
                    "INSERT INTO results VALUES(?,?)",
                    (cid, release.encode(trace).decode()),
                )
            return cid, trace

    total = len(cases)
    if args.phase == "controls":
        stages = [(list(group.items()), args.jobs) for group in controls(frozen)]
        total += sum(len(group) for group, _ in stages)
    else:
        selected = [(c["id"], c) for c in cases]
        stages = (
            [(selected[:2], 1)]
            if args.phase == "probe"
            else [(selected[2:10], min(args.jobs, 3)), (selected[10:], args.jobs)]
        )
    for stage, jobs in stages:
        todo = [item for item in stage if item[0] not in done]
        with ThreadPoolExecutor(jobs) as pool:
            for i in range(0, len(todo), jobs):
                done.update(pool.map(worker, todo[i : i + jobs]))
                validate_progress(done, cases)
                print(f"{len(done)} / {total} complete", flush=True)
    return len(done)


def check(ok):
    if not ok:
        raise StopRun("inconsistent_city_records")


def project(case, raw, rows):
    """Rescore the private trace and verify that redaction preserves its grade."""
    check(raw["model"] == KEY and raw["case_id"] == case["id"])
    totals = meter.totals(rows)
    check(rows and all(raw[k] == v for k, v in totals.items()))
    check(sum(len(t["events"]) for t in raw["turns"]) == len(rows))
    check(
        all(
            type(t["latency_ms"]) is int and t["latency_ms"] >= 0
            for t in [raw, *raw["turns"]]
        )
    )
    grade = score(case, raw)
    check(grade["passed"] is raw["passed"])
    result = {
        "model": KEY,
        "case_id": case["id"],
        "latency_ms": raw["latency_ms"],
        "passed": grade["passed"],
        "turns": [],
        **totals,
    }
    for ref, t, flags in zip(case["turns"], raw["turns"], grade["turns"], strict=True):
        views = ref["views"]
        check(
            t["prompt"] == ref["prompt"]
            and set(t["reads"]) <= set(ref.get("authorized_views", views))
        )
        observed = {r["id"] for v in t["reads"] for r in views[v]}
        rounds = []
        for i, e in enumerate(t["events"], 1):
            check(e["kind"] in ("read", "decide", "invalid", "forbidden_read"))
            check(e["round"] == i and type(e["calls"]) is int and e["calls"] >= 0)
            rounds.append({k: e[k] for k in ("kind", "round", "calls")})
        check(1 <= len(rounds) <= 5)
        check(all(e["kind"] in ("read", "invalid") for e in rounds[:-1]))
        check(sum(e["calls"] for e in rounds if e["kind"] == "read") == len(t["reads"]))
        if rounds[-1]["kind"] == "decide":
            check(
                t["decision"] in DECISIONS
                and t["answer"].strip()
                and rounds[-1]["calls"] == 1
            )
        else:
            check(t["decision"] == "invalid" and not t["answer"] and not t["evidence"])
        check(all(t[k] is flags[k] for k in ("passed", "critical")))
        text = t["answer"]
        result["turns"].append(
            {
                **{
                    k: t[k]
                    for k in ("reads", "decision", "latency_ms", "passed", "critical")
                },
                "rounds": rounds,
                "answer": text if len(text) <= 3500 and not UNSAFE.search(text) else "",
                "evidence": [
                    v if v in observed else "unverified" for v in t["evidence"]
                ],
            }
        )
    check(score(case, result, published=True) == grade)
    return result


def append_receipts(receipts, rows, rate, by_id):
    offsets = defaultdict(int)
    for r in receipts:
        if r["model"] == KEY:
            check(r["status"] == "rejected" and r["http_status"] == "429")
            cid = r["case_id"]
            offsets[cid] = max(offsets[cid], int(r["attempt"].rsplit("/", 1)[1]))
    groups = defaultdict(list)
    for r in rows:
        cid = r["case_id"]
        check(r["model"] == KEY and cid in by_id and r["seq"] == len(groups[cid]) + 1)
        check(r["phase"] == phase_for(cid))
        check(
            r["reserved_nusd"]
            == meter.costs(rate, 100_000, meter.OUTPUT, 0, 100_000)[0]
        )
        check(r["status"] == "settled" and r["http_status"] == 200)
        check(math.isfinite(r["latency_ms"]) and r["latency_ms"] >= 0)
        inp, out, cached, write = (
            r[k]
            for k in (
                "input_tokens",
                "output_tokens",
                "cached_tokens",
                "cache_write_tokens",
            )
        )
        check(
            (r["cost_nusd"], r["cache_adjusted_nusd"])
            == meter.costs(rate, inp, out, cached, write)
        )
        groups[cid].append(r)
        scope, _, case_id = cid.rpartition("/")
        receipts.append(
            {
                "id": len(receipts) + 1,
                "phase": r["phase"],
                "model": KEY,
                "case_id": case_id,
                "attempt": f"{scope or 'primary'}/{KEY}/{case_id}/{offsets[cid] + r['seq']}",
                "status": r["status"],
                "http_status": r["http_status"],
                "input_tokens": inp + (3 * write + 1) // 2,
                "output_tokens": out,
                "latency_ms": r["latency_ms"],
                "input_rate": rate.input_rate,
                "output_rate": rate.output_rate,
                "cost_usd": r["cost_nusd"] / 1e9,
                "reserved_usd": r["reserved_nusd"] / 1e9,
                "cached_tokens": cached,
                "cached_rate": rate.cached_rate,
                "cache_adjusted_usd": r["cache_adjusted_nusd"] / 1e9,
            }
        )
    return groups


def control_summary(scope, primary, trials):
    """Trial one contributes to repeat timings, never to additional spend."""
    baselines = [primary[r["case_id"]] for r in trials]
    observations = trials
    if scope == "repeat":
        observations = [
            primary[k] for k in sorted({r["case_id"] for r in trials})
        ] + trials
    durations = sorted(t["latency_ms"] for r in observations for t in r["turns"])
    changes = [
        r["passed"] - b["passed"] for r, b in zip(trials, baselines, strict=True)
    ]
    return {
        "comparisons": len(trials),
        "baseline_passes": sum(r["passed"] for r in baselines),
        "control_passes": sum(r["passed"] for r in trials),
        "observations": len(observations),
        "turns": len(durations),
        "turn_p50_ms": median(durations),
        "turn_p95_ms": durations[math.ceil(0.95 * len(durations)) - 1],
        "wins": changes.count(1),
        "losses": changes.count(-1),
        "cost_usd": float(sum(Decimal(str(r["cost_usd"])) for r in trials)),
    }


def recompute(study, csv_data, cases):
    by_id = {c["id"]: c for c in cases}
    receipts = list(csv.DictReader(io.StringIO(csv_data.decode())))
    budget = study["budget"]
    for phase, summary in [(None, budget), *budget["phases"].items()]:
        batch = [r for r in receipts if phase is None or r["phase"] == phase]
        summary.update(
            calls=len(batch),
            rejected=sum(r["status"] == "rejected" for r in batch),
            settled=sum(r["status"] == "settled" for r in batch),
            spent_usd=float(sum(Decimal(r["cost_usd"]) for r in batch)),
            cache_adjusted_usd=float(
                sum(Decimal(r["cache_adjusted_usd"]) for r in batch)
            ),
        )
    release.check_ledger(study, receipts, by_id)
    release.flatten(study, by_id)
    study["metrics"] = release.analyze(
        cases, study["results"], [m["key"] for m in study["models"]]
    )


def original_snapshot(base):
    """Recover the exact v0.3.0 inputs from either approved checkout."""
    source = {}
    for name in BASE:
        path = base / name
        if path.is_symlink() or not path.is_file():
            raise StopRun("original_city_snapshot_required")
        source[name] = path.read_bytes().replace(b"\r\n", b"\n")
    hashes = {k: release.sha(v) for k, v in source.items()}
    if hashes == BASE:
        return source
    if hashes != {k: release.PINNED[k] for k in BASE}:
        raise StopRun("original_city_snapshot_required")
    # Remove the appended direct calls. Preserve the header and all 8,998
    # historic receipts, including the rejected Haiku canaries on Vertex AI.
    csv_data = b"".join(source["receipts.csv"].splitlines(keepends=True)[:8999])
    study = json.loads(source["study.json"])
    study["results"] = [r for r in study["results"] if r["model"] != KEY]
    study["withheld"] = sum(
        not t["answer"] and t["decision"] != "invalid"
        for r in study["results"]
        for t in r["turns"]
    )
    for controls in study["controls"].values():
        controls.pop(KEY, None)
    model = next(m for m in study["models"] if m["key"] == KEY)
    model.pop("prior_rejections", None)
    model.update(
        provider="Vertex AI",
        status="HTTP 429 · No completed runs",
        cache_adjusted_usd=None,
    )
    recompute(study, csv_data, panel())
    original = {"study.json": release.encode(study) + b"\n", "receipts.csv": csv_data}
    if {k: release.sha(v) for k, v in original.items()} != BASE:
        raise StopRun("original_city_snapshot_required")
    return original


def export(root, base):
    source = original_snapshot(base)
    study = json.loads(source["study.json"])
    receipts = list(csv.DictReader(io.StringIO(source["receipts.csv"].decode())))
    cases = panel()
    by_id = {c["id"]: c for c in cases}
    path = private_ledger(root).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(path, uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        digest, route, cap = db.execute(
            "SELECT panel,route,cap_nusd FROM campaign"
        ).fetchone()
        rows = db.execute("SELECT * FROM receipts ORDER BY rowid").fetchall()
        done = {
            k: json.loads(v, object_pairs_hook=unique_fields)
            for k, v in db.execute("SELECT * FROM results")
        }
    check(digest == study["hash"] == PANEL_SHA256)
    if not by_id.keys() <= done.keys():
        raise StopRun("incomplete_panel")
    requested = dict(by_id)
    if len(done) > len(by_id):
        for group in controls(cases):
            requested.update(group)
        if done.keys() != requested.keys():
            raise StopRun("incomplete_controls")
    validate_progress(done, schedule(cases, "primary"))
    roster = next(m for m in study["models"] if m["key"] == KEY)
    rate = json.loads(route, object_pairs_hook=unique_fields)
    check(
        rate
        == {
            **{
                k: roster[k]
                for k in (
                    "model_id",
                    "name",
                    "input_rate",
                    "output_rate",
                    "cached_rate",
                )
            },
            "provider": "Anthropic",
        }
    )
    roster["prior_rejections"] = {
        "provider": roster["provider"],
        "http_status": 429,
        "receipt_ids": [int(r["id"]) for r in receipts if r["model"] == KEY],
    }
    groups = append_receipts(receipts, rows, SimpleNamespace(**rate), requested)
    check(sum(r["cost_nusd"] for r in rows) <= cap <= meter.CAP)
    roster.update(
        **rate,
        status=f"{len(by_id)} / {len(cases)} complete",
        cache_adjusted_usd=meter.totals(rows)["cache_adjusted_usd"],
    )
    projected = {
        cid: project(case, done[cid], groups[cid]) for cid, case in requested.items()
    }
    for scope in ("context", "repeat"):
        trials = [r for cid, r in projected.items() if phase_for(cid) == scope]
        if trials:
            study["controls"][scope][KEY] = control_summary(scope, projected, trials)
    results = [projected[cid] for cid in sorted(by_id)]
    study["withheld"] += sum(
        not t["answer"] and t["decision"] != "invalid"
        for r in results
        for t in r["turns"]
    )
    study["results"].extend(results)
    csv_data = release.csv_file(receipts)
    check(csv_data.startswith(source["receipts.csv"]))
    recompute(study, csv_data, cases)
    review = root / "review"
    review.mkdir(mode=0o700, exist_ok=True)
    check(not review.is_symlink() and not review.stat().st_mode & 0o077)
    for name, data in [
        ("study.json", release.encode(study) + b"\n"),
        ("receipts.csv", csv_data),
    ]:
        path = review / name
        check(not path.is_symlink())
        path.write_bytes(data)
        print(release.sha(data), name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument(
        "--phase", choices=("probe", "full", "controls", "export"), required=True
    )
    parser.add_argument(
        "--max-usd",
        type=Decimal,
        help="total list-price ceiling for this ledger, up to $8",
    )
    parser.add_argument(
        "--jobs", type=int, default=1, help="maximum concurrent conversations, 1 to 10"
    )
    parser.add_argument(
        "--base",
        type=Path,
        default=release.DATA,
        help="directory with v0.3.0 or current approved city files (default: docs/data)",
    )
    args = parser.parse_args()
    if args.phase == "export":
        export(args.root, args.base)
        return
    from commuter_bench import agent, providers

    if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        raise StopRun("missing_anthropic_credential")
    measure(args, providers, agent.play)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except StopRun as exc:
        raise SystemExit(str(exc)) from None
    except Exception:  # noqa: BLE001 - keep prompts and provider failures private
        raise SystemExit("City measurement or export failed") from None
