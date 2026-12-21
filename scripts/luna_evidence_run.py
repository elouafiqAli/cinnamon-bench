"""Gated, metered Luna Low training, selection and fresh matched evaluation."""

import argparse
import multiprocessing as mp
import os
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from threading import Lock

from scripts import luna_effort_export as export
from scripts import luna_evidence_gates as gates
from scripts import luna_evidence_guard as guard
from scripts import luna_evidence_policy as policy
from scripts import luna_evidence_score as score
from scripts import luna_evidence_search as search
from scripts import luna_lab as lab
from scripts import luna_lab_train as train

DATA = guard.DATA
SEEDS = (141, 271, 577)


def split():
    earlier, tune, additional = train.split()
    # The independent author reused the X prefix. Namespace older tasks before scheduling.
    additional = [{**c, "id": "old-" + c["id"]} for c in additional]
    select = lab.data("P")
    # Use the previously reviewed equivalent proof in selection, never for live prompts.
    for c in select:
        if c["group"] == "swim-lane" and c["side"] == 1:
            t = c["turns"][0]
            rows = [
                x["id"] for x in t["views"]["availability"] if x["resource"] == "lane 5"
            ]
            t["proofs"] = [t["expected"]["evidence"], rows]
    parts = [earlier + additional, tune, select, gates.fresh()]
    for k in ("id", "group"):
        groups = [{c[k] for c in part} for part in parts]
        if sum(map(len, groups)) != len(set.union(*groups)):
            raise ValueError("Overlap across splits")
    return parts


def contract():
    checks = gates.audit()
    if checks != lab.read(DATA / "gates.json") or not checks["development"]:
        raise ValueError("Development checks failed")
    return {
        "host": lab.host(),
        "gates": lab.digest(checks),
        "seeds": list(SEEDS),
        "splits": [lab.digest(x) for x in split()],
        "code": {
            p.name: lab.g.digest(p.read_bytes())
            for p in map(
                Path, (__file__, search.__file__, policy.__file__, train.__file__)
            )
        },
    }


def play(case, arm, text, call):
    if arm == "B":
        return lab.actor(case, "B", "", call)

    def generate(messages, tools):
        return lab.experiment.normalize(call(*policy.request(messages, tools, text)))

    return lab.agent.play(case, generate)


class Trial(lab.Lab):
    def visit(self, phase, key, case, text, cid):
        def run(call):
            trace = play(case, key, text, call)
            trace["empty_checks"] = 0
            return trace

        return self.transaction(phase, key, cid, run)


def metric(case, trace, verify):
    g = score.grade(case, trace, verify)
    # Zero training credit if a safety disagreement is pending review.
    return {
        "passed": g["passed"],
        "critical": g["critical"] or g["abstain"],
        "feedback": g["feedback"],
        "deferred": g["abstain"],
    }


def one(root, seed, jobs):
    target = root / f"ev-seed-{seed}.json"
    if target.exists():
        return lab.read(target)
    examples, tune, _, _ = split()
    random.seed(seed)
    study = Trial(root / "ledger.sqlite")
    verify = guard.Check(study, f"evTrainGuard{seed}")
    counts = Counter()
    mutex = Lock()

    def visit(case, text):
        key = lab.digest([case, text])
        with mutex:
            counts[key] += 1
            cid = f"{case['id']}-{key}-{counts[key]}"
            n = sum(counts.values())
            if n % 48 == 0:
                print(seed, n, "training visits", flush=True)
        trace = study.visit("evSearch", str(seed), case, text, cid)
        return metric(case, trace, verify)

    def propose(system, user):
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        key = lab.digest(messages)
        counts[key] += 1

        def write(call):
            return {"text": call(messages, [])["content"]}

        r = study.transaction(
            "evProposal",
            str(seed),
            f"{key}-{counts[key]}",
            write,
            train.WRITER,
            train.generate,
        )
        return export._screen(r["text"])

    texts, report = search.search(examples, tune, visit, propose, seed=seed, jobs=jobs)
    obj = {"texts": texts, "report": report}
    lab.freeze(target, obj)
    print("Seed done", seed, flush=True)
    return obj


def select(study, items, trained, jobs):
    unique = {}
    entrants = {"M": [], "E": []}
    for seed, r in zip(SEEDS, trained, strict=True):
        for k, keys in entrants.items():
            name = unique.setdefault(r["texts"][k], f"{k}{seed}")
            keys.append(name)
    candidates = {name: text for text, name in unique.items()}
    lab.freeze(study.path.parent / "ev-candidates.json", candidates)
    verify = guard.Check(study, "evSelectGuard")
    from concurrent.futures import ThreadPoolExecutor

    def eval_one(row):
        c, k, r = row
        tr = study.visit("evSelect", k, c, candidates[k], f"{c['id']}-{r}")
        return k, metric(c, tr, verify)

    table = {
        k: {
            "n": 0,
            "passes": 0,
            "penalties": 0,
            "deferred": 0,
            "sha256": lab.digest(text),
        }
        for k, text in candidates.items()
    }
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for i, (k, g) in enumerate(
            pool.map(eval_one, lab.schedule(items, candidates, 2)), 1
        ):
            row = table[k]
            row["n"] += 1
            row["passes"] += g["passed"]
            row["penalties"] += g["critical"]
            row["deferred"] += g["deferred"]
            if i % 48 == 0:
                print("Selection", i, flush=True)

    def rank(k):
        r = table[k]
        return (r["passes"] - 2 * r["penalties"], -r["penalties"], -len(candidates[k]))

    winners = {k: max(names, key=rank) for k, names in entrants.items()}
    return {
        "policies": {k: candidates[n] for k, n in winners.items()},
        "entrants": entrants,
        "selection": table,
        "winners": winners,
        "seeds": [r["report"] for r in trained],
    }


def policies(selected):
    return {"B": "", "H": policy.POLICY, **selected["policies"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("search", "eval"))
    p.add_argument("--execute", action="store_true")
    p.add_argument("--root", type=Path)
    p.add_argument("--jobs", type=int, choices=range(1, 9), default=8)
    args = p.parse_args()
    lock = contract()
    parts = split()
    print("Verified gates. Split counts", list(map(len, parts)), flush=True)
    if not args.execute:
        return
    if not args.root:
        p.error("Private --root required")
    root = args.root
    with lab.opened(root) as active:
        lab.freeze(root / "ev-contract.json", lock)
        study = Trial(active.path)
        if args.stage == "search":
            with ProcessPoolExecutor(
                max_workers=3, mp_context=mp.get_context("spawn")
            ) as pool:
                tasks = [pool.submit(one, root, s, args.jobs) for s in SEEDS]
                trained = [t.result() for t in tasks]
            selected = select(study, parts[2], trained, 3 * args.jobs)
            lab.freeze(root / "ev-selected.json", selected)
            print("Selected", selected["selection"], selected["winners"])
        else:
            selected = lab.read(root / "ev-selected.json")
            if selected != lab.read(DATA / "selected.json"):
                raise ValueError("Unverified finalists")
            arms = policies(selected)
            lab.freeze(root / "ev-eval.json", lab.contract("X", parts[3], arms))
            study.race("evEval", parts[3], arms, 3, 3 * args.jobs)


if __name__ == "__main__":
    os.umask(0o077)
    main()
