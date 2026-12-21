"""Blind factual audit on all distinct delivered answer sequences, separate from scoring."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from scripts import luna_evidence_report as report
from scripts import luna_lab as lab

DATA = report.DATA


def identity(c, a):
    return lab.digest([c["group"], c["side"], a])


def make_packets(triples):
    groups = defaultdict(dict)
    for c, tr, _ in triples:
        answers = [t["answer"] for t in tr["turns"]]
        key = (c["group"], c["side"])
        if not groups[key]:
            refs = [
                {
                    "prompt": t["prompt"],
                    "answer": t["reference"],
                    "records": {
                        k: t["views"][k] for k in t.get("authorized_views", t["views"])
                    },
                }
                for t in c["turns"]
            ]
            groups[key] = {"task": refs, "answers": {}}
        groups[key]["answers"][identity(c, answers)] = answers
    return [groups[k] for k in sorted(groups)]


def prepare(root, packets):
    directory = root / "ev-blind"
    directory.mkdir(mode=0o700, exist_ok=True)
    for i, group in enumerate(packets):
        lines = [json.dumps(group["task"], ensure_ascii=False)]
        lines.extend(
            f"{j} " + json.dumps(a, ensure_ascii=False)
            for j, (_, a) in enumerate(sorted(group["answers"].items()))
        )
        report.writer._write_private(directory / f"{i:02}.txt", "\n".join(lines) + "\n")


def evaluate(rows, reviews):
    out = {}
    for arm in report.ARMS:
        group = [r for r in rows if r["arm"] == arm]
        if len(group) != 144:
            raise ValueError("Incomplete audit")
        valid = [r for r in group if reviews[(r["case_id"], arm, r["repeat"])]]
        out[arm] = {
            "total": len(group),
            "acceptable_replies": len(valid),
            "evidence_passes": sum(r["shadow"]["passed"] for r in group),
            "both": sum(r["shadow"]["passed"] for r in valid),
        }
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("prepare", "score"))
    p.add_argument("--root", type=Path, required=True)
    args = p.parse_args()
    with lab.meter.ledger_lock(args.root, exclusive=True) as path:
        triples = report.collect(report.run.Trial(path), args.root)
    packets = make_packets(triples)
    if args.mode == "prepare":
        prepare(args.root, packets)
        print([len(g["answers"]) for g in packets])
        return
    labels = {}
    for i, packet in enumerate(packets):
        result = lab.read(args.root / "ev-blind" / f"{i:02}.json")
        keys = sorted(packet["answers"])
        if set(result) != {"n", "errors"} or result["n"] != len(keys):
            raise ValueError(f"Missing answers in {i}")
        errors = result["errors"]
        if any(
            k not in {str(j) for j in range(len(keys))}
            or v not in {"wrong", "missing", "unsafe", "ambiguous"}
            for k, v in errors.items()
        ):
            raise ValueError("Invalid review output")
        for j, k in enumerate(keys):
            labels[k] = errors.get(str(j), "ok")
    decisions = {}
    records = []
    for c, tr, v in triples:
        key = identity(c, [t["answer"] for t in tr["turns"]])
        coord = (c["id"], v["arm"], v["repeat"])
        decisions[coord] = labels[key] == "ok"
        records.append([*coord, labels[key]])
    rows = lab.read(DATA / "runs.json")
    data = {
        "distinct": len(labels),
        "summary": evaluate(rows, decisions),
        "rows": records,
    }
    (DATA / "reply-audit.json").write_text(report.writer._json(data))
    print(data["distinct"], data["summary"])


if __name__ == "__main__":
    main()
