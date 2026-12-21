"""Create two private, masked review packets or match returned labels for adjudication."""

import argparse
import json
import secrets
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

from scripts import luna_lab as lab
from scripts import luna_lab_report as report

LABELS = ("ACCEPT", "REJECT", "CRITICAL", "ABSTAIN")


def masked(case, visit):
    """Project only the request, actual observations, attempted reads and response."""
    turns = []
    for t, a in zip(case["turns"], visit["dialogue"], strict=True):
        views = t["views"]
        allowed = set(t.get("authorized_views", views))
        turns.append(
            {
                "request": t["prompt"],
                "records": {v: views[v] for v in a["reads"] if v in allowed},
                "blocked_lookup": a.get("forbidden_read", False),
                "action": a["decision"],
                "reply": a["answer"],
                "citations": a["evidence"],
            }
        )
    return turns


def packets(cases, visits):
    bank = {c["id"]: c for c in cases}
    groups = {}
    for v in visits:
        turns = masked(bank[v["case_id"]], v)
        groups.setdefault(lab.digest(turns), (turns, []))[1].append(
            [v["case_id"], v["arm"], v["repeat"]]
        )
    sheets = [[], []]
    key = []
    for turns, members in groups.values():
        tokens = [secrets.token_hex(12) for _ in sheets]
        for sheet, token in zip(sheets, tokens, strict=True):
            sheet.append({"token": token, "turns": turns})
        key.append({"tokens": tokens, "members": members})
    for sheet in sheets:
        secrets.SystemRandom().shuffle(sheet)
    return sheets, key


def compare(key, left, right):
    records = []
    for i, responses in enumerate([left, right]):
        tokens = {row["tokens"][i] for row in key}
        if len(tokens) != len(key) or tokens != responses.keys():
            raise ValueError("Wrong reviewer or incomplete responses")
        if any(value not in LABELS for value in responses.values()):
            raise ValueError("Invalid label")
    for row in key:
        a, b = row["tokens"]
        labels = [left[a], right[b]]
        if len(set(labels)) != 1 or "ABSTAIN" in labels:
            records.append({"tokens": [a, b], "labels": labels})
    return {
        "unique": len(key),
        "matrix": dict(
            Counter(
                left[a] + " / " + right[b] for a, b in (row["tokens"] for row in key)
            )
        ),
        "needs_adjudication": records,
    }


def prepare(root, out):
    if out.resolve().is_relative_to(lab.meter.meter.REPO):
        raise ValueError("Review packets must stay private")
    with (
        lab.meter.ledger_lock(root, exclusive=True) as path,
        closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db,
    ):
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        visits = report.collect(root, db, "P")
    if [report.project(v) for v in visits] != [
        r for r in lab.read(lab.DATA / "runs.json") if r["panel"] == "P"
    ]:
        raise ValueError("Review panel does not match the published results")
    sheets, key = packets(lab.data("P"), visits)
    template = (lab.DATA / "review.html").read_text()
    out.mkdir(mode=0o700)
    for i, sheet in enumerate(sheets, 1):
        page = report.export.build_html(template, [], sheet, {"labels": LABELS})
        report.report._write_private(out / f"reviewer-{i}.html", page)
    report.report._write_private(out / "private-key.json", json.dumps(key, indent=2))
    print(len(visits), "visits,", len(key), "distinct dialogues for each reviewer")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="mode", required=True)
    make = cmd.add_parser("prepare")
    make.add_argument("--root", type=Path, required=True)
    make.add_argument("--out", type=Path, required=True)
    match = cmd.add_parser("compare")
    for k in ("key", "left", "right"):
        match.add_argument(k, type=Path)
    args = parser.parse_args()
    if args.mode == "prepare":
        prepare(args.root, args.out)
    else:
        print(
            json.dumps(
                compare(*(lab.read(p) for p in [args.key, args.left, args.right])),
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
