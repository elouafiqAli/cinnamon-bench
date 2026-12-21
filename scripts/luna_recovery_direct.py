"""Direct GEPA comparison. Keep the original seven-arm search frozen."""

import argparse
import json
import multiprocessing as mp
import os
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from threading import Event, Lock

from scripts import beyond_search, gepa_luna
from scripts import luna_recovery_run as run
from scripts.luna_lab_search import _quiet_proposals
from scripts.luna_recovery_search import (
    BATCH,
    COMPACT,
    GEPA_TARGET,
    PREFIX,
    SYSTEM,
    _units,
    _visible,
)

lab = run.lab
export = run.export
train = run.train
scorer = run.scorer
require = run.require
split = run.split
Study = run.Study


def contract():
    return {
        "core": run.contract(),
        "spec": lab.g.digest((run.DATA / "direct.md").read_bytes()),
        "search": lab.g.digest(Path(__file__).read_bytes()),
    }


def search(train, tune, run, propose, *, seed, jobs):
    bank = {c["id"]: c for c in train + tune}
    training = {c["id"] for c in train}
    tuning = {c["id"] for c in tune}
    if len(bank) != len(train) + len(tune) or (
        {c["group"] for c in train} & {c["group"] for c in tune}
    ):
        raise ValueError("Repeated scenario or overlapping development groups")

    import dspy

    from scripts.luna_recovery_agent import CHECK, PROTOCOL

    examples = {
        panel: [dspy.Example(scenario=c["id"]).with_inputs("scenario") for c in rows]
        for panel, rows in (("trainset", train), ("valset", tune))
    }
    limits = {"E": (GEPA_TARGET - 4 + 2 * BATCH + len(tune), 14)}
    stage = "E"
    policies = {}
    counts = {k: Counter() for k in limits}
    validation = {k: [] for k in limits}
    lock, failed = Lock(), Event()

    def check(state=None):
        # GEPA can catch callback exceptions and attempt the same proposal
        # again. Fail closed before any further metered dispatch.
        if failed.is_set():
            raise RuntimeError("Interrupted Luna optimization")
        return False

    def tick(kind):
        with lock:
            check()
            index = counts[stage][kind]
            if index >= limits[stage][int(kind == "proposals")]:
                failed.set()
                raise RuntimeError("Unexpected optimizer call")
            counts[stage][kind] += 1
            return index

    class Native(dspy.Predict):
        def forward(self, scenario):
            try:
                tick("visits")
                text = beyond_search.render(self)
                out = run(bank[scenario], text)
                score = _units(out)
                feedback = ""
                if scenario in training:
                    feedback = json.dumps(
                        {
                            "units": score,
                            "critical": out["critical"],
                            "passed": out["passed"],
                            "trace": out["feedback"],
                        },
                        allow_nan=False,
                    )
                else:
                    with lock:
                        policies[gepa_luna.digest(text.encode())] = text
                        validation[stage].append(
                            (
                                scenario,
                                gepa_luna.digest(text.encode()),
                                score,
                                out["passed"],
                                out["critical"],
                            )
                        )
                return self._forward_postprocess(
                    [{"score": score, "diagnostics": feedback}],
                    self.signature,
                    {"scenario": scenario},
                )
            except Exception:
                failed.set()
                raise

    class Student(dspy.Module):
        def __init__(self, instruction, demos=()):
            self.policy = Native(
                dspy.Signature(
                    "scenario -> score, diagnostics", instructions=instruction
                )
            )
            self.policy.demos = list(demos)
            self.set_lm(lm)

        def forward(self, scenario):
            return self.policy(scenario=scenario)

    def rewrite(previous, **context):
        request = {
            "prefix": PREFIX,
            "protocol": PROTOCOL,
            "tools": [*lab.experiment.TERMINALS, CHECK],
            "previous": previous,
            **context,
        }
        try:
            text = propose(SYSTEM, json.dumps(request, ensure_ascii=False)).strip()
        except Exception:
            failed.set()
            raise
        if not text or len(text) > 2000:
            counts[stage]["invalid"] += 1
            return previous
        return text

    def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
        return dspy.Prediction(score=pred.score, feedback=pred.diagnostics)

    def reflect(candidate, reflective_dataset, components_to_update):
        tick("proposals")
        items = []
        for item in reflective_dataset["policy"]:
            cid = item["Inputs"]["scenario"]
            if cid not in training:
                failed.set()
                raise ValueError("Nontraining reflection")
            items.append(
                {
                    "turns": [
                        {
                            "request": turn["prompt"],
                            "records": _visible(turn),
                        }
                        for turn in bank[cid]["turns"]
                    ],
                    "diagnostics": json.loads(item["Feedback"]),
                }
            )
        # Expose failed recoveries before successes. Candidate instructions
        # can change, while deployed demonstrations stay fixed throughout GEPA.
        items.sort(key=lambda x: x["diagnostics"]["units"])
        return {
            "policy": rewrite(
                candidate["policy"],
                active_examples=[],
                training_feedback=items,
            )
        }

    # BaseLM has no provider implementation. Only the explicit adapter and
    # native predictor can answer calls, even with a global DSPy LM configured.
    lm = dspy.BaseLM("no-provider", cache=False)
    initial = COMPACT
    with (
        _quiet_proposals(dspy.MIPROv2, dspy.GEPA),
        dspy.context(lm=lm, callbacks=[], disable_history=True, trace=[]),
    ):
        e = dspy.GEPA(
            metric=metric,
            instruction_proposer=reflect,
            max_metric_calls=GEPA_TARGET,
            reflection_minibatch_size=BATCH,
            skip_perfect_score=False,
            perfect_score=100,
            candidate_selection_strategy="pareto",
            use_merge=False,
            num_threads=jobs,
            track_stats=True,
            seed=seed,
            gepa_kwargs={
                "stop_callbacks": [check],
                "acceptance_criterion": "improvement_or_equal",
            },
        ).compile(Student(initial), **examples)
        check()

    stats = e.detailed_results
    if (
        counts["E"]["visits"] != stats.total_metric_calls
        or counts["E"]["visits"] < GEPA_TARGET
        or counts["E"]["visits"]
        != 2 * BATCH * counts["E"]["proposals"] + len(validation["E"])
        or len(validation["E"]) != len(stats.candidates) * len(tune)
    ):
        raise RuntimeError("Incomplete GEPA search")

    rows = validation["E"]
    trials = []
    for i in range(0, len(rows), len(tune)):
        ids, hashes, scores, passed, critical = zip(*rows[i : i + len(tune)])
        if set(ids) != tuning or len(set(hashes)) != 1:
            raise RuntimeError("Incomplete validation block")
        trials.append(
            {
                "sha256": hashes[0],
                "passed": sum(passed),
                "critical": sum(critical),
                "score": sum(scores) / (100 * len(scores)),
            }
        )
    best = max(range(len(trials)), key=lambda i: trials[i]["score"])
    require(trials[0]["sha256"] == gepa_luna.digest(initial.encode()), "Seed changed")
    require(
        best == stats.best_idx
        and policies[trials[best]["sha256"]] == beyond_search.render(e.policy)
        and len(stats.val_subscores) == len(trials),
        "GEPA selection changed",
    )
    changed = [
        i for i, row in enumerate(trials) if row["sha256"] != trials[0]["sha256"]
    ]
    child = max(changed, key=lambda i: trials[i]["score"], default=0)
    return policies[trials[child]["sha256"]], {
        "seed": seed,
        **counts["E"],
        "validation": trials,
        "best": best,
        "child": child,
        "train_visits": counts["E"]["visits"] - len(rows),
        "tune_visits": len(rows),
    }


