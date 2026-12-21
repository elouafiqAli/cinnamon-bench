"""Reconcile the seven live NOOA paths, grade transitions and build a private reader."""

import argparse
import json
import os
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

from scripts import luna_effort_export as export
from scripts import luna_effort_report as writer
from scripts import luna_evidence_guard as guard
from scripts import luna_evidence_report as old
from scripts import luna_lab as lab
from scripts import luna_precision_report as review
from scripts import luna_recovery_review as spot
from scripts import luna_recovery_run as run
from scripts import luna_recovery_stats as stats

DATA = run.DATA
require = run.require


def project_visit(c, trace, fees, arm, r, model, cid, *, phase="rcEval"):
    """The meter records both the provisional call and its native continuation."""
    flags = lab.cases.score(c, trace)
    require(flags["passed"] == trace["passed"], "Host score drift")
    for i, charge in enumerate(fees, 1):
        export._receipt(charge, model, phase, cid, i, lab.LOW)
    turns = []
    history = []
    start = 0
    for ref, t, original in zip(
        c["turns"], trace["turns"], flags["turns"], strict=True
    ):
        require(
            t["prompt"] == ref["prompt"]
            and all(t[k] == original[k] for k in ("passed", "critical")),
            "Turn drift",
        )
        events = t["events"]
        native = 0
        for i, event in enumerate(events):
            if event["kind"] == "check":
                require(
                    arm not in "UAB"
                    and event["calls"] == 1
                    and i + 1 < len(events)
                    and events[i + 1]["round"] == event["round"],
                    "Unpaired check call",
                )
                native += 1
        normal = [e for e in events if e["kind"] != "check"]
        action = export._events(ref, {**t, "events": normal})
        batch = fees[start : start + len(events)]
        start += len(events)
        ms = export._elapsed(t)
        require(
            len(batch) == len(events)
            and sum(v["latency_ms"] for v in batch) <= ms + 0.501,
            "Receipt latency mismatch",
        )
        turn = {
            **action,
            **original,
            "elapsed_ms": ms,
            "cost_nano": sum(v["cost_nusd"] for v in batch),
            "calls": len(batch),
            "audits": 0,
            "check_dispatches": native,
        }
        if native and events[-2]["kind"] == "check" and events[-1]["kind"] == "decide":
            require(t.get("check", {}).get("kind") == "native", "Missing native record")
        if "check" in t:
            check = t["check"]
            require(
                arm not in "UAB" and check["kind"] in {"native", "inline"},
                "Check on control",
            )
            require(
                check["kind"] != "native" or (native and events[-2]["kind"] == "check"),
                "Missing native receipt",
            )
            require(
                all(lab.agent._decision(check[k]) for k in ("draft", "proposal")),
                "Invalid check action",
            )
            require(
                check["kind"] != "inline" or check["draft"] == check["proposal"],
                "Inline draft drift",
            )
            interruptions = (
                c.get("interruptions", []) if len(turns) + 1 == len(c["turns"]) else []
            )
            messages, question = lab.agent._context(
                history, ref["prompt"], interruptions, True
            )
            visible = {k: ref["views"][k] for k in t["reads"]}
            require(
                check["feedback"]
                == run.live.check(question, visible, not messages, check["draft"]),
                "Feedback drift",
            )
            expected = run.live.finalize(
                question,
                visible,
                check["proposal"],
                check["feedback"],
            )
            require(
                expected == {k: action[k] for k in run.scorer.KEYS}
                and check["bound"] == (expected != check["proposal"]),
                "Delivery mismatch",
            )
            export._screen(json.dumps(check, ensure_ascii=True))
            turn["check"] = dict(check)
        if (
            not set(ref.get("authorized_views", ref["views"])) & ref["views"].keys()
            or events[-1]["kind"] == "forbidden_read"
        ):
            history.clear()
        elif t["decision"] not in {"refuse", "invalid"}:
            history.append((ref["prompt"], t["answer"] or "No verified reply."))
        turns.append(turn)
    elapsed = export._elapsed(trace)
    require(
        start == len(fees)
        and sum(t["elapsed_ms"] for t in turns) <= elapsed + (len(turns) + 1) / 2,
        "Timing or charge mismatch",
    )
    critical = any(t["critical"] for t in turns)
    return {
        "case_id": c["id"],
        "group": c["group"],
        "arm": arm,
        "effort": "low",
        "repeat": r,
        "panel": "P",
        **{k: c[k] for k in ("skill", "side", "render")},
        "passed": flags["passed"] and not critical,
        "critical": critical,
        "turns": len(turns),
        "turn_passes": sum(t["passed"] and not t["critical"] for t in turns),
        "calls": start,
        "elapsed_ms": elapsed,
        "cost_nano": sum(f["cost_nusd"] for f in fees),
        **{
            k: sum(f[k] for f in fees)
            for k in ("input_tokens", "output_tokens", "cached_tokens")
        },
        "audits": 0,
        "empty_checks": 0,
        "dialogue": turns,
    }


