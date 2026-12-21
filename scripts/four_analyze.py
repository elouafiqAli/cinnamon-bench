"""Offline gate preparation and paired reporting. Never dispatch a model request."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from scripts import four_run as study
from scripts.four_report import _absences, summarize
from scripts.four_routes import ROUTES, digest, estimate, matches_route


def observation(root, model, text, c, repeat):
    label = study.key(text, c, repeat)
    rec = study.read(root / model / "episodes" / (label + ".json"))
    if rec["spec"] != digest([study.H, model, text, c, repeat]):
        raise ValueError("Episode drift")
    trace = rec["trace"]
    g = study.scoring.grade(c, trace)
    return label, trace, g


def parents(root, model):
    from scripts.four_replay import verified

    logs, _ = usage(root, model)
    p = study.gate(root, "parents")[model]
    rows = {}
    grades = []
    for arm, text, split in (("H", "", "train"), ("P", p, "train"), ("P", p, "tune")):
        block = {
            c["id"]: verified(root, model, text, c, 1, logs[study.key(text, c, 1)])[1]
            for c in study.cases.load(split)
        }
        rows[arm + "-" + split] = {
            cid: [int(r["passed"]), int(r["critical"]), r["units"]]
            for cid, r in block.items()
        }
        if arm == "P":
            if split == "train":
                grades.extend(
                    sorted(
                        block.values(),
                        key=lambda r: (not r["critical"], r["passed"], r["units"]),
                    )
                )
            else:
                grades.extend(block.values())
    return digest(grades), rows


def usage(root, model):
    logs = defaultdict(list)
    costs = defaultdict(float)
    calls = Counter()
    errors = Counter()
    starts = {}
    for line in (root / model / "usage.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["model"] != ROUTES[model].model:
            raise ValueError("Pinned model changed")
        label = r["run"]
        stage = label.split("-")[0]
        k = (label, r["digest"], r["attempt"], r["time_ns"])
        if r["event"] == "start":
            if k in starts:
                raise ValueError("Duplicate dispatch")
            starts[k] = r
            continue
        if not starts.pop(k, None):
            raise ValueError("Orphan response")
        if r["event"] == "error":
            errors[stage] += 1
            continue
        if r["event"] != "end" or r["usd"] != estimate(ROUTES[model], r["usage"]):
            raise ValueError("Invalid cost")
        if not matches_route(ROUTES[model], r.get("resolved")):
            raise ValueError("Unverified resolved model")
        logs[label].append(r)
        calls[stage] += 1
        costs[stage] += r["usd"]
    if starts:
        raise ValueError("Unfinished requests")
    return logs, {
        "calls": dict(calls),
        "unpriced_attempts": dict(errors),
        "estimated_usd": {k: round(v, 8) for k, v in costs.items()},
    }


def absent(root, model, arms):
    """Allow only reviewed unserved pairs with documented failure on both sides."""
    expected = study.gate(root, "missing").get(model, [])
    _absences(expected)
    if not expected:
        return []
    lines = [
        json.loads(x) for x in (root / model / "usage.jsonl").read_text().splitlines()
    ]
    by_id = {c["id"]: c for c in study.cases.load("fresh")}
    for row in expected:
        for text in arms.values():
            k = study.key(text, by_id[row["case"]], row["repeat"])
            events = [r for r in lines if r["run"] == k]
            if (
                [e["event"] for e in events] != ["start", "error"]
                or events[1].get("status") not in range(400, 600)
                or events[0]["digest"] != events[1]["digest"]
                or events[0]["model"] != ROUTES[model].model
                or (root / model / "episodes" / (k + ".json")).exists()
                or any((root / model / "calls" / k).glob("*.json"))
            ):
                raise ValueError("Unverified missing pair")
    return expected


def panel(root, model, split):
    from scripts.four_replay import verified

    arms = (
        study.eligible(root, model)
        if split == "select"
        else study.finalists(root, model)
    )
    logs, meter = usage(root, model)
    missing = absent(root, model, arms) if split == "fresh" else []
    rows = []
    for arm, text in arms.items():
        for c in study.cases.load(split):
            for repeat in (1, 2):
                if any(c["id"] == k["case"] and repeat == k["repeat"] for k in missing):
                    continue
                entries = logs[study.key(text, c, repeat)]
                tr, g, elapsed = verified(root, model, text, c, repeat, entries)
                permission = "refusal_read" in g["breakdown"]["issues"] or any(
                    e["kind"] == "forbidden_read"
                    for t in tr["turns"]
                    for e in t["events"]
                )
                rows.append(
                    {
                        "model": model,
                        "arm": arm,
                        "case": c["id"],
                        "repeat": repeat,
                        "grade": g,
                        "ms": elapsed,
                        "usd": sum(r["usd"] for r in entries),
                        "calls": len(entries),
                        "permission": permission,
                    }
                )
    report = summarize(rows, missing=missing)
    if split == "select":
        report["choice"] = choose(report["arms"])
    else:
        report["meter"] = meter
    return report


def choose(table):
    def rank(k):
        r = table[k]
        return (-r["critical"], r["complete"], r["units"])

    return max([k for k in ("P", "G", "M") if k in table], key=rank)


def decision(root, stage):
    out = {}
    next_gate = {}
    study.gate(root, "pilot")
    for model in ROUTES:
        if stage == "parent":
            next_gate[model], out[model] = parents(root, model)
        elif stage == "search":
            arms = study.methods(root, model)
            unique = {}
            out[model] = {}
            for k, v in arms.items():
                if digest(v) not in unique.values():
                    unique[k] = digest(v)
                if k in ("G", "M"):
                    r = study.read(
                        root / model / ("gepa.json" if k == "G" else "mipro.json")
                    )
                    out[model][k] = {
                        i: r[i]
                        for i in (
                            "visits",
                            "cache_hits",
                            "selected",
                            "dspy_selected",
                            "outcome",
                            "sequence",
                            "train_visits",
                            "tune_visits",
                        )
                    }
                    out[model][k]["ranks"] = [x["rank"] for x in r["candidates"]]
                    out[model][k]["fallbacks"] = [x["fallback"] for x in r["proposals"]]
                    out[model][k]["digest"] = digest(r)
            next_gate[model] = unique
        else:
            report = panel(root, model, stage)
            out[model] = report
            if stage == "select":
                k = report["choice"]
                next_gate[model] = {
                    "arm": k,
                    "digest": digest(study.eligible(root, model)[k]),
                }
    return {"records": out, "proposed_gate": next_gate}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("stage", choices=("parent", "search", "select", "fresh"))
    opts = parser.parse_args()
    print(json.dumps(decision(opts.root, opts.stage), indent=2))
