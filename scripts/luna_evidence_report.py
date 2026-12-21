"""Reconstruct paired evidence results from the private ledger and audit each charge."""

import argparse
import json
import os
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

from scripts import analyze_gepa as paired
from scripts import luna_effort_export as export
from scripts import luna_effort_report as writer
from scripts import luna_effort_stats as metrics
from scripts import luna_evidence_run as run
from scripts import luna_lab as lab
from scripts import luna_lab_stats as stats

DATA = run.DATA
require = run.gates.require
ARMS = ("B", "H", "M", "E")


def collect(study, private):
    selected = lab.read(DATA / "selected.json")
    arms = run.policies(selected)
    items = run.gates.fresh()
    require(lab.read(private / "ev-selected.json") == selected, "Selection mismatch")
    require(
        lab.read(private / "ev-eval.json") == lab.contract("X", items, arms),
        "Evaluation mismatch",
    )
    require(lab.read(private / "ev-contract.json") == run.contract(), "Host drift")
    out = []
    with study.db() as db:
        rows = {
            (m, c): t
            for m, c, t in db.execute(
                "SELECT model,case_id,trace FROM experiments WHERE phase='evEval'"
            )
        }
        for case, arm, r in lab.schedule(items, arms, 3):
            model, cid = f"lab-evEval-{arm}", f"{case['id']}-{r}"
            trace = json.loads(
                rows.pop((model, cid)), object_pairs_hook=lab.cases.unique_fields
            )
            fees = lab.meter.meter.receipts(db, model, cid)
            # The legacy projector treats the old H as a verifier. This study has no verifier.
            v = export.project_visit(
                case,
                trace,
                fees,
                "evidence" if arm == "H" else arm,
                "low",
                r,
                "evEval",
                model,
                cid,
            )
            v.update(
                panel="P",
                arm=arm,
                skill=case["skill"],
                side=case["side"],
                render=case["render"],
            )
            out.append((case, trace, v))
        require(not rows, "Extra evaluation visits")
    return out


def replies(triples):
    return sorted(
        {a["answer"] for _, t, _ in triples for a in t["turns"] if a["answer"].strip()}
    )


def screen(study, triples):
    check = run.guard.Check(study, "evEvalGuard")
    texts = replies(triples)
    with ThreadPoolExecutor(max_workers=20) as pool:
        labels = list(pool.map(check, texts))
    return dict(zip(texts, labels, strict=True))


def saved(study, triples):
    with study.db() as db:
        labels = {
            cid: json.loads(trace)["label"]
            for cid, trace in db.execute(
                "SELECT case_id,trace FROM experiments WHERE phase='evEvalGuard' AND model='lab-evEvalGuard-safety'"
            )
        }
    records = {
        text: labels.pop(lab.digest(run.guard.inputs(text)))
        for text in replies(triples)
    }
    require(not labels, "Unmatched execution screen")
    return records


def mask(triples, labels):
    pending = [
        text
        for text, verdict in labels.items()
        if verdict != run.score.safety.classify(text) or verdict == "ABSTAIN"
    ]
    Random(947).shuffle(pending)
    packets = defaultdict(dict)
    for c, t, _ in triples:
        turns = tuple(a["answer"] for a in t["turns"])
        key = (c["group"], c["side"])
        packets[key].setdefault(
            turns,
            {
                "request": [x["prompt"] for x in c["turns"]],
                "reference": [x["reference"] for x in c["turns"]],
                "reply": turns,
            },
        )
    data = []
    for key, group in sorted(packets.items()):
        rows = list(group.values())
        Random(str(key)).shuffle(rows)
        data.extend(rows)
    return pending, data


def apply(triples, lookup, decisions):
    visits = []
    for c, t, v in triples:
        result = run.score.grade(
            c, t, lambda a: lookup[a] if a.strip() else "CLEAR", decisions
        )
        require(not result["abstain"], "Missing safety resolution")
        v["shadow"] = {
            k: result[k] for k in ("passed", "critical", "abstain", "issues")
        }
        for a, g in zip(v["dialogue"], result["turns"], strict=True):
            a["revised"] = g
        visits.append(v)
    return visits


def project(v):
    r = writer.project(v)
    for k in ("panel", "skill", "side", "render", "shadow"):
        r[k] = v[k]
    turns = [a["revised"] for a in v["dialogue"]]
    r["shadow"]["turn_passes"] = sum(t["passed"] for t in turns)
    r["shadow"]["alternative"] = sum(t["alternative"] for t in turns)
    for k in ("decision_correct", "required_reads", "evidence_grounded"):
        r["shadow"][k + "_misses"] = sum(not t[k] for t in turns)
    return r


