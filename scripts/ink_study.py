"""Private, resumable Inkling agent study. No inference on import or during analysis."""

import argparse
import fcntl
import os
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean
from threading import Lock

from scripts import (
    four_cases,
    four_score,
)
from scripts import ink_agent as agent
from scripts import ink_native as native
from scripts import ink_search as search
from scripts.four_routes import digest, private
from scripts.four_run import put, read
from scripts.ink_prefix import progressive

PILOT = {
    "U": ("H", ""),
    "H": ("H", ""),
    "A": ("seven", agent.SEED),
    "D": ("single", agent.SEED),
}
LOCKS = [Lock() for _ in range(61)]


def rank(rows):
    return [
        -sum(g["critical"] for g in rows),
        sum(g["passed"] for g in rows),
        sum(search.prefix(g) for g in rows),
        sum(g["units"] for g in rows),
    ]


def identity(path):
    return digest([path, native.BASE, native.SEED, native.EFFORT, native.LIMIT])


class Study:
    def __init__(self, root, generate, model, jobs=6):
        self.root, self.generate, self.model, self.jobs = (
            private(root),
            generate,
            model,
            jobs,
        )
        private(root / "calls")
        private(root / "episodes")

    def episode(self, arm, spec, case, verify=False):
        mode, text = spec
        base = arm == "U"
        sig = digest([self.model, base, mode, text, case])
        label = case["id"] + "-" + sig[:18]
        path = self.root / "episodes" / (label + ".json")
        with (
            LOCKS[int(sig[:8], 16) % len(LOCKS)],
            (self.root / "episodes" / (label + ".lock")).open("a") as guard,
        ):
            fcntl.flock(guard, fcntl.LOCK_EX)
            if not path.exists() or verify:
                invoke = native.checkpoint(
                    self.root,
                    label,
                    self.model,
                    None if verify else self.generate,
                    base=base,
                )
                trace = agent.play(case, mode, text, invoke)
                files = sorted((self.root / "calls" / label).glob("*.json"))
                calls = [read(f) for f in files]
                if verify:
                    saved = read(path)
                    for t, old in zip(
                        trace["turns"], saved["trace"]["turns"], strict=True
                    ):
                        t["latency_ms"] = old["latency_ms"]
                grade = four_score.grade(case, trace)
                for t, g in zip(
                    trace["turns"], grade["breakdown"]["turns"], strict=True
                ):
                    g["observations"] = (
                        f"Chose {t['decision']}, read {', '.join(t['reads']) or 'nothing'}, cited {len(t['evidence'])} rows, made {g['invalid_calls']} invalid calls."
                    )
                put(
                    path,
                    {
                        "spec": sig,
                        "label": label,
                        "case": case["id"],
                        "trace": trace,
                        "grade": grade,
                        "usd": sum(c["usd"] for c in calls),
                        "ms": sum(c["ms"] for c in calls),
                        "calls": len(calls),
                    },
                )
            row = read(path)
            if row["spec"] != sig:
                raise ValueError("Episode cache mismatch")
        return {**row, "arm": arm}

    def grid(self, arms, cases, verify=False):
        tasks = [(k, v, c) for k, v in arms.items() for c in cases]
        random.Random(1701).shuffle(tasks)

        def task(triple):
            return self.episode(*triple, verify=verify)

        with ThreadPoolExecutor(self.jobs) as pool:
            rows = list(pool.map(task, tasks))
        table = {}
        for k, (mode, text) in arms.items():
            results = sorted(
                (row for row in rows if row["arm"] == k), key=lambda r: r["case"]
            )
            grades = [r["grade"] for r in results]
            table[k] = {
                **progressive(grades),
                "label": k,
                "mode": mode,
                "rank": rank(grades),
                "guide": text,
                "usd": sum(r["usd"] for r in results),
                "calls": sum(r["calls"] for r in results),
                "mean_s": mean(r["ms"] for r in results) / 1000,
                **{
                    field: sum(g["breakdown"][field] for g in grades)
                    for field in (
                        "invalid_calls",
                        "invalid_turns",
                        "turn_passes",
                        "follow_through",
                        "clarification_pairs",
                        "unnecessary",
                        "returned",
                        "returns",
                    )
                },
            }
        return {"arms": table, "episodes": rows}

    def pilot(self):
        data = self.grid(PILOT, four_cases.load("train"))
        put(self.root / "pilot.json", data)
        for arm, x in data["arms"].items():
            print(arm, x["rank"], x["invalid_turns"], x["turn_passes"], flush=True)

    def compilation(self, arm, *, editing=True):
        from scripts import ink_writer

        patching = arm == "compose"
        if patching:
            arm = "GM"
            if read(self.root / "edit-GM.json")["best_child"] is not None:
                raise ValueError("Only retry a duplicate composition")
        tag = ("patch-" if patching else "edit-" if editing else "") + arm
        method, seed = {"G": ("gepa", 19), "M": ("mipro", 23), "GM": ("mipro", 29)}[arm]
        pilot = read(self.root / "pilot.json")
        if self.grid(PILOT, four_cases.load("train"), True) != pilot:
            raise ValueError("Training replay changed")
        design = max(("A", "D"), key=lambda k: pilot["arms"][k]["rank"])
        mode, start = PILOT[design]
        if arm == "GM":
            g = read(self.root / ("edit-G.json" if editing else "G.json"))
            review = read(self.root / "approved-G.json")
            if (
                review["digest"] != digest(g)
                or review["index"] != g["best_child"]
                or review["index"] is None
            ):
                raise ValueError("Review the GEPA child before composing")
            start = g["candidates"][review["index"]]["behavior"]
        train = four_cases.load("train")
        tune = four_cases.load("tune")
        rows = self.grid({"parent": (mode, start)}, train + tune)
        grades = {r["case"]: r["grade"] for r in rows["episodes"]}
        train.sort(key=lambda c: (rank([grades[c["id"]]]), c["id"]))
        prepared = {start}

        def evaluate(text, c):
            if c["split"] == "tune" and text not in prepared:
                self.grid({"candidate": (mode, text)}, tune)
                prepared.add(text)
            return self.episode("candidate", (mode, text), c)["grade"]

        writer = native.checkpoint(
            self.root, "writer-" + tag, self.model, self.generate
        )

        def write(prompt):
            # The action adapter also writes the guide. No external teacher.
            if patching:
                return ink_writer.patch(writer, prompt)
            if editing:
                return ink_writer.propose(writer, prompt)
            return writer([{"role": "user", "content": prompt}])

        result = search.optimize(
            method,
            start,
            train,
            tune,
            evaluate,
            write,
            seed,
            contract=agent.contract(mode),
        )
        result.update(arm=arm, mode=mode, parent=design if arm != "GM" else "G")
        put(self.root / (tag + ".json"), result)
        print(
            arm,
            result["selected"],
            result["best_child"],
            [r["rank"] for r in result["candidates"]],
            flush=True,
        )


