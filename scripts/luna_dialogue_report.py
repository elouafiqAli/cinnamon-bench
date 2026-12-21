"""Reconcile the private dialogue ledger, then publish answer-free measures and a local reader."""

import argparse
import json
import os
from pathlib import Path

from scripts import luna_dialogue as d
from scripts import luna_dialogue_account as bill
from scripts import luna_dialogue_alignment as alignment
from scripts import luna_dialogue_debrief as debrief
from scripts import luna_dialogue_diagnosis as diagnosis
from scripts import luna_dialogue_replay as replay
from scripts import luna_dialogue_review as review
from scripts import luna_dialogue_run as run
from scripts import luna_dialogue_stats as stats
from scripts import luna_effort_export as export
from scripts import luna_effort_report as report
from scripts import luna_lab as lab

NAMES = {
    "B": "Astra original",
    "H": "Astra + checks",
    "K": "Astra + checks, full history",
    "D": "Intent first",
    "S": "Evidence first",
    "M": "MIPROv2 from D",
    "E": "GEPA from S",
    "C": "Revised, short history",
    "R": "Revised, full history",
    "N": "MIPROv2 from R",
    "G": "GEPA from R",
}


def choices(study, root):
    arms = run.policies(root)
    d.require(
        list(arms) == list(NAMES)
        and lab.read(root / "contract.json") == run.contract(),
        "Experiment drift",
    )
    for phase, key in run.GATES.items():
        d.require(
            lab.read(root / f"{phase}-gate.json")
            == {"digest": run.committed(d.DATA / f"{key}-gate.md")},
            "Changed gate",
        )
    d.require(
        lab.read(root / "revision-lock.json")
        == {"digest": run.committed(d.DATA / "revision.json")},
        "Changed revision",
    )
    with study.db() as db:
        stored = {
            (m, cid): json.loads(t)
            for m, cid, t in db.execute(
                "SELECT model,case_id,trace FROM experiments WHERE phase='dlgSelect'"
            )
        }

    class Saved:
        path = study.path

        def episode(self, phase, arm, case, policy, cid):
            return stored.pop((f"lab-{phase}-{arm}", cid))

    table = run.run_grid(Saved(), "dlgSelect", d.load("select"), arms, 1, 1)
    winner = run.choose(table, arms)
    d.require(
        not stored
        and lab.read(root / "chosen.json")
        == {"winner": winner, "policy": arms[winner].config()},
        "Changed selection",
    )
    return arms, winner, table


def study_panel(study, root, arms):
    cases = d.load("fresh")
    d.require(
        lab.read(root / "dlgEval.json")
        == {
            "order": list(arms),
            "data": lab.digest(cases),
            "repeats": 2,
            "policies": {k: p.config() for k, p in arms.items()},
        },
        "Evaluation drift",
    )
    with study.db() as db:
        raw = {
            (m, cid): t
            for m, cid, t in db.execute(
                "SELECT model,case_id,trace FROM experiments WHERE phase='dlgEval'"
            )
        }
    by_key = {}
    for c, k, r in lab.schedule(cases, arms, 2):
        model, cid = f"lab-dlgEval-{k}", f"{c['id']}-{r}"
        by_key[c["id"], k, r] = (
            model,
            cid,
            json.loads(raw.pop((model, cid)), object_pairs_hook=d.cases.unique_fields),
        )
    d.require(not raw, "Unexpected evaluation")
    return cases, by_key


def public(row):
    keep = [
        "tag",
        "expected",
        "decision",
        "passed",
        "critical",
        "review",
        "issues",
        "native",
        "inline",
        "recovered",
        "regressed",
    ]
    return {
        **{
            k: row[k]
            for k in [
                "case_id",
                "arm",
                "repeat",
                "family",
                "elapsed_ms",
                "cost_nano",
                "calls",
            ]
        },
        "steps": [{k: t[k] for k in keep} for t in row["steps"]],
    }