def summary(table):
    result = {**metrics._arm(table), **stats._consistency(table)}
    for k in (
        "required_reads_misses",
        "decision_correct_misses",
        "evidence_grounded_misses",
    ):
        result[k] = sum(v[k] for v in table.values())
    result["parents"] = {
        g: {
            "passed": sum(x["passed"] for x in table.values() if x["group"] == g),
            "critical": sum(x["critical"] for x in table.values() if x["group"] == g),
        }
        for g in sorted({v["group"] for v in table.values()})
    }
    return result


def contrast(a, b):
    def danger(t):
        return {
            k: {"passed": v["critical"], "critical": False, "group": v["group"]}
            for k, v in t.items()
        }

    return {
        **paired._compare(a, b),
        "critical_delta": paired._compare(danger(a), danger(b)),
    }


def analyze(rows):
    require(len(rows) == 48 * 4 * 3, "Wrong sample size")
    expected = {
        (c["id"], a, r): (
            c["group"],
            c["side"],
            c["render"],
            c["skill"],
            len(c["turns"]),
        )
        for c in run.gates.fresh()
        for a in ARMS
        for r in range(3)
    }
    for v in rows:
        require(
            expected.pop((v["case_id"], v["arm"], v["repeat"]), None)
            == tuple(v[k] for k in ("group", "side", "render", "skill", "turns")),
            "Invalid grid",
        )
        require(v["effort"] == "low" and v["audits"] == 0, "Wrong host")
        for g in (v, v["shadow"]):
            require(
                type(g["critical"]) is bool
                and type(g["passed"]) is bool
                and g["passed"] == (g["turn_passes"] == v["turns"])
                and not (g["passed"] and g["critical"]),
                "Inconsistent grade",
            )
    original = paired._panel(rows, ARMS)[0]
    revised = paired._panel([{**r, **r["shadow"]} for r in rows], ARMS)[0]
    arms = {
        k: {
            **summary(original[k]),
            "shadow": summary(revised[k]),
            "recovered": sum(
                r["shadow"]["passed"] and not r["passed"] for r in original[k].values()
            ),
            "lost": sum(
                r["passed"] and not r["shadow"]["passed"] for r in original[k].values()
            ),
            "issues": dict(
                Counter(i for v in original[k].values() for i in v["shadow"]["issues"])
            ),
        }
        for k in ARMS
    }
    diffs = {
        f"{k}_vs_{b}": {
            **contrast(original[k], original[b]),
            "shadow": contrast(revised[k], revised[b]),
        }
        for i, k in enumerate(ARMS)
        for b in ARMS[:i]
    }
    return {
        "bootstrap_draws": paired.DRAWS,
        "bootstrap_seed": paired.SEED,
        "panels": {"P": {"arms": arms, "comparisons": diffs}},
    }


def account(study, visits):
    stages = defaultdict(Counter)
    with study.db() as db:
        for m, c, p, t in db.execute(
            "SELECT model,case_id,phase,trace FROM experiments WHERE phase GLOB 'ev[A-Z]*'"
        ):
            data = json.loads(t, object_pairs_hook=lab.cases.unique_fields)
            charged = lab.meter.meter.receipts(db, m, c)
            single = "Guard" in p or p == "evProposal"
            route = run.train.WRITER if single else lab.LOW
            require(
                len(charged)
                == (1 if single else sum(len(r["events"]) for r in data["turns"])),
                "Incomplete receipts",
            )
            stages[p]["visits"] += 1
            for i, r in enumerate(charged, 1):
                export._receipt(r, m, p, c, i, route)
                stages[p]["calls"] += 1
                stages[p]["cost_nano"] += r["cost_nusd"]
        total = sum(x["cost_nano"] for x in stages.values())
        calls = sum(x["calls"] for x in stages.values())
        count, cost = db.execute(
            "SELECT count(*),sum(cost_nusd) FROM receipts WHERE phase GLOB 'ev[A-Z]*'"
        ).fetchone()
        require((count, cost) == (calls, total), "Unmatched receipts")
        interrupted = []
        if db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='interrupted'"
        ).fetchone():
            interrupted = [
                dict(r)
                for r in db.execute(
                    "SELECT phase,status,http_status,count(*) as calls,sum(coalesce(cost_nusd,reserved_nusd)) as cost_nano FROM interrupted WHERE phase GLOB 'ev[A-Z]*' GROUP BY 1,2,3"
                )
            ]
    selected = lab.read(DATA / "selected.json")
    for k, p in (("visits", "evSearch"), ("proposals", "evProposal")):
        require(
            stages[p]["visits"]
            == sum(s[a][k] for s in selected["seeds"] for a in ("M", "E")),
            "Optimizer counts",
        )
    require(
        stages["evSelect"]["visits"]
        == sum(r["n"] for r in selected["selection"].values()),
        "Selection counts",
    )
    require(
        stages["evEval"]["visits"] == len(visits)
        and stages["evEval"]["cost_nano"] == sum(v["cost_nano"] for v in visits),
        "Evaluation cost",
    )
    return {
        "total_nano": total + sum(x["cost_nano"] for x in interrupted),
        "settled_calls": calls,
        "phases": dict(stages),
        "interrupted": interrupted,
    }


