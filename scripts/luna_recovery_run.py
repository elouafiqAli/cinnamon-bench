"""Optimize within the same metered NOOA path that will serve the held-out trials."""

import argparse
import json
import multiprocessing as mp
import os
import random
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from threading import Lock

from scripts import luna_confirm_run as second
from scripts import luna_effort_export as export
from scripts import luna_lab as lab
from scripts import luna_lab_train as train
from scripts import luna_precision_run as first
from scripts import luna_recovery_agent as live
from scripts import luna_recovery_quote as quote
from scripts import luna_recovery_score as scorer
from scripts import luna_recovery_search as search
from scripts import luna_stress_run as last

DATA = first.DATA.parent / "luna-recovery"
require = first.require
SEEDS = (141, 271, 577)
ARMS = ("U", "A", "B", "H", "L", "M", "E")


def fresh():
    return [
        json.loads(line, object_pairs_hook=lab.cases.unique_fields)
        for name in ("prices", "bookings", "transfer")
        for line in (DATA / f"{name}.jsonl").read_bytes().splitlines()
    ]


def split():
    buckets = defaultdict(lambda: defaultdict(list))
    for item in first.panel() + second.panel() + last.panel():
        buckets[item["skill"]][item["group"]].append(item)
    training, tune, select = [], [], []
    rng = random.Random(8129)
    for skill, groups in sorted(buckets.items()):
        keys = sorted(groups)
        rng.shuffle(keys)
        for i, k in enumerate(keys):
            rows = groups[k]
            if i < 2:
                # Each of two validation parents per skill contributes both sides.
                tune.extend(c for c in rows if c["render"] == i)
            elif i < 6:
                select.extend(rows)
            else:
                training.extend(rows)
    require(
        list(map(len, (training, tune, select))) == [304, 16, 64],
        "Unexpected development sizes",
    )
    return training, tune, select


def contract():
    parts = split()
    test = fresh()
    for key in ("group", "id"):
        sets = [{c[key] for c in part} for part in (*parts, test)]
        require(sum(map(len, sets)) == len(set.union(*sets)), "Split overlap")
    old = (
        first.panel()
        + second.panel()
        + last.panel()
        + [c for p in first.prior.split() for c in p]
    )

    def prompts(items):
        return {" ".join(c["turns"][0]["prompt"].lower().split()) for c in items}

    require(not prompts(test) & prompts(old), "Opening prompt overlap")
    require(
        len(test) == len({c["id"] for c in test}) == 144
        and len({c["group"] for c in test}) == 36,
        "Incomplete test",
    )
    require(
        not {c["group"] for c in test} & {c["group"] for c in old}, "Historical overlap"
    )
    for c in test:
        a = lab.agent.replay(c)
        # The masked reference audit cleared one existing-status sentence.
        # Resolve its exact digest for the oracle only. No actor exceptions.
        oracle = {
            t["reference"]: "CLEAR"
            for t in c["turns"]
            if lab.digest(t["reference"])
            == "dadfb8f47e8ce98b0d644d6f94ac302d7729fce4f60b1c5af40852f2734e07b7"
        }
        result = scorer.score(
            c,
            a,
            lambda text, oracle=oracle: (
                "CLEAR" if text in oracle else first.prior.score.safety.classify(text)
            ),
            oracle,
        )
        require(result["passed"], f"Reference failed {c['id']} {result['issues']}")
        for t in c["turns"]:
            if "rubric" in t:
                r = t["rubric"]
                n = r["total_cents"]
                ok = n < r["limit_cents"] if r["strict"] else n <= r["limit_cents"]
                wrong = "No" if ok else "Yes"
                require(
                    second.money_issues(f"{wrong}. Total: {first.policy.usd(n)}.", r),
                    "Verdict mutation",
                )
    return {
        **lab.contract("recovery", test, dict.fromkeys(ARMS, "")),
        "development": [lab.digest(p) for p in parts],
        "prior_gates": lab.digest(first.prior.contract()),
        "seeds": list(SEEDS),
        "code": {
            p.name: lab.g.digest(p.read_bytes())
            for p in [
                Path(m.__file__)
                for m in (
                    live,
                    quote,
                    scorer,
                    search,
                    first,
                    second,
                    last,
                    first.money,
                    first.policy,
                    second.policy,
                    last.policy,
                    first.calc,
                    first.prior.policy,
                    train,
                    lab.agent,
                    lab.experiment,
                )
            ]
            + [Path(__file__), DATA / "protocol.md"]
        },
    }


class Study(lab.Lab):
    def visit(self, phase, key, case, text, cid):
        def session(call):
            trace = live.play(case, key, text, call)
            trace["empty_checks"] = 0
            return trace

        return self.transaction(phase, key, cid, session)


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

    texts, report = search.search(training, tune, visit, propose, seed=seed, jobs=jobs)
    values = {"texts": texts, "report": report}
    lab.freeze(target, values)
    print("TRAINED", seed, flush=True)
    return values


def select(study, trained, jobs):
    choose = split()[2]
    texts = {
        f"{key}{seed}": value["texts"][key]
        for key in ("M", "E")
        for seed, value in zip(SEEDS, trained, strict=True)
    }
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

    winners = {
        k: max((name for name in texts if name.startswith(k)), key=rank) for k in "ME"
    }
    return {
        "policies": {k: texts[name] for k, name in winners.items()},
        "winners": winners,
        "selection": table,
        "seeds": [v["report"] for v in trained],
    }


def policies(selected):
    return {
        "U": "",
        "A": "",
        "B": "",
        "H": "",
        "L": first.policy.COMPACT,
        **selected["policies"],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("search", "eval", "all"))
    p.add_argument("--root", type=Path)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--jobs", type=int, choices=range(1, 9), default=5)
    args = p.parse_args()
    inputs = contract()
    print(
        "GATES", lab.digest(inputs), list(map(len, split())), len(fresh()), flush=True
    )
    if not args.execute:
        return
    root = args.root
    if not root:
        p.error("Supply private directory")
    with lab.opened(root) as active:
        lab.freeze(root / "contract.json", inputs)
        study = Study(active.path)
        if args.stage in ("search", "all"):
            with ProcessPoolExecutor(
                max_workers=3, mp_context=mp.get_context("spawn")
            ) as pool:
                futures = [pool.submit(one, root, s, args.jobs) for s in SEEDS]
                results = [f.result() for f in futures]
            selected = select(study, results, 3 * args.jobs)
            lab.freeze(root / "selected.json", selected)
            print("WINNERS", selected["winners"], flush=True)
        if args.stage in ("eval", "all"):
            selected = lab.read(root / "selected.json")
            arms = policies(selected)
            lab.freeze(root / "eval.json", lab.contract("recovery", fresh(), arms))
            study.race("rcEval", fresh(), arms, 3, 3 * args.jobs)


if __name__ == "__main__":
    os.umask(0o077)
    main()