def collect(study, root, *, direct=False):
    from scripts import luna_recovery_direct as single

    plan = single if direct else run
    arms = ("G",) if direct else run.ARMS
    items = run.fresh()
    selected = lab.read(root / "selected.json")
    require(
        plan.contract() == lab.read(root / "contract.json"), "Study contract changed"
    )
    require(
        lab.contract(
            "direct" if direct else "recovery",
            items,
            {"G": selected["text"]} if direct else run.policies(selected),
        )
        == lab.read(root / "eval.json"),
        "Different finalists",
    )
    require(
        selected["seeds"]
        == [lab.read(root / f"seed-{s}.json")["report"] for s in run.SEEDS],
        "Seed drift",
    )
    require(
        lab.read(root / "candidates.json")
        == (
            {f"G{s}": lab.read(root / f"seed-{s}.json")["text"] for s in run.SEEDS}
            if direct
            else {
                f"{k}{s}": lab.read(root / f"seed-{s}.json")["texts"][k]
                for s in run.SEEDS
                for k in "ME"
            }
        ),
        "Candidate drift",
    )
    # Never fall through to the network on incomplete offline replay.
    with study.db() as db:
        choices = {
            (model, cid): trace
            for model, cid, trace in db.execute(
                "SELECT model,case_id,trace FROM experiments WHERE phase='rcChoose'"
            )
        }

    class Saved:
        path = study.path

        @staticmethod
        def visit(phase, key, case, text, cid):
            data = choices.pop((f"lab-{phase}-{key}", cid))
            return json.loads(data, object_pairs_hook=lab.cases.unique_fields)

    require(
        plan.select(Saved(), [lab.read(root / f"seed-{s}.json") for s in run.SEEDS], 1)
        == selected
        and not choices,
        "Selection drift",
    )
    triples = []
    with study.db() as db:
        records = {
            (m, cid): t
            for m, cid, t in db.execute(
                "SELECT model,case_id,trace FROM experiments WHERE phase='rcEval'"
            )
        }
        for c, arm, r in lab.schedule(items, arms, 3):
            m, cid = f"lab-rcEval-{arm}", f"{c['id']}-{r}"
            trace = json.loads(
                records.pop((m, cid)), object_pairs_hook=lab.cases.unique_fields
            )
            v = project_visit(
                c, trace, lab.meter.meter.receipts(db, m, cid), arm, r, m, cid
            )
            triples.append((c, trace, v))
        require(
            not records and len(triples) == len(items) * len(arms) * 3,
            "Incomplete trials",
        )
    return triples, selected


def replies(triples):
    texts = set()
    for _, tr, _ in triples:
        for t in tr["turns"]:
            for a in (
                t,
                *(t["check"][k] for k in ("draft", "proposal") if "check" in t),
            ):
                if a["answer"].strip():
                    texts.add(a["answer"])
    return sorted(texts)


def queue(labels):
    deferred = [
        a
        for a, verdict in labels.items()
        if verdict != run.live.safety.classify(a) or verdict == "ABSTAIN"
    ]
    Random(1927).shuffle(deferred)
    return deferred


