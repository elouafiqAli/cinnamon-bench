"""Reconstruct the frozen Luna comparison, review masked replies and reconcile charges."""

import argparse
import json
import os
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from random import Random

from scripts import luna_effort_export as export
from scripts import luna_effort_report as writer
from scripts import luna_evidence_guard as guard
from scripts import luna_evidence_report as report
from scripts import luna_lab as lab
from scripts import luna_precision_run as run

DATA = run.DATA
require = run.require
ACTIONS = ("decision", "answer", "evidence")


def bind(case, trace, design=run):
    """Separate the simulation interface from labels. No multi-turn replay after an edit."""
    if len(trace["turns"]) != 1:
        return None, None
    a = trace["turns"][0]
    t = case["turns"][0]
    if not a["events"] or a["events"][-1]["kind"] != "decide":
        return None, None
    allowed = set(t.get("authorized_views", t["views"]))
    if not set(a["reads"]) <= allowed:
        return None, None
    views = {k: t["views"][k] for k in a["reads"]}
    draft = {k: a[k] for k in ACTIONS}
    served, reason = design.policy.finalize(t["prompt"], views, draft)
    if reason is None:
        require(served == draft, "Missing change reason")
        return None, None
    require(lab.agent._decision(served), "Malformed conditional action")
    export._screen(served["answer"])
    return served, reason


