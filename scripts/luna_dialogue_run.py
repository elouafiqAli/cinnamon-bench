"""Gated native NOOA search. Each request runs through the same Luna Low meter."""

import argparse
import json
import multiprocessing as mp
import os
import random
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from threading import Lock

from scripts import luna_dialogue as d
from scripts import luna_effort_export as export
from scripts import luna_lab as lab
from scripts import luna_lab_train as writer

require = d.require
DATA = d.DATA
PILOT = {k: d.BASE[k] for k in "HDS"}
SETTINGS = {
    "M": ("M", "D", 137),
    "E": ("E", "S", 431),
    "N": ("M", "R", 811),
    "G": ("E", "R", 953),
}
GATES = {
    "pilot": "data",
    "first": "pilot",
    "second": "revision",
    "select": "candidates",
    "test": "selection",
}


def committed(path):
    name = str(path.resolve().relative_to(DATA.parents[1]))
    saved = subprocess.check_output(
        ["git", "show", f"HEAD:{name}"], cwd=DATA.parents[1]
    )
    require(path.read_bytes() == saved, f"Uncommitted gate {name}")
    return lab.g.digest(saved)


def contract():
    inputs = d.validate()
    sources = [
        Path(m.__file__)
        for m in (
            d,
            d.live,
            d.proof,
            d.evidence,
            d.live.safety,
            d.agent,
            d.experiment,
            lab,
            writer,
            lab.wire,
            d.cases,
        )
    ]
    sources.extend(
        [
            Path(__file__),
            DATA / "protocol.md",
            *[DATA / f"{k}.jsonl" for k in d.FAMILIES],
        ]
    )
    return {
        "data": inputs,
        "baseline": {k: p.config() for k, p in d.BASE.items()},
        "route": [
            lab.LOW.rate.model_id,
            lab.LOW.effort,
            lab.LOW.limit,
            writer.WRITER.limit,
        ],
        "settings": {k: list(v) for k, v in SETTINGS.items()},
        "code": {p.name: committed(p) for p in sources},
    }


class Study(lab.Lab):
    def episode(self, phase, arm, case, policy, cid):
        return self.transaction(
            phase, arm, cid, lambda call: d.play(case, policy, call)
        )


def run_grid(study, phase, cases, policies, repeats, jobs):
    lock = study.path.parent / f"{phase}.json"
    lab.freeze(
        lock,
        {
            "order": list(policies),
            "data": lab.digest(cases),
            "repeats": repeats,
            "policies": {k: p.config() for k, p in policies.items()},
        },
    )

    def evaluate(task):
        c, key, r = task
        t = study.episode(phase, key, c, policies[key], f"{c['id']}-{r}")
        return key, d.grade(c, t) if phase != "dlgEval" else None

    table = {
        k: Counter(
            {
                "episodes": 0,
                "passed": 0,
                "critical": 0,
                "turns": 0,
                "turn_passes": 0,
                "units": 0,
            }
        )
        for k in policies
    }
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for i, (k, g) in enumerate(
            pool.map(evaluate, lab.schedule(cases, policies, repeats)), 1
        ):
            table[k]["episodes"] += 1
            if g is not None:
                for key in ("critical", "passed", "units"):
                    table[k][key] += g[key]
                table[k]["turns"] += len(g["turns"])
                table[k]["turn_passes"] += sum(x["passed"] for x in g["turns"])
            if i % 6 == 0:
                print(phase, i, flush=True)
    if phase != "dlgEval":
        lab.freeze(study.path.parent / f"{phase}-summary.json", table)
        print(phase, json.dumps(table), flush=True)
    return table