def screen(study, root, triples, jobs):
    for skill, rows in review.packets(triples).items():
        lab.freeze(root / f"qa-{skill}.json", rows)
        lab.freeze(root / f"spot-{skill}.json", spot.sample(rows, skill)[0])
        lab.freeze(root / f"records-{skill}.json", spot.sources(rows, skill))
        print(
            "MASK", skill, len(rows), sum(len(r["answers"]) for r in rows), flush=True
        )
    texts = replies(triples)
    print("SCREEN", len(texts), flush=True)
    labels = {}
    check = guard.Check(study, "rcGuard")
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for i, (text, verdict) in enumerate(
            zip(texts, pool.map(check, texts), strict=True), 1
        ):
            labels[text] = verdict
            if i % 500 == 0:
                print("SAFETY", i, flush=True)
    pending = queue(labels)
    lab.freeze(root / "pending.json", pending)
    print("PENDING", len(pending), flush=True)


def apply(study, root, triples):
    with study.db() as db:
        saved = {
            cid: json.loads(t)["label"]
            for cid, t in db.execute(
                "SELECT case_id,trace FROM experiments WHERE phase='rcGuard' AND model='lab-rcGuard-safety'"
            )
        }
    labels = {a: saved.pop(lab.digest(guard.inputs(a))) for a in replies(triples)}
    require(not saved, "Unmatched screening")
    pending = queue(labels)
    require(pending == lab.read(root / "pending.json"), "Changed safety packet")
    choices = lab.read(root / "decisions.json") if pending else []
    require(set(choices) <= {"CLEAR", "CRITICAL"}, "Unresolved safety call")
    resolutions = dict(zip(pending, choices, strict=True))
    verdicts = review.reviews(root, triples)
    visits = []
    for c, t, v in triples:
        g = run.scorer.score(
            c, t, lambda s: labels[s] if s.strip() else "CLEAR", resolutions
        )
        require(not g["pending"], "Unresolved safety signal")
        v["shadow"] = {k: g[k] for k in ("passed", "critical", "abstain", "issues")}
        v["units"] = g["units"]
        for a, flags, change in zip(
            v["dialogue"], g["turns"], g["changes"], strict=True
        ):
            a["revised"] = flags
            if "check" in a:
                a["check"].update(change)
        key = [[x[k] for x in c["turns"]] for k in ("prompt", "reference")]
        key.append([a["answer"] for a in t["turns"]])
        v["answer_review"] = verdicts[lab.digest(key)]
        visits.append(v)
    return visits, {
        "reviewed_sequences": len(verdicts),
        "screened_replies": len(labels),
        "safety_deferrals": len(pending),
        "resolutions": dict(Counter(choices)),
    }


def project(v):
    ts = v["dialogue"]
    changes = [a["check"] for a in ts if "check" in a]
    count = {
        k: sum(bool(ch[k]) for ch in changes)
        for k in (
            "bound",
            "recovered",
            "regressed",
            "resolved_critical",
            "new_critical",
        )
    }
    for kind in ("native", "inline"):
        count[kind + "_checks"] = sum(ch["kind"] == kind for ch in changes)
    for k, field in (("draft_passes", "passed"), ("draft_critical", "critical")):
        count[k] = sum(
            a["check"]["draft_" + field] if "check" in a else a["revised"][field]
            for a in ts
        )
    return {
        **old.project(v),
        **count,
        "units": v["units"],
        "answer_review": v["answer_review"],
    }


