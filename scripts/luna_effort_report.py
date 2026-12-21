"""Reconcile both Luna studies offline and build private conversation readers."""

import argparse
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

from cinnamon_bench.cases import unique_fields
from scripts import luna_effort as primary
from scripts import luna_effort_export as export
from scripts import luna_effort_stats
from scripts import run_experiment as meter

# Keep all model-generated fields, traces and provider details out of public files.
PUBLIC = (
    "case_id",
    "group",
    "arm",
    "effort",
    "repeat",
    "passed",
    "critical",
    "turns",
    "turn_passes",
    "cost_nano",
    "calls",
    "elapsed_ms",
    "input_tokens",
    "output_tokens",
    "cached_tokens",
    "audits",
    "empty_checks",
)


def project(row):
    result = {key: row[key] for key in PUBLIC}
    if "checker" in row:
        result["checker"] = row["checker"]
    for field in ("decision_correct", "evidence_grounded", "required_reads"):
        result[field + "_misses"] = sum(not turn[field] for turn in row["dialogue"])
    result["checks_at_limit"] = sum(
        turn.get("audit_at_limit", False) for turn in row["dialogue"]
    )
    return result


def _ledger_totals(db, phase, rows):
    calls, cost, adjusted, at_limit = db.execute(
        """SELECT count(*),sum(cost_nusd),sum(cache_adjusted_nusd),sum(output_tokens=?)
           FROM receipts WHERE phase=?""",
        (primary.experiment.ROUTES["luna-low"].limit, phase),
    ).fetchone()
    if calls != sum(r["calls"] for r in rows) or cost != sum(
        r["cost_nano"] for r in rows
    ):
        raise ValueError("Unmatched receipt or cost")
    interrupted = []
    if db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='interrupted'"
    ).fetchone():
        for status, code, count, amount in db.execute(
            """SELECT status,http_status,count(*),sum(coalesce(cost_nusd,reserved_nusd))
               FROM interrupted WHERE phase=? GROUP BY 1,2 ORDER BY 1,2""",
            (phase,),
        ):
            interrupted.append(
                {
                    "status": status,
                    "http": code,
                    "count": count,
                    "cost_or_reserved_nano": amount,
                }
            )
    return {
        "calls": calls,
        "cost_nano": cost,
        "cache_adjusted_nano": adjusted,
        "output_at_limit": at_limit,
        "interrupted": interrupted,
        "checks_at_limit": sum(r["checks_at_limit"] for r in rows),
        "empty_checks": sum(r["empty_checks"] for r in rows),
        "audits": sum(r["audits"] for r in rows),
    }


def collect(db, runner):
    phase = runner.PHASE
    traces = {
        (model, cid): raw
        for model, cid, raw in db.execute(
            "SELECT model,case_id,trace FROM experiments WHERE phase=?", (phase,)
        )
    }
    runs = []
    for case, arm, effort, *checker, repeat in runner.schedule():
        model = runner.name(arm, effort, *checker)
        cid = f"{case['id']}-{repeat}"
        raw = traces.pop((model, cid), None)
        if raw is None:
            raise ValueError(f"Incomplete study at {model} {cid}")
        trace = json.loads(raw, object_pairs_hook=unique_fields)
        receipts = meter.meter.receipts(db, model, cid)
        kwargs = {"checker": checker[0]} if checker else {}
        runs.append(
            export.export_case(case, trace, receipts, arm, effort, repeat, **kwargs)
        )
    if traces:
        raise ValueError("Unexpected extra trial")
    rows = [project(r) for r in runs]
    return runs, rows, _ledger_totals(db, phase, rows)


def snapshot(root, runner):
    with meter.ledger_lock(root, exclusive=True) as path:
        contract = runner.contract()
        lock = root / f"luna-{runner.PHASE}-contract.json"
        if json.loads(lock.read_bytes(), object_pairs_hook=unique_fields) != contract:
            raise ValueError("Study contract changed")
        with closing(
            sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            return contract, *collect(db, runner)


def _write_private(path, text):
    if path.is_symlink() or path.resolve().is_relative_to(meter.meter.REPO):
        raise ValueError("Keep the private reader outside the repository")
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as tmp:
        tmp.write(text)
    os.replace(tmp.name, path)


def _json(obj):
    return json.dumps(obj, allow_nan=False, indent=2) + "\n"


def generate(root, directory, *, public=None, both=False):
    studies = [(primary, luna_effort_stats)]
    if both:
        from scripts import luna_stages, luna_stages_stats

        studies.append((luna_stages, luna_stages_stats))
    template = (primary.DATA / "reader.html").read_text()
    for runner, analysis in studies:
        contract, runs, rows, totals = snapshot(root, runner)
        stats = analysis.analyze(rows)
        stage = runner.PHASE == "stages"
        embedded = dict(stats, stages=stage, has_stages=both, accounting=totals)
        html = export.build_html(template, runner.panel(), runs, embedded)
        _write_private(directory / f"luna-{runner.PHASE}.html", html)
        if public:
            folder = public / "stages" if stage else public
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "protocol.json").write_text(_json(contract))
            (folder / "accounting.json").write_text(_json(totals))
            (folder / "stats.json").write_text(_json(stats))
            lines = [
                json.dumps(r, allow_nan=False, separators=(",", ":")) for r in rows
            ]
            (folder / "runs.json").write_text("[\n" + ",\n".join(lines) + "\n]\n")
        print(runner.PHASE, len(rows), totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", required=True, type=Path, help="Private ledger directory"
    )
    parser.add_argument(
        "--directory",
        required=True,
        type=Path,
        help="Private HTML destination directory",
    )
    parser.add_argument(
        "--public", type=Path, help="Also write answer-free JSON to this directory"
    )
    parser.add_argument(
        "--both", action="store_true", help="Include the actor/verifier experiment"
    )
    args = parser.parse_args()
    generate(args.root, args.directory, public=args.public, both=args.both)


if __name__ == "__main__":
    main()