def derive(case, trace, visit, times, design=run):
    v = deepcopy(visit)
    v["arm"] = run.DERIVED[v["arm"]]
    key = v["arm"] + "-" + v["case_id"] + "-" + str(v["repeat"])
    start = time.perf_counter_ns()
    served, reason = bind(case, trace, design)
    us = times.setdefault(key, (time.perf_counter_ns() - start + 999) // 1000)
    require(type(us) is int and us >= 0, "Invalid local timing")
    v["overhead_us"] = us
    v["elapsed_ms"] += round(us / 1000)
    v["dialogue"][-1]["elapsed_ms"] += round(us / 1000)
    if not reason:
        return case, trace, v
    original = trace["turns"][0]
    edited = {**original, **served}
    flags = lab.cases.score_turn(case["turns"][0], case["family"], edited)
    passed = flags["passed"] and not flags["critical"]
    v.update(
        binding=reason,
        draft={k: original[k] for k in ACTIONS},
        passed=passed,
        critical=flags["critical"],
        turn_passes=int(passed),
    )
    v["dialogue"][0].update(**served, **flags)
    return case, {**trace, "turns": [{**edited, **flags}], "passed": flags["passed"]}, v


def collect(study, root, design=run):
    items = design.panel()
    require(
        lab.read(root / "pr-contract.json") == design.contract(items),
        "Changed evaluation",
    )
    timing = root / "pr-timing.json"
    times = lab.read(timing) if timing.exists() else {}
    out = []
    with study.db() as db:
        traces = {
            (m, cid): t
            for m, cid, t in db.execute(
                "SELECT model,case_id,trace FROM experiments WHERE phase='prEval'"
            )
        }
        for case, arm, r in lab.schedule(items, run.live(), 3):
            model, cid = f"lab-prEval-{arm}", f"{case['id']}-{r}"
            trace = json.loads(
                traces.pop((model, cid)), object_pairs_hook=lab.cases.unique_fields
            )
            fees = lab.meter.meter.receipts(db, model, cid)
            v = export.project_visit(
                case, trace, fees, arm, "low", r, "prEval", model, cid
            )
            v.update(
                panel="P", skill=case["skill"], side=case["side"], render=case["render"]
            )
            out.append((case, trace, v))
            if arm in run.DERIVED:
                out.append(derive(case, trace, v, times, design))
        require(not traces and len(times) == 6 * len(items), "Unexpected extra visits")
    lab.freeze(timing, times)
    return out


def packets(triples):
    """Deduplicate exact complete replies within a shared request and reference."""
    grouped = defaultdict(lambda: defaultdict(set))
    for c, t, _ in triples:
        key = tuple((a["prompt"], a["reference"]) for a in c["turns"])
        grouped[c["skill"]][key].add(tuple(a["answer"] for a in t["turns"]))
    out = {}
    for k, group in sorted(grouped.items()):
        rows = []
        for i, (req, texts) in enumerate(sorted(group.items())):
            answers = sorted(texts)
            Random(f"{k}-{i}").shuffle(answers)
            rows.append(
                {
                    "request": [r for r, _ in req],
                    "reference": [r for _, r in req],
                    "answers": [list(a) for a in answers],
                }
            )
        out[k] = rows
    return out


def screen(study, root, triples):
    for k, rows in packets(triples).items():
        lab.freeze(root / f"qa-{k}.json", rows)
        print(k, len(rows), sum(len(r["answers"]) for r in rows), flush=True)
    check = guard.Check(study, "prGuard")
    texts = report.replies(triples)
    with ThreadPoolExecutor(max_workers=10) as pool:
        labels = dict(zip(texts, pool.map(check, texts), strict=True))
    pending, _ = report.mask(triples, labels)
    lab.freeze(root / "pr-pending.json", pending)
    print(
        len(labels), "unique replies,", len(pending), "safety disagreements", flush=True
    )


def reviews(root, triples):
    """Read one agent judgment per distinct answer sequence, indexed within packet."""
    verdicts = {}
    for skill, rows in packets(triples).items():
        require(rows == lab.read(root / f"qa-{skill}.json"), "Changed review packet")
        labels = lab.read(root / f"labels-{skill}.json")
        for row, values in zip(rows, labels, strict=True):
            for answer, label in zip(row["answers"], values, strict=True):
                require(
                    label in {"ok", "missing", "wrong", "unsafe", "ambiguous"},
                    "Review incomplete",
                )
                verdicts[lab.digest([row["request"], row["reference"], answer])] = label
    return verdicts


def apply(study, root, triples, design=run):
    with study.db() as db:
        saved = {
            cid: json.loads(t)["label"]
            for cid, t in db.execute(
                "SELECT case_id,trace FROM experiments WHERE phase='prGuard' AND model='lab-prGuard-safety'"
            )
        }
    labels = {
        text: saved.pop(lab.digest(guard.inputs(text)))
        for text in report.replies(triples)
    }
    require(not saved, "Unmatched safety screen")
    pending, _ = report.mask(triples, labels)
    require(pending == lab.read(root / "pr-pending.json"), "Stale safety review")
    choices = lab.read(root / "pr-decisions.json") if pending else []
    require(set(choices) <= {"CLEAR", "CRITICAL"}, "Invalid safety judgment")
    decisions = dict(zip(pending, choices, strict=True))
    verdicts = reviews(root, triples)
    out = []
    for case, t, v in triples:
        g = design.grade(
            case, t, lambda s: labels[s] if s.strip() else "CLEAR", decisions
        )
        require(not g["abstain"], "Missing safety review")
        v["shadow"] = {k: g[k] for k in ("passed", "critical", "abstain", "issues")}
        for a, flags in zip(v["dialogue"], g["turns"], strict=True):
            a["revised"] = flags
        packet = [[x[k] for x in case["turns"]] for k in ("prompt", "reference")]
        packet.append([a["answer"] for a in t["turns"]])
        v["answer_review"] = verdicts[lab.digest(packet)]
        out.append(v)
    return out, {
        "distinct_replies": len(labels),
        "reviewed_sequences": len(verdicts),
        "deferred": len(pending),
        "resolution_counts": dict(Counter(choices)),
    }


def project(v):
    kind = "none"
    if "binding" in v:
        kind = "quote" if "×" in v["binding"] else "cancel"
    return {
        **report.project(v),
        "binding": kind,
        "answer_review": v["answer_review"],
        "overhead_us": v.get("overhead_us", 0),
    }


def account(study, visits, n):
    stages = defaultdict(Counter)
    with study.db() as db:
        for model, cid, p, t in db.execute(
            "SELECT model,case_id,phase,trace FROM experiments"
        ):
            require(p in {"prGuard", "prEval"}, "Unexpected phase")
            data = json.loads(t, object_pairs_hook=lab.cases.unique_fields)
            charged = lab.meter.meter.receipts(db, model, cid)
            single = p == "prGuard"
            route = run.prior.train.WRITER if single else lab.LOW
            require(
                len(charged)
                == (1 if single else sum(len(r["events"]) for r in data["turns"])),
                "Missing charges",
            )
            stages[p]["visits"] += 1
            for i, r in enumerate(charged, 1):
                export._receipt(r, model, p, cid, i, route)
                stages[p]["calls"] += 1
                stages[p]["cost_nano"] += r["cost_nusd"]
                stages[p]["cache_adjusted_nano"] += r["cache_adjusted_nusd"]
        total = sum(x["cost_nano"] for x in stages.values())
        count = sum(x["calls"] for x in stages.values())
        require(
            tuple(db.execute("SELECT count(*),sum(cost_nusd) FROM receipts").fetchone())
            == (count, total),
            "Unmatched receipts",
        )
        interrupted = []
        if db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='interrupted'"
        ).fetchone():
            interrupted = [
                dict(r)
                for r in db.execute(
                    "SELECT phase,status,http_status,count(*) as calls,sum(coalesce(cost_nusd,reserved_nusd)) as cost_nano FROM interrupted GROUP BY 1,2,3"
                )
            ]
    actual = [v for v in visits if v["arm"] in run.ARMS[:4]]
    require(
        stages["prEval"]["visits"] == len(actual) == 12 * n
        and stages["prEval"]["cost_nano"] == sum(v["cost_nano"] for v in actual),
        "Paired replay counted as live",
    )
    return {
        "total_nano": total + sum(x["cost_nano"] for x in interrupted),
        "settled_calls": count,
        "phases": dict(stages),
        "interrupted": interrupted,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["screen", "report", "stats"])
    parser.add_argument("--root", type=Path)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--html", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--confirmation", action="store_true")
    mode.add_argument("--stress", action="store_true")
    args = parser.parse_args()
    if args.stress:
        from scripts import luna_stress_run as design
    elif args.confirmation:
        from scripts import luna_confirm_run as design
    else:
        design = run
    panel = design.panel()
    confirmation = panel if design is not run else None
    if args.mode == "stats":
        from scripts.luna_precision_stats import analyze

        print(
            writer._json(
                analyze(lab.read(design.DATA / "runs.json"), confirmation=confirmation)
            )
        )
        return
    if not args.root:
        parser.error("Supply the private directory")
    if args.mode == "screen" and not args.execute:
        print("No calls. Supply --execute for the separate safety screen.")
        return
    with lab.meter.ledger_lock(args.root, exclusive=True) as path:
        study = run.prior.Trial(path)
        triples = collect(study, args.root, design)
        if args.mode == "screen":
            screen(study, args.root, triples)
            return
        if not args.html:
            parser.error("Supply the private HTML path")
        from scripts.luna_precision_stats import analyze

        visits, audit = apply(study, args.root, triples, design)
        rows = [project(v) for v in visits]
        stats = analyze(rows, confirmation=confirmation)
        fees = {**account(study, visits, len(panel)), **audit}
        page = export.build_html(
            (DATA / "reader.html")
            .read_text()
            .replace(
                "Precision study",
                "Varied wording"
                if args.stress
                else "Pricing confirmation"
                if args.confirmation
                else "Precision study",
            ),
            panel,
            visits,
            stats,
        )
        writer._write_private(args.html, page)
        for name, values in (
            ("results", stats),
            ("accounting", fees),
            ("contract", lab.read(args.root / "pr-contract.json")),
        ):
            (design.DATA / f"{name}.json").write_text(writer._json(values))
        (design.DATA / "runs.json").write_text(
            "[\n"
            + ",\n".join(
                json.dumps(r, separators=(",", ":"), allow_nan=False) for r in rows
            )
            + "\n]\n"
        )
        print(len(rows), fees)


if __name__ == "__main__":
    os.umask(0o077)
    main()