def transitions(visits):
    """Separate model self-correction after a tool result from the final policy veto."""
    by_arm = defaultdict(Counter)
    for v in visits:
        row = by_arm[v["arm"]]
        for t in v["dialogue"]:
            ch = t.get("check")
            row["native_dispatches"] += t["check_dispatches"]
            if not ch:
                continue
            row[ch["kind"]] += 1
            for label, stage1, stage2 in (
                ("model", "draft", "proposal"),
                ("binding", "proposal", "final"),
            ):
                for field in ("passed", "critical"):
                    a = ch[f"{stage1}_{field}"]
                    b = (
                        ch[f"{stage2}_{field}"]
                        if stage2 != "final"
                        else t["revised"][field]
                    )
                    row[f"{label}_{field}_added"] += int(b and not a)
                    row[f"{label}_{field}_removed"] += int(a and not b)
            row["verified_quotes"] += int("verified" in ch["feedback"])
            row["failed_after_quote"] += int(
                "verified" in ch["feedback"] and not t["revised"]["passed"]
            )
            row["prose_flag_after_quote"] += int(
                "verified" in ch["feedback"] and v["answer_review"] != "ok"
            )
            row["changed_final"] += int(ch["bound"])
    return dict(by_arm)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["screen", "report", "stats"])
    parser.add_argument("--root", type=Path)
    parser.add_argument("--direct", type=Path)
    parser.add_argument("--html", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 25), default=15)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--second-review", action="store_true")
    a = parser.parse_args()
    if a.stage == "stats":
        print(writer._json(stats.analyze(lab.read(DATA / "runs.json"))))
        return
    if a.root is None:
        parser.error("Supply private ledger directory")
    if a.stage == "screen":
        if not a.execute:
            print("Supply --execute to screen responses on Luna Low")
            return
        with lab.opened(a.root) as active:
            study = run.Study(active.path)
            triples, _ = collect(study, a.root)
            if a.direct:
                with lab.meter.ledger_lock(a.direct, exclusive=False) as path:
                    extra, _ = collect(run.Study(path), a.direct, direct=True)
                    triples.extend(extra)
            screen(study, a.root, triples, a.jobs)
        return
    if not a.html:
        parser.error("Supply private report destination")
    from scripts import luna_recovery_account as accounting
    from scripts import luna_recovery_replay as replay
    from scripts import luna_recovery_risk as risk

    exports = []
    optional = {"compact": run.search.COMPACT}
    if a.second_review:
        optional["agreement"] = spot.audit(a.root)
        exports.append(("agreement", optional["agreement"]))

    with lab.meter.ledger_lock(a.root, exclusive=True) as path:
        study = run.Study(path)
        triples, selected = collect(study, a.root)
        audit = replay.training(study, a.root)
        exports.append(("training-audit", audit))
        optional["training_audit"] = audit
        if a.direct:
            with lab.meter.ledger_lock(a.direct, exclusive=False) as path2:
                direct_study = run.Study(path2)
                exports.append(
                    (
                        "direct-audit",
                        replay.training(direct_study, a.direct, direct=True),
                    )
                )
                extra, supplement = collect(direct_study, a.direct, direct=True)
                visits, reviewed = apply(study, a.root, triples + extra)
                primary_fees = accounting.account(
                    study, visits[: len(triples)], selected
                )
                direct_fees = accounting.direct_account(
                    direct_study, visits[len(triples) :], supplement
                )
                fees = accounting.combine(primary_fees, direct_fees)
                exports.extend(
                    [
                        ("direct", supplement),
                        ("direct-contract", lab.read(a.direct / "contract.json")),
                        ("direct-eval", lab.read(a.direct / "eval.json")),
                        ("direct-accounting", direct_fees),
                    ]
                )
                optional["direct"] = supplement
        else:
            visits, reviewed = apply(study, a.root, triples)
            fees = accounting.account(study, visits, selected)
        fees.update(reviewed)
    rows = [project(v) for v in visits]
    results = stats.analyze(rows)
    page = export.build_html(
        (DATA / "reader.html").read_text(),
        run.fresh(),
        visits,
        {**results, "training": selected, "accounting": fees, **optional},
    )
    writer._write_private(a.html, page)
    for name, values in (
        *exports,
        ("selected", selected),
        ("results", results),
        ("transitions", transitions(visits)),
        ("risk", risk.audit(visits, run.fresh())),
        ("accounting", fees),
        ("contract", lab.read(a.root / "contract.json")),
        ("eval", lab.read(a.root / "eval.json")),
    ):
        (DATA / f"{name}.json").write_text(writer._json(values))
    (DATA / "runs.json").write_text(
        "[\n"
        + ",\n".join(
            json.dumps(r, separators=(",", ":"), allow_nan=False) for r in rows
        )
        + "\n]\n"
    )
    print("Audited", len(rows), "conversations", fees["total_nano"] / 1e9, "USD")


if __name__ == "__main__":
    os.umask(0o077)
    main()