def summary(k, result):
    r = result["report"]
    first = r["validation"][0]
    best = r["validation"][r["best"]]
    delta = []
    if best["instruction_changed"]:
        delta.append("instructions")
    if best["example_changed"]:
        delta.append("example")
    action = "Changed " + " and ".join(delta) if delta else "Kept starting policy"
    matched = alignment.audit(r)["same_text"]
    repeat = ""
    if len(matched["indices"]) > 1:
        low, high = matched["range"]
        repeat = (
            f" This exact text ran {len(matched['indices'])} times on validation."
            f" Scores ranged from {low:.2%} to {high:.2%}, averaging {matched['score']:.2%}."
        )
    return {
        "method": f"{k} · {NAMES[k]}",
        "seed": r["seed"],
        "visits": r["visits"],
        "proposals": r["proposals"],
        "start_score": first["score"],
        "best_score": best["score"],
        "changed": bool(delta),
        "description": f"{action}. Complete passes {first['passed']} → {best['passed']} of 6. Critical conversations {first['critical']} → {best['critical']} of 6 on validation."
        + repeat,
    }


def gate(metrics, winner):
    a, b = (metrics["arms"][key] for key in (winner, "H"))
    ci = metrics["comparisons"][f"{winner}_vs_H"]["pass_rate"]["ci95"]
    checks = {
        "higher_full_pass": a["passed"] > b["passed"],
        "positive_lower_bound": bool(ci and ci[0] > 0),
        "fewer_critical": a["critical"] < b["critical"],
        "no_lost_quality": a["turns_passed_and_ok"] >= b["turns_passed_and_ok"],
        "no_lost_clarification": a["clarification"]["recall"]
        >= b["clarification"]["recall"],
    }
    return {
        "challenger": winner,
        "baseline": "H",
        "checks": checks,
        "clear_win": all(checks.values()),
    }


def compile_report(root, directory, html, *, prepare=False):
    from scripts import luna_dialogue_project as project

    with lab.meter.ledger_lock(root, exclusive=True) as path:
        study = run.Study(path)
        arms, winner, table = choices(study, root)
        cases, by_key = study_panel(study, root, arms)
        packets = review.packets(cases, arms, lambda c, k, r: by_key[c["id"], k, r][2])
        labels = review.collect(root, packets, prepare=prepare)
        if prepare:
            print("Prepared six masked packets")
            return
        labels, agreement = labels
        private = []
        with study.db() as db:
            for c, k, r in lab.schedule(cases, arms, 2):
                key = c["id"], k, r
                model, cid, trace = by_key[key]
                fees = lab.meter.meter.receipts(db, model, cid)
                private.append(
                    project.project(c, trace, fees, k, r, arms[k], labels[key])
                )
        rows = [public(p) for p in private]
        costs = bill.account(study, rows)
        audit = {k: replay.verify(study, root, k) for k in run.SETTINGS}
        searches = {k: lab.read(root / f"{k}.json") for k in run.SETTINGS}
        training = [summary(k, v) for k, v in searches.items()]
        selected = {"winner": winner, "selection": table}
        metrics = stats.analyze(rows, list(arms))
        outcome = gate(metrics, winner)
        record = {
            "contract": run.contract(),
            "audit": audit,
            "alignment": {k: alignment.audit(v["report"]) for k, v in searches.items()},
            "agreement": agreement,
            "debrief": debrief.analyze(cases, private),
            "diagnosis": diagnosis.analyze(rows),
            "training": training,
            "selected": selected,
            "policies": {k: p.config() for k, p in arms.items()},
            "runs": rows,
            "metrics": metrics,
            "accounting": costs,
            "outcome": outcome,
            **{f"search-{k}": v for k, v in searches.items()},
        }
        reader = export.build_html(
            (d.DATA / "reader.html").read_text(),
            cases,
            private,
            {
                "names": NAMES,
                "policies": {k: p.system() for k, p in arms.items()},
                "winner": winner,
                "metrics": metrics,
                "training": training,
                "accounting": costs,
                "agreement": agreement,
                "outcome": outcome,
            },
        )
        directory.mkdir(exist_ok=True)
        for name, v in record.items():
            value = export._screen(report._json(v))
            target = directory / f"{name}.json"
            if target.exists():
                d.require(target.read_text() == value, "Different saved report")
            else:
                with target.open("x") as f:
                    f.write(value)
        report._write_private(html, reader)
        print(outcome)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["prepare", "report"])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--directory", type=Path, default=d.DATA)
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    d.require(
        args.html or args.stage == "prepare",
        "Specify an HTML output outside the repository",
    )
    compile_report(
        args.root, args.directory, args.html, prepare=args.stage == "prepare"
    )


if __name__ == "__main__":
    os.umask(0o077)
    main()