def runtime_binding(root):
    from scripts import four_search, ink_cases

    return {
        "source": {
            m.__name__: digest(Path(m.__file__).read_text())
            for m in (
                agent,
                native,
                agent.live,
                agent.agent,
                agent.experiment,
                four_score,
                search,
                four_search,
            )
        },
        "inputs": digest(
            [four_cases.load(k) for k in ("train", "tune", "select")]
            + [ink_cases.load()]
        ),
        "sampler": read(root / "identity.json")["digest"],
    }


def main():
    from scripts import ink_eval

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument(
        "stage",
        choices=[
            "pilot",
            "verify",
            "G",
            "M",
            "GM",
            "plain-G",
            "plain-M",
            "compose",
            "review-g",
            "review",
            "select",
            "fresh",
            "replay",
        ],
    )
    parser.add_argument("--jobs", type=int, default=6, choices=range(1, 13))
    parser.add_argument("--approve", help="Digest of the reviewed search manifest")
    args = parser.parse_args()
    root = private(args.root)
    if args.stage in ("verify", "review-g", "review", "replay"):
        info = read(root / "identity.json")
        study = Study(root, None, info["digest"], args.jobs)
        data = study.grid(PILOT, four_cases.load("train"), True)
        if data != read(root / "pilot.json"):
            raise ValueError("Pilot changed")
        if args.stage != "verify":
            ink_eval.stage(study, args.stage, args.approve)
    else:
        path = os.environ["INKLING_SAMPLER_PATH"]
        put(root / "identity.json", {"digest": identity(path)})
        with native.session(path) as generate:
            study = Study(root, generate, identity(path), args.jobs)
            if args.stage == "pilot":
                study.pilot()
            elif args.stage in ("select", "fresh"):
                ink_eval.stage(study, args.stage)
            else:
                put(root / "runtime.json", runtime_binding(root))
                study.compilation(
                    args.stage.removeprefix("plain-"),
                    editing=not args.stage.startswith("plain-"),
                )


if __name__ == "__main__":
    os.umask(0o077)
    main()
