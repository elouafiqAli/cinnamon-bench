"""Gated paired NOOA runs. A private root holds traces and completed call checkpoints."""

import argparse
import fcntl
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import monotonic

from scripts import four_cases as cases
from scripts import four_score as scoring
from scripts import luna_dialogue as d
from scripts.four_routes import ROUTES, digest, private, request

DATA = cases.DATA.parent
H = d.BASE["H"].system()


def read(path):
    return json.loads(path.read_text())


def put(path, obj):
    if path.exists():
        if read(path) != obj:
            raise ValueError(f"Conflicting artifact {path.name}")
        return
    tmp = path.with_suffix(".tmp")
    with tmp.open("x") as f:
        json.dump(obj, f, ensure_ascii=False, allow_nan=False)
    tmp.rename(path)


GATES = {
    "pilot",
    "parents",
    "search",
    "candidates",
    "selection",
    "missing",
    "helpfulness",
}


def protocol():
    return {
        "data": digest(read_cases()),
        "system": digest(H),
        "routes": {name: r.model for name, r in ROUTES.items()},
    }


def gate_path(root, name):
    if name not in GATES:
        raise ValueError("Unknown gate")
    return private(private(root) / "gates") / (name + ".json")


def freeze(root, name, payload):
    """Record one reviewed decision in the private run root. Never overwrite it."""
    if name == "pilot" and payload != protocol():
        raise ValueError("Study changed")
    if name == "parents" and (
        not isinstance(payload, dict)
        or set(payload) != set(ROUTES)
        or not all(
            isinstance(text, str) and 30 <= len(text) <= 1800 and text.strip() == text
            for text in payload.values()
        )
    ):
        raise ValueError("Each route needs one reviewed guide")
    put(gate_path(root, name), {"payload": payload, "digest": digest([name, payload])})


def gate(root, name):
    path = gate_path(root, name)
    if name == "missing" and not path.exists():
        return {}
    entry = read(path)
    g = entry["payload"]
    if digest([name, g]) != entry["digest"]:
        raise ValueError("Gate changed")
    if name == "pilot" and g != protocol():
        raise ValueError("Study changed")
    return g


def read_cases():
    return {s: cases.load(s) for s in cases.SPLITS}


def play(case, extra, call):
    """Use the exact H adapter. Insert one optional guide ahead of the evidence hint."""
    if not isinstance(extra, str) or len(extra) > 1800:
        raise ValueError("Invalid supplement")

    def dispatch(messages, tools):
        first, *rest = messages
        if first["content"] not in (H, H + d.evidence._HINT):
            raise ValueError("Baseline drift")
        if not extra:
            return call(messages, tools)
        prompt = (
            H
            + "\n\nSupplemental operating guide. Follow the rules above first.\n"
            + extra
            + first["content"][len(H) :]
        )
        return call([{"role": "system", "content": prompt}, *rest], tools)

    return d.play(case, d.BASE["H"], dispatch)


def checkpoint(root, model, label):
    folder = private(root / model / "calls" / label)
    n = 0

    def call(messages, tools=None):
        nonlocal n
        n += 1
        if n > 50:
            raise ValueError("Episode call bound")
        path = folder / f"{n:02}.json"
        signature = digest([model, messages, tools])
        if not path.exists():
            start = monotonic()
            output = request(model, root, label, messages, tools)
            put(
                path,
                {
                    "input": signature,
                    "output": output,
                    "ms": round(1000 * (monotonic() - start)),
                },
            )
        record = read(path)
        if signature != record["input"]:
            raise ValueError("Changed request on resume")
        return record["output"]

    return call


def key(extra, case, repeat):
    return f"{case['split']}-{case['id']}-{repeat}-{digest(extra)[:16]}"


def episode(root, model, extra, case, repeat=1):
    # A proposal can recur in both optimizers. A repeated policy is one observation.
    folder = private(root / model / "locks")
    with (folder / key(extra, case, repeat)).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _episode(root, model, extra, case, repeat)


def _episode(root, model, extra, case, repeat):
    label = key(extra, case, repeat)
    folder = private(root / model / "episodes")
    path = folder / (label + ".json")
    spec = digest([H, model, extra, case, repeat])
    if not path.exists():
        trace = play(case, extra, checkpoint(root, model, label))
        put(path, {"spec": spec, "trace": trace})
    data = read(path)
    if data["spec"] != spec:
        raise ValueError("Changed conditions")
    return scoring.grade(case, data["trace"])