def one(root, seed, jobs):
    target = root / f"seed-{seed}.json"
    if target.exists():
        return lab.read(target)
    random.seed(seed)
    study = Study(root / "ledger.sqlite")
    training, tune, _ = split()
    counts = Counter()
    lock = Lock()

    def visit(case, text):
        key = lab.digest([case, text])
        with lock:
            counts[key] += 1
            cid = f"{case['id']}-{key}-{counts[key]}"
            n = sum(counts.values())
            if n % 48 == 0:
                print("SEARCH", seed, n, flush=True)
        tr = study.visit("rcTrain", str(seed), case, text, cid)
        return scorer.score(case, tr)

    writers = Counter()

    def propose(system, user):
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        key = lab.digest(messages)
        writers[key] += 1
        out = study.transaction(
            "rcProposal",
            str(seed),
            f"{key}-{writers[key]}",
            lambda call: {"text": call(messages, [])["content"]},
            train.WRITER,
            train.generate,
        )
        return export._screen(out["text"])

    text, report = search(training, tune, visit, propose, seed=seed, jobs=jobs)
    values = {"text": text, "report": report}
    lab.freeze(target, values)
    print("TRAINED", seed, flush=True)
    return values


def select(study, trained, jobs):
    choose = split()[2]
    texts = {f"G{seed}": v["text"] for seed, v in zip(run.SEEDS, trained, strict=True)}
    table = {
        k: {
            "n": 0,
            "passed": 0,
            "critical": 0,
            "units": 0,
            "deferred": 0,
            "sha256": lab.digest(text),
        }
        for k, text in texts.items()
    }
    lab.freeze(study.path.parent / "candidates.json", texts)

    def one_eval(item):
        c, k, r = item
        trace = study.visit("rcChoose", k, c, texts[k], f"{c['id']}-{r}")
        return k, scorer.score(c, trace)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for n, (key, g) in enumerate(
            pool.map(one_eval, lab.schedule(choose, texts, 1)), 1
        ):
            counts = table[key]
            for k in ("passed", "critical", "units"):
                counts[k] += g[k]
            counts["deferred"] += g["abstain"]
            counts["n"] += 1
            if n % 48 == 0:
                print("SELECT", n, flush=True)

    def rank(k):
        return table[k]["units"], -table[k]["critical"], -len(texts[k])

    winner = max(texts, key=rank)
    return {
        "text": texts[winner],
        "selection": table,
        "winner": winner,
        "seeds": [v["report"] for v in trained],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--jobs", type=int, choices=range(1, 7), default=4)
    args = p.parse_args()
    root = args.root
    spec = contract()
    print("DIRECT", lab.digest(spec), flush=True)
    if not args.execute:
        return
    with lab.opened(root) as active:
        lab.freeze(root / "contract.json", spec)
        study = Study(active.path)
        with ProcessPoolExecutor(
            max_workers=3, mp_context=mp.get_context("spawn")
        ) as pool:
            futures = [pool.submit(one, root, s, args.jobs) for s in run.SEEDS]
            results = [f.result() for f in futures]
        selected = select(study, results, 3 * args.jobs)
        lab.freeze(root / "selected.json", selected)
        print("WINNERS", selected["winner"], flush=True)
        arms = {"G": selected["text"]}
        lab.freeze(root / "eval.json", lab.contract("direct", run.fresh(), arms))
        study.race("rcEval", run.fresh(), arms, 3, 3 * args.jobs)


if __name__ == "__main__":
    os.umask(0o077)
    main()
