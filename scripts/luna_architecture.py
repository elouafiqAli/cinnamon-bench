"""Build the offline NOOA architecture comparison. No provider access or model calls."""

import argparse
import hashlib
import os
from contextlib import nullcontext
from pathlib import Path

from scripts import luna_architecture_runtime as runtime
from scripts import luna_architecture_training as training
from scripts import luna_dialogue as d
from scripts import luna_dialogue_project as project
from scripts import luna_dialogue_report as report
from scripts import luna_dialogue_run as run
from scripts import luna_effort_export as export
from scripts import luna_effort_report as output
from scripts import luna_lab as lab

ASSETS = d.DATA / "architecture"
ORDER = tuple(report.NAMES)
FIELDS = ("behavior", "checks", "full_history", "astra")
FILES = (
    "index.html",
    "reader.css",
    "main.js",
    "architecture.js",
    "prompts.js",
    "tools.js",
    "training.js",
    "replay.js",
    "results.js",
)


def read(name):
    return lab.read(d.DATA / f"{name}.json")


def policies(saved):
    d.require(set(saved) == set(ORDER), "Invalid arm list")
    result = {}
    for key in ORDER:
        row = saved[key]
        p = d.Policy(**{k: row[k] for k in FIELDS})
        d.require(p.config() == row and p.checks == (key != "B"), "Configuration drift")
        result[key] = p
    return result


def sections(p):
    """Each component is an exact substring, separators included."""
    if p.astra:
        pieces = {"company": d.experiment.RULES + "\n" + d.experiment.CITY}
        if p.checks:
            pieces["label"] = "\n"
            pieces["protocol"] = d.live.PROTOCOL
    else:
        from scripts.luna_dialogue_search import DEMO

        behavior, marker, example = p.behavior.partition(DEMO)
        pieces = {
            "contract": d.CONTRACT.removesuffix(d.live.PROTOCOL),
            "protocol": d.live.PROTOCOL,
            "label": "\n\nCompany instructions\n",
            "company": behavior,
        }
        if marker:
            pieces["example"] = marker + example
    d.require("".join(pieces.values()) == p.system(), "Invalid prompt segmentation")
    return pieces


def private_runs(root, study, arms, rows):
    actual, winner, table = report.choices(study, root)
    d.require(
        arms == actual and {"winner": winner, "selection": table} == read("selected"),
        "Changed candidates",
    )
    cases, records = report.study_panel(study, root, arms)
    by_id = {c["id"]: c for c in cases}
    complete = []
    with study.db() as db:
        for public in rows:
            k, r, cid = (public[s] for s in ("arm", "repeat", "case_id"))
            c = by_id[cid]
            model, case_id, trace = records.pop((cid, k, r))
            fees = lab.meter.meter.receipts(db, model, case_id)
            labels = [s["review"] for s in public["steps"]]
            row = project.project(c, trace, fees, k, r, arms[k], labels)
            d.require(report.public(row) == public, "Changed trace or review")
            for step, raw in zip(row["steps"], trace["turns"], strict=True):
                step["events"] = [
                    {
                        name: e[name]
                        for name in ("kind", "round", "views", "calls", "repair")
                        if name in e
                    }
                    for e in raw["events"]
                ]
            for step, ctx in zip(
                row["steps"], runtime.reconstruct(c, row, arms[k]), strict=True
            ):
                step["context"] = ctx
            complete.append(row)
    d.require(not records, "Incomplete evaluation")
    return complete


def snapshot(root=None):
    arms = policies(read("policies"))
    cases = d.load("fresh")
    notes = read("architecture-notes")
    d.require(set(notes) == set(arms), "Missing design notes")
    d.require(lab.digest(cases) == read("contract")["data"]["fresh"], "Changed cases")
    rows = read("runs")
    index = {(c["id"], a, r) for c, a, r in lab.schedule(cases, arms, 2)}
    for row in rows:
        index.remove((row["case_id"], row["arm"], row["repeat"]))
    d.require(not index, "Missing conversation")
    private = root is not None
    lock = lab.meter.ledger_lock(root, exclusive=True) if private else nullcontext()
    with lock as path:
        runs = private_runs(root, run.Study(path), arms, rows) if private else rows
        search = training.export(root)
    stats = {
        "private": private,
        "arms": {
            k: {
                **p.config(),
                "parts": sections(p),
                "hash": hashlib.sha256(p.system().encode()).hexdigest(),
                **notes[k],
            }
            for k, p in arms.items()
        },
        "catalog": runtime.catalog(),
        "training": search,
        **{
            name: read(name)
            for name in (
                "metrics",
                "debrief",
                "diagnosis",
                "outcome",
                "selected",
                "agreement",
                "accounting",
            )
        },
    }
    return cases, runs, stats


def template():
    html, css, *scripts = [(ASSETS / f).read_text() for f in FILES]
    d.require(html.count("__STYLE__") == html.count("__JS__") == 1, "Broken template")
    return html.replace("__STYLE__", css).replace(
        "__JS__", "\n".join(scripts) + "\nboot();"
    )


def build(target, root=None):
    if root is not None:
        d.require(
            not target.resolve().is_relative_to(root.resolve()),
            "Keep exports separate from the ledger",
        )
    d.require(target.suffix.lower() == ".html", "Choose an HTML file")
    data = snapshot(root)
    html = export.build_html(template(), *data)
    output._write_private(target, html)
    print(f"Wrote {len(data[1])} conversations across {len(ORDER)} setups to {target}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--root",
        type=Path,
        help="Optional private study directory for replay and writer prompts",
    )
    p.add_argument(
        "--html", type=Path, required=True, help="Output location outside the checkout"
    )
    args = p.parse_args()
    build(args.html, args.root)


if __name__ == "__main__":
    os.umask(0o077)
    main()