def grid(root, model, policies, split, repeats, jobs):
    from random import Random

    tasks = [
        (text, c, i + 1)
        for i in range(repeats)
        for c in cases.load(split)
        for text in dict.fromkeys(policies.values())
    ]
    Random(4391).shuffle(tasks)

    def one(args):
        try:
            row = episode(root, model, *args)
            return (args[1]["id"], row["passed"], row["critical"], row["units"])
        except (KeyError, ValueError, RuntimeError) as exc:
            return (args[1]["id"], "failed", type(exc).__name__, str(exc)[:70])

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(one, tasks))
    print(model, split, rows, flush=True)
    if any(r[1] == "failed" for r in rows):
        raise RuntimeError("Incomplete panel")


def methods(root, model):
    p = gate(root, "parents")[model]
    return {
        "H": "",
        "P": p,
        **{
            k: read(root / model / (m + ".json"))["behavior"]
            for k, m in (("G", "gepa"), ("M", "mipro"))
        },
    }


def eligible(root, model):
    arms = methods(root, model)
    approved = gate(root, "candidates")[model]
    if approved.get("H") != digest("") or "P" not in approved:
        raise ValueError("No control")
    chosen = {k: arms[k] for k in approved}
    if any(digest(v) != approved[k] for k, v in chosen.items()) or len(
        set(chosen.values())
    ) != len(chosen):
        raise ValueError("Candidates changed")
    return chosen


def finalists(root, model):
    arms = eligible(root, model)
    final = gate(root, "selection")[model]
    k = final["arm"]
    if k == "H" or final["digest"] != digest(arms[k]):
        raise ValueError("Finalist changed")
    return {"H": "", k: arms[k]}


def reviewed(root, model, extra, case):
    label = key(extra, case, 1)
    if not (root / model / "episodes" / (label + ".json")).exists():
        raise ValueError("Missing reviewed episode")
    return episode(root, model, extra, case)


def search(root, model, stage, jobs):
    from scripts.four_search import optimize

    p = gate(root, "parents")[model]
    train = cases.load("train")
    tune = cases.load("tune")

    def rank(c):
        r = reviewed(root, model, p, c)
        return (not r["critical"], r["passed"], r["units"], c["id"])

    train.sort(key=rank)
    parent_grades = [reviewed(root, model, p, c) for c in train + tune]
    if gate(root, "search")[model] != digest(parent_grades):
        raise ValueError("Parent drift")
    prepared = {p}

    def evaluate(text, c):
        if c["split"] == "tune" and text not in prepared:
            # All proposals receive full three-case tuning. Never send tuning traces to a writer.
            grid(root, model, {"candidate": text}, "tune", 1, jobs)
            prepared.add(text)
        return episode(root, model, text, c)

    invoke = checkpoint(root, model, "writer-" + stage)

    def writer(prompt):
        return invoke([{"role": "user", "content": prompt}])

    result = optimize(stage, p, train, tune, evaluate, writer)
    put(root / model / (stage + ".json"), result)
    print(model, stage, result["outcome"], result["selected"], flush=True)


def run(root, model, stage, jobs):
    if stage == "parent":
        p = gate(root, "parents")[model]
        for split in ("train", "tune"):
            grid(root, model, {"P": p}, split, 1, jobs)
    elif stage in ("gepa", "mipro"):
        search(root, model, stage, jobs)
    elif stage == "select":
        grid(root, model, eligible(root, model), "select", 2, jobs)
    elif stage == "fresh":
        grid(root, model, finalists(root, model), "fresh", 2, jobs)
    else:
        raise ValueError("Unknown stage")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("model", choices=ROUTES)
    parser.add_argument(
        "stage", choices=["pilot", "parent", "gepa", "mipro", "select", "fresh"]
    )
    parser.add_argument("--jobs", default=3, type=int, choices=range(1, 9))
    args = parser.parse_args()
    root = private(args.root)
    model = args.model
    stage = args.stage
    if model not in gate(root, "pilot")["routes"]:
        raise ValueError("Unavailable model")
    if stage == "pilot":
        grid(root, model, {"H": ""}, "train", 1, args.jobs)
    else:
        run(root, model, stage, args.jobs)


if __name__ == "__main__":
    os.umask(0o077)
    main()
