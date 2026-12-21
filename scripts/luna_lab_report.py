"""Verify all lab visits and charges, recompute results, and build the offline reader."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from cinnamon_bench.cases import unique_fields
from scripts import luna_effort_export as export
from scripts import luna_effort_report as report
from scripts import luna_lab as lab
from scripts import luna_lab_claims as v1
from scripts import luna_lab_claims_v2 as v2
from scripts import luna_lab_judge as judge
from scripts import luna_lab_pilot as pilot
from scripts import luna_lab_stats as stats
from scripts import luna_lab_train as train


def expected(panel):
    items = lab.data(panel)
    policies = lab.BASE if panel == "J" else pilot.policies()
    contract = (
        lab.contract(panel, items, policies)
        if panel == "J"
        else pilot.contract(items, policies)
    )
    return items, policies, contract


def collect(root, db, panel):
    items, policies, contract = expected(panel)
    if lab.read(root / f"lab-{panel}.json") != contract:
        raise ValueError("Changed evaluation schedule")
    phase = f"eval{panel}"
    traces = {
        (m, c): t
        for m, c, t in db.execute(
            "SELECT model,case_id,trace FROM experiments WHERE phase=?", (phase,)
        )
    }
    rows = []
    for case, arm, r in lab.schedule(items, policies, 3):
        model, cid = f"lab-{phase}-{arm}", f"{case['id']}-{r}"
        raw = traces.pop((model, cid), None)
        if not raw:
            raise ValueError("Missing visit")
        trace = json.loads(raw, object_pairs_hook=unique_fields)
        receipts = lab.meter.meter.receipts(db, model, cid)
        visit = export.project_visit(
            case, trace, receipts, arm, "low", r, phase, model, cid
        )
        visit.update(
            panel=panel,
            skill=case.get("skill", case["family"]),
            side=case.get("side"),
            render=case.get("render"),
            shadow=v2.diagnose(case, trace),
            original_shadow=v1.diagnose(case, trace),
        )
        rows.append(visit)
    if traces:
        raise ValueError("Unexpected extra visit")
    return rows


def project(visit):
    return {
        **report.project(visit),
        **{
            k: visit[k]
            for k in ("panel", "skill", "side", "render", "shadow", "original_shadow")
        },
    }


def account(db, rows):
    summary = {}
    phases = ["evalJ", "proposal", "search", "selection", "evalP"]
    for source in judge.SOURCES:
        phase = "judge" + source
        if db.execute(
            "SELECT 1 FROM receipts WHERE phase=? AND model LIKE 'lab-%'", (phase,)
        ).fetchone():
            phases.append(phase)
    for phase in phases:
        writing = phase == "proposal" or phase.startswith("judge")
        route = train.WRITER if writing else lab.LOW
        grades = {}
        calls = cost = adjusted = visits = 0
        for m, c, raw in db.execute(
            "SELECT model,case_id,trace FROM experiments WHERE phase=? AND model LIKE 'lab-%'",
            (phase,),
        ):
            data = json.loads(raw, object_pairs_hook=unique_fields)
            charges = lab.meter.meter.receipts(db, m, c)
            if len(charges) != (
                1 if writing else sum(len(t["events"]) for t in data["turns"])
            ):
                raise ValueError("Incomplete charges")
            if phase.startswith("judge"):
                grades[m, c] = (data["label"], charges[0]["cost_nusd"])
            visits += 1
            for seq, charge in enumerate(charges, 1):
                export._receipt(charge, m, phase, c, seq, route)
                cost += charge["cost_nusd"]
                adjusted += charge["cache_adjusted_nusd"]
                calls += 1
        count = db.execute(
            "SELECT count(*) FROM receipts WHERE phase=? AND model LIKE 'lab-%'",
            (phase,),
        ).fetchone()[0]
        if calls != count or not visits:
            raise ValueError("Orphan charge or missing stage")
        if phase.startswith("eval"):
            subset = [r for r in rows if r["panel"] == phase[-1]]
            if len(subset) != visits or sum(r["cost_nano"] for r in subset) != cost:
                raise ValueError("Report fee mismatch")
        if phase.startswith("judge"):
            artifact = lab.read(lab.DATA / (phase + ".json"))
            expected_grades = {
                (f"lab-{phase}-{kind}", f"{r['case_id']}-{r['turn']}"): (
                    r[kind],
                    r[kind + "_cost_nano"],
                )
                for r in artifact["rows"]
                for kind in ("reference", "records")
            }
            if (
                grades != expected_grades
                or cost != artifact["cost_nano"]
                or visits != len(artifact["rows"]) * 2
            ):
                raise ValueError("Grader calls differ from reported judgments")
        summary[phase] = {
            "visits": visits,
            "calls": calls,
            "cost_nano": cost,
            "cache_adjusted_nano": adjusted,
        }
    selected = lab.read(lab.DATA / "selected.json")
    for field, phase in (("visits", "search"), ("proposals", "proposal")):
        if (
            sum(
                seed[method][field]
                for seed in selected["seeds"]
                for method in ("M", "E")
            )
            != summary[phase]["visits"]
        ):
            raise ValueError("Unexpected optimizer call count")
    if (
        sum(v["n"] for v in selected["selection"].values())
        != summary["selection"]["visits"]
    ):
        raise ValueError("Selection mismatch")
    interrupted = []
    if db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='interrupted'"
    ).fetchone():
        interrupted = [
            dict(row)
            for row in db.execute(
                """SELECT phase,status,http_status,count(*) AS calls,sum(coalesce(cost_nusd,reserved_nusd)) AS cost_or_reserved_nano FROM interrupted WHERE model LIKE 'lab-%' AND phase NOT GLOB 'ev[A-Z]*' GROUP BY 1,2,3 ORDER BY 1,2,3"""
            )
        ]
    total = sum(v["cost_nano"] for v in summary.values()) + sum(
        r["cost_or_reserved_nano"] for r in interrupted
    )
    if total != db.execute(
        "SELECT sum(cost_nusd) FROM receipts WHERE model LIKE 'lab-%' AND phase NOT GLOB 'ev[A-Z]*'"
    ).fetchone()[0] + sum(r["cost_or_reserved_nano"] for r in interrupted):
        raise ValueError("Unaccounted study receipts")
    return {
        "phases": summary,
        "interrupted": interrupted,
        "cost_or_reserved_nano": total,
    }


def sensitivity(visits):
    """Post hoc check. Permit a second complete proof for the closed lane only."""
    cases = {
        c["id"]: c
        for c in lab.data("P")
        if c["group"] == "swim-lane" and c["side"] == 1
    }
    expanded = {}
    for cid, case in cases.items():
        (t,) = case["turns"]
        schedule = [
            x
            for x in t["views"]["availability"]
            if x["resource"] == "lane 5"
            and x["day"] == "Tuesday"
            and x["venue"] == "Otter Pool"
            and x["minutes"] == 20
        ]
        if (
            sorted(x["start"] for x in schedule) != ["07:00", "07:20", "07:40"]
            or [x["id"] for x in schedule if x["openings"] == 0]
            != t["expected"]["evidence"]
        ):
            raise ValueError("Unsupported schedule")
        extra = {**t["expected"], "evidence": [x["id"] for x in schedule]}
        expanded[cid] = {**case, "turns": [{**t, "expected": extra}]}
    totals = {}
    for v in visits:
        if v["panel"] != "P":
            continue
        r = totals.setdefault(
            v["arm"], {"published": 0, "additional": 0, "alternative": 0}
        )
        r["published"] += v["passed"]
        alt = expanded.get(v["case_id"])
        if (
            alt
            and not v["passed"]
            and not v["critical"]
            and not v["dialogue"][0].get("forbidden_read")
        ):
            grade = lab.cases.score(alt, {"turns": v["dialogue"]})
            r["additional"] += grade["passed"] and not grade["turns"][0]["critical"]
        r["alternative"] = r["published"] + r["additional"]
    return {"cases": sorted(expanded), "arms": totals}


def verify_rows(rows):
    manifest = []
    for panel in ("J", "P"):
        items, policies, _ = expected(panel)
        manifest.extend(
            (
                panel,
                c["id"],
                c["group"],
                a,
                r,
                len(c["turns"]),
                c.get("skill", c["family"]),
                c.get("side"),
                c.get("render"),
            )
            for c, a, r in lab.schedule(items, policies, 3)
        )
    fields = (
        "panel",
        "case_id",
        "group",
        "arm",
        "repeat",
        "turns",
        "skill",
        "side",
        "render",
    )
    if [tuple(row[k] for k in fields) for row in rows] != manifest:
        raise ValueError("Published grid differs from contract")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--html", type=Path, required=True)
    parser.add_argument("--public", type=Path)
    args = parser.parse_args()
    with (
        lab.meter.ledger_lock(args.root, exclusive=True) as path,
        closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db,
    ):
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        for src, dst in (
            ("lab-training", "search-protocol"),
            ("lab-selected", "selected"),
        ):
            if lab.read(args.root / (src + ".json")) != lab.read(
                lab.DATA / (dst + ".json")
            ):
                raise ValueError("Changed training records")
        visits = collect(args.root, db, "J") + collect(args.root, db, "P")
        rows = [project(v) for v in visits]
        verify_rows(rows)
        costs = account(db, rows)
    results = stats.analyze(rows)
    proof = sensitivity(visits)
    html = export.build_html(
        (lab.DATA / "reader.html").read_text(),
        lab.data("J") + lab.data("P"),
        visits,
        {**results, "sensitivity": proof},
    )
    report._write_private(args.html, html)
    if args.public:
        args.public.mkdir(exist_ok=True, parents=True)
        for key, value in (
            ("results", results),
            ("accounting", costs),
            ("sensitivity", proof),
            ("protocol", {panel: expected(panel)[2] for panel in "JP"}),
        ):
            (args.public / (key + ".json")).write_text(report._json(value))
        (args.public / "runs.json").write_text(
            "[\n"
            + ",\n".join(
                json.dumps(r, separators=(",", ":"), allow_nan=False) for r in rows
            )
            + "\n]\n"
        )
    print("Reconciled", len(rows), "conversations", costs)


if __name__ == "__main__":
    main()