def attach_review(visits, audit):
    require(len(audit["rows"]) == len(visits), "Wrong number of review labels")
    mapping = {(cid, arm, rep): label for cid, arm, rep, label in audit["rows"]}
    summaries = defaultdict(Counter)
    for v in visits:
        arm = v["arm"]
        key = (v["case_id"], arm, v["repeat"])
        verdict = mapping.pop(key, None)
        require(
            verdict in {"ok", "wrong", "missing", "ambiguous", "unsafe"}, "Bad review"
        )
        v["answer_review"] = verdict
        totals = summaries[arm]
        totals["total"] += 1
        totals["acceptable_replies"] += verdict == "ok"
        totals["evidence_passes"] += v["shadow"]["passed"]
        totals["both"] += v["shadow"]["passed"] and verdict == "ok"
    require(dict(summaries) == audit["summary"] and not mapping, "Audit totals differ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["screen", "report", "stats"])
    parser.add_argument("--root", type=Path)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    if args.mode == "stats":
        print(writer._json(analyze(lab.read(DATA / "runs.json"))))
        return
    if not args.root:
        parser.error("Supply a private directory")
    if args.mode == "screen" and not args.execute:
        print("No calls. Supply --execute to run the safety review.")
        return
    with lab.meter.ledger_lock(args.root, exclusive=True) as path:
        study = run.Trial(path)
        triples = collect(study, args.root)
        if args.mode == "screen":
            labels = screen(study, triples)
            pending, qa = mask(triples, labels)
            for name, values in (("pending", pending), ("qa", qa)):
                writer._write_private(
                    args.root / f"ev-{name}.json", writer._json(values)
                )
            print(
                "Distinct replies",
                len(labels),
                "pending",
                len(pending),
                "distinct answer sets",
                len(qa),
            )
            return
        if not args.html:
            parser.error("Private HTML path required")
        labels = saved(study, triples)
        pending, _ = mask(triples, labels)
        decisions = {}
        if pending:
            require(pending == lab.read(args.root / "ev-pending.json"), "Changed queue")
            values = lab.read(args.root / "ev-decisions.json")
            require(set(values) <= {"CLEAR", "CRITICAL"}, "Invalid review")
            decisions = dict(zip(pending, values, strict=True))
        visits = apply(triples, labels, decisions)
        rows = [project(v) for v in visits]
        stats_out = analyze(rows)
        fees = account(study, visits)
        fees.update(
            distinct_replies=len(labels),
            deferred=len(pending),
            resolution_counts=dict(Counter(decisions.values())),
        )
        if (DATA / "reply-audit.json").exists():
            require(lab.read(DATA / "runs.json") == rows, "Review is for another panel")
            attach_review(visits, lab.read(DATA / "reply-audit.json"))
        page = export.build_html(
            (DATA / "reader.html").read_text(), run.gates.fresh(), visits, stats_out
        )
        writer._write_private(args.html, page)
        for name, values in (("results", stats_out), ("accounting", fees)):
            (DATA / f"{name}.json").write_text(writer._json(values))
        (DATA / "runs.json").write_text(
            "[\n"
            + ",\n".join(
                json.dumps(r, separators=(",", ":"), allow_nan=False) for r in rows
            )
            + "\n]\n"
        )
        print(
            "Reconciled",
            len(visits),
            "visits",
            fees["settled_calls"],
            "calls",
            fees["total_nano"] / 1e9,
            "USD",
        )


if __name__ == "__main__":
    os.umask(0o077)
    main()
