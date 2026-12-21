"""Run metered Luna Low DSPy search and a separate, frozen common selection."""

import argparse
import json
import multiprocessing as mp
import os
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Lock

from cinnamon_bench import providers as api
from scripts import beyond_search, luna_contrasts, luna_effort_export
from scripts import luna_lab as lab

WRITER = replace(lab.LOW, limit=1024)


def split():
    train = lab.g.dataset("train") + luna_contrasts.examples()
    tune = lab.g.dataset("val")
    choose = beyond_search.panels()[2]
    groups = [{c["group"] for c in part} for part in (train, tune, choose)]
    if [len(train), len(tune), len(choose)] != [36, 12, 24] or sum(
        map(len, groups)
    ) != len(set.union(*groups)):
        raise ValueError("Wrong or overlapping development panels")
    return train, tune, choose


def generate(model, messages, tools):
    if tools:
        raise ValueError("Instruction proposals are tool free")
    body = lab.wire.payload("low", messages, [])
    body["max_output_tokens"] = WRITER.limit
    url, headers = lab.experiment.endpoint("luna-low")
    response = api._CLIENT.post(url, json=body, headers=headers, follow_redirects=False)
    if response.status_code != 200:
        raise api._http_error(response)
    data = response.json(object_pairs_hook=api._unique_fields)
    return api._assistant("luna", data, len(messages)), api._usage(
        "luna", data, WRITER.limit
    )


def one(root, seed, jobs):
    from scripts import luna_lab_search

    target = root / f"lab-trained-{seed}.json"
    if target.exists():
        return lab.read(target)
    train, tune, _ = split()
    random.seed(seed)
    study = lab.Lab(root / "ledger.sqlite")
    counts = Counter()
    mutex = Lock()

    def visit(case, text):
        key = lab.digest([case, text])
        with mutex:
            counts[key] += 1
            cid = f"{case['id']}-{key}-{counts[key]}"
            n = sum(counts.values())
            if n % 48 == 0:
                print(seed, "evaluations", n, flush=True)
        trace = study.visit("search", str(seed), case, text, cid)
        return lab.g.grade(case, trace)

    def propose(system, user):
        if not isinstance(user, str):
            raise TypeError("Missing proposal data")
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        key = lab.digest(messages)
        counts[key] += 1

        def write(call):
            return {"text": call(messages, [])["content"]}

        result = study.transaction(
            "proposal", str(seed), f"{key}-{counts[key]}", write, WRITER, generate
        )
        return luna_effort_export._screen(result["text"])

    texts, report = luna_lab_search.search(
        train, tune, visit, propose, seed=seed, jobs=jobs
    )
    out = {"texts": texts, "report": report}
    lab.freeze(target, out)
    print("Completed seed", seed, flush=True)
    return out


def select(study, choose, trained, jobs):
    unique = {}
    by_stage = {"T": [], "E": []}
    for seed, item in zip(lab.SEEDS, trained, strict=True):
        for k, stage in (("M", "T"), ("E", "E")):
            text = item["texts"][k]
            ident = unique.setdefault(text, f"{stage}{seed}")
            by_stage[stage].append(ident)
    candidates = {ident: text for text, ident in unique.items()}
    study.race("selection", choose, candidates, 2, jobs)
    table = {}
    with study.db() as db:
        for key, text in candidates.items():
            grades = []
            for c in choose:
                for r in range(2):
                    raw = db.execute(
                        "SELECT trace FROM experiments WHERE model=? AND case_id=? AND phase='selection'",
                        (f"lab-selection-{key}", f"{c['id']}-{r}"),
                    ).fetchone()[0]
                    grades.append(lab.g.grade(c, json.loads(raw)))
            table[key] = {
                "passes": sum(g["passed"] for g in grades),
                "critical": sum(g["critical"] for g in grades),
                "n": len(grades),
                "sha256": lab.g.digest(text.encode()),
            }

    def rank(k):
        row = table[k]
        return (row["passes"] - row["critical"], -row["critical"], -len(candidates[k]))

    winners = {k: max(keys, key=rank) for k, keys in by_stage.items()}
    # Avoid paying twice when two optimizers converge on the same instructions.
    policies = {}
    aliases = {}
    seen = {text: k for k, text in lab.BASE.items()}
    for stage, ident in winners.items():
        text = candidates[ident]
        if text in seen:
            aliases[stage] = seen[text]
        else:
            policies[stage] = text
            seen[text] = stage
    return {
        "policies": policies,
        "aliases": aliases,
        "selection": table,
        "entrants": by_stage,
        "winners": winners,
        "seeds": [t["report"] for t in trained],
    }


def main():
    from scripts import luna_lab_search

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=6)
    args = parser.parse_args()
    train, tune, choose = split()
    print("development:", len(train), len(tune), len(choose), flush=True)
    if not args.execute:
        return
    if not args.root:
        parser.error("Private --root required")
    lock = {
        "host": lab.host(),
        "split": lab.digest([train, tune, choose]),
        "seeds": list(lab.SEEDS),
        "source": {
            Path(p).name: lab.g.digest(Path(p).read_bytes())
            for p in (__file__, luna_lab_search.__file__, beyond_search.__file__)
        },
    }
    with lab.opened(args.root) as study:
        lab.freeze(args.root / "lab-training.json", lock)
        with ProcessPoolExecutor(
            max_workers=3, mp_context=mp.get_context("spawn")
        ) as pool:
            futures = [pool.submit(one, args.root, s, args.jobs) for s in lab.SEEDS]
            trained = [f.result() for f in futures]
        selected = select(study, choose, trained, 3 * args.jobs)
        lab.freeze(args.root / "lab-selected.json", selected)
        print(
            "selection", selected["selection"], selected["winners"], selected["aliases"]
        )


if __name__ == "__main__":
    os.umask(0o077)
    main()
