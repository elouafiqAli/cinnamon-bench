"""Replay search on the recorded trajectories. This path has no provider callback."""

import itertools
import json
from collections import Counter
from pathlib import Path

from scripts import luna_lab as lab
from scripts import luna_recovery_report as report
from scripts import luna_recovery_run as run

require = run.require


def _verify_block(block, spec, cases, known):
    require(
        len(block) == len(cases) and {t[0] for t in block} == set(cases),
        "Partial validation block",
    )
    reward = sum(g["units"] for _, _, g in block) / (100 * len(cases))
    require(
        reward == spec["score"]
        and all(
            sum(g[k] for _, _, g in block) == spec[k] for k in ("passed", "critical")
        ),
        "Different validation outcomes",
    )
    if spec["sha256"] in known:
        text = known[spec["sha256"]]
        require(
            all(lab.digest([cases[key], text]) == digest for key, digest, _ in block),
            "Candidate receipts disagree",
        )


def training(study, root: Path, *, direct=False):
    train, tune, _ = run.split()
    bank = {c["id"]: c for c in train + tune}
    validation = {c["id"]: c for c in tune}
    sample = {run.search._context(c)[1]: c for c in train}
    report_by_seed = {}
    all_reflected = set()
    all_samples = set()
    with study.db() as db:
        for seed in run.SEEDS:
            saved = lab.read(root / f"seed-{seed}.json")
            texts = {"G": saved["text"]} if direct else saved["texts"]
            known = {
                lab.g.digest(t.encode()): t
                for t in [run.search.COMPACT, *texts.values()]
            }
            demos = (
                set()
                if direct
                else {
                    sample[text]["id"]
                    for batch in run.search._illustrations(train, seed)
                    for text in batch
                }
            )
            all_samples.update(demos)
            model = f"lab-rcTrain-{seed}"
            visits = iter(
                db.execute(
                    "SELECT case_id,trace FROM experiments WHERE model=? AND phase='rcTrain' ORDER BY rowid",
                    (model,),
                )
            )
            result = {
                "proposal_example_cases": len(demos),
                "gepa_retained_start": texts["G"] == run.search.COMPACT
                if direct
                else texts["M"] == texts["E"],
            }
            if not direct:
                result["compact_instruction_retained"] = (
                    texts["M"].split(
                        "\nTraining examples only. Never reuse these facts.\n"
                    )[0]
                    == run.search.COMPACT
                )
            for arm in texts:
                stage = saved["report"] if direct else saved["report"][arm]
                blocks = []
                reflected = []
                checks = Counter()
                for _ in range(stage["visits"]):
                    cid, raw = next(visits)
                    key, digest, _number = cid.rsplit("-", 2)
                    c = bank[key]
                    trace = json.loads(raw, object_pairs_hook=lab.cases.unique_fields)
                    report.project_visit(
                        c,
                        trace,
                        lab.meter.meter.receipts(db, model, cid),
                        arm,
                        0,
                        model,
                        cid,
                        phase="rcTrain",
                    )
                    for t in trace["turns"]:
                        events = t["events"]
                        for e, n in itertools.pairwise(events):
                            if e["kind"] == "check":
                                checks[n["kind"]] += 1
                    if key in validation:
                        blocks.append((key, digest, run.scorer.score(c, trace)))
                    else:
                        reflected.append(key)
                require(
                    len(reflected) == stage["train_visits"]
                    and len(blocks)
                    == stage["tune_visits"]
                    == len(stage["validation"]) * len(tune),
                    "Wrong split count",
                )
                for i, spec in enumerate(stage["validation"]):
                    _verify_block(
                        blocks[i * len(tune) : (i + 1) * len(tune)],
                        spec,
                        validation,
                        known,
                    )
                best = max(
                    range(len(stage["validation"])),
                    key=lambda i: stage["validation"][i]["score"],
                )
                chosen = best
                if direct:
                    changed = [
                        i
                        for i, r in enumerate(stage["validation"])
                        if r["sha256"] != stage["validation"][0]["sha256"]
                    ]
                    chosen = max(
                        changed,
                        key=lambda i: stage["validation"][i]["score"],
                        default=0,
                    )
                    result["gepa_retained_start"] = best == 0
                    require(chosen == stage["child"], "Wrong changed instruction")
                require(
                    best == stage["best"]
                    and lab.g.digest(texts[arm].encode())
                    == stage["validation"][chosen]["sha256"],
                    "Different winner",
                )
                require(
                    not reflected
                    or arm in ("E", "G")
                    and all(x % 2 == 0 for x in Counter(reflected).values()),
                    "Unmatched GEPA reflection",
                )
                all_reflected.update(reflected)
                result[arm] = {
                    "native_followed_by": dict(checks),
                    "reflection_cases": len(set(reflected)),
                    "reflection_groups": len({bank[k]["group"] for k in reflected}),
                    "validation_blocks": len(stage["validation"]),
                    "distinct_validated_policies": len(
                        {v["sha256"] for v in stage["validation"]}
                    ),
                }
            require(next(visits, None) is None, "Unaccounted training row")
            report_by_seed[str(seed)] = result
    return {
        "seeds": report_by_seed,
        "proposal_example_cases": len(all_samples),
        "reflection_cases": len(all_reflected),
        "reflection_groups": len({bank[k]["group"] for k in all_reflected}),
        "training_pool": len(train),
    }