def optimize(root, arm, start, jobs):
    from scripts import luna_dialogue_search as search

    seed = SETTINGS[arm][2]
    method = SETTINGS[arm][0]
    path = root / f"{arm}.json"
    if path.exists():
        return lab.read(path)
    random.seed(seed)
    study = Study(root / "ledger.sqlite")
    counter = Counter()
    mutex = Lock()
    proposals = Counter()

    def visit(case, text):
        policy = d.Policy(text, start.full_history)
        key = lab.digest([case, policy.config()])
        with mutex:
            counter[key] += 1
            cid = f"{case['id']}-{key}-{counter[key]}"
            n = sum(counter.values())
            if n % 6 == 0:
                print("VISIT", arm, n, flush=True)
        return d.grade(case, study.episode("dlgTrain", arm, case, policy, cid))

    def propose(system, user):
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        key = lab.digest(messages)
        proposals[key] += 1
        row = study.transaction(
            "dlgWrite",
            arm,
            f"{key}-{proposals[key]}",
            lambda call: {"text": call(messages, [])["content"]},
            writer.WRITER,
            writer.generate,
        )
        return export._screen(row["text"])

    win, diagnostics = search.search(
        method,
        d.load("train"),
        d.load("tune"),
        visit,
        propose,
        start=start.behavior,
        contract=d.CONTRACT,
        seed=seed,
        jobs=jobs,
    )
    require(
        sum(counter.values()) == diagnostics["visits"]
        and sum(proposals.values()) == diagnostics["proposals"],
        "Optimizer budget mismatch",
    )
    result = {
        "arm": arm,
        "start": start.config(),
        "behavior": win,
        "full_history": start.full_history,
        "report": diagnostics,
    }
    lab.freeze(path, json.loads(json.dumps(result, allow_nan=False)))
    print("TRAINED", arm, diagnostics["visits"], diagnostics["best"], flush=True)
    return result


def revision():
    recipe = lab.read(DATA / "revision.json")
    return d.Policy(recipe["behavior"], recipe["full_history"])


def policies(root):
    r = revision()
    result = {
        **d.BASE,
        "C": d.Policy(r.behavior),
        "K": d.Policy("", True, True),
        "R": r,
    }
    for arm, (_, parent, _) in SETTINGS.items():
        obj = lab.read(root / f"{arm}.json")
        require(
            obj["arm"] == arm and obj["start"] == result[parent].config(),
            "Wrong search parent",
        )
        result[arm] = d.Policy(obj["behavior"], obj["full_history"])
    return {k: result[k] for k in "BHKDSMECRNG"}


def choose(table, arms):
    def rank(k):
        t = table[k]
        return t["critical"], -t["passed"], -t["units"], len(arms[k].system()), k

    return min([k for k in arms if k not in ("B", "H", "K")], key=rank)


def perform(study, root, stage, jobs):
    if stage == "pilot":
        return run_grid(study, "dlgPilot", d.load("train"), PILOT, 1, jobs)
    lab.read(root / "dlgPilot-summary.json")
    if stage in ("first", "second"):
        from scripts import luna_dialogue_search

        arms = "ME" if stage == "first" else "NG"
        if stage == "second":
            for k in "ME":
                lab.read(root / f"{k}.json")
        parents = {
            k: d.BASE[SETTINGS[k][1]] if stage == "first" else revision() for k in arms
        }
        lab.freeze(
            root / f"{stage}.json",
            {
                "code": committed(Path(luna_dialogue_search.__file__)),
                "parents": {k: p.config() for k, p in parents.items()},
            },
        )
        with ProcessPoolExecutor(
            max_workers=2, mp_context=mp.get_context("spawn")
        ) as pool:
            jobs_by_arm = [
                pool.submit(optimize, root, k, parents[k], jobs) for k in arms
            ]
            for j in jobs_by_arm:
                j.result()
        return
    arms = policies(root)
    if stage == "select":
        table = run_grid(study, "dlgSelect", d.load("select"), arms, 1, jobs)
        champ = choose(table, arms)
        lab.freeze(
            root / "chosen.json", {"winner": champ, "policy": arms[champ].config()}
        )
        print("CHOSEN", champ, flush=True)
    elif stage == "test":
        chosen = lab.read(root / "chosen.json")
        require(
            choose(lab.read(root / "dlgSelect-summary.json"), arms) == chosen["winner"]
            and arms[chosen["winner"]].config() == chosen["policy"],
            "Selection drift",
        )
        run_grid(study, "dlgEval", d.load("fresh"), arms, 2, jobs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=GATES)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--jobs", type=int, choices=range(1, 21), default=6)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    spec = contract()
    print("LOCK", lab.digest(spec), flush=True)
    if not args.execute:
        return
    gate = committed(DATA / f"{GATES[args.stage]}-gate.md")
    with lab.opened(args.root) as active:
        lab.freeze(args.root / "contract.json", spec)
        lab.freeze(args.root / f"{args.stage}-gate.json", {"digest": gate})
        if args.stage in {"second", "select", "test"}:
            lab.freeze(
                args.root / "revision-lock.json",
                {"digest": committed(DATA / "revision.json")},
            )
        perform(Study(active.path), args.root, args.stage, args.jobs)


if __name__ == "__main__":
    os.umask(0o077)
    main()
