"""Shuffle complete, matched fresh conversations for offline, blinded review.

Send only packets.jsonl and a blank copy of labels.jsonl to each reviewer.
For each side independently, replace every null in helpful with a boolean in
turn order. True means the answer addresses the actual request, preserves prior
constraints, agrees with the facts and gives appropriate clarification or next
steps. Allow equivalent phrasing. Mark missing or misleading answers false.
Retain key.json and binding.json together privately for aggregation.
"""

import argparse
import json
import os
import re
from pathlib import Path
from secrets import SystemRandom

from scripts import four_run as run

IDENTITY = re.compile(
    r"\b(?:glimmer|ember|inkling|nemo(?:chonk)?|muse|mistral|gepa|mipro(?:v2)?)\b",
    re.IGNORECASE,
)


def _answers(root, model, case, repeat, extra):
    label = run.key(extra, case, repeat)
    data = run.read(root / model / "episodes" / (label + ".json"))
    if data["spec"] != run.digest([run.H, model, extra, case, repeat]):
        raise ValueError("Trace conditions changed")
    answers = []
    for ref, turn in zip(case["turns"], data["trace"]["turns"], strict=True):
        if ref["prompt"] != turn["prompt"] or not isinstance(turn["answer"], str):
            raise ValueError("Missing or mismatched turn")
        answers.append(turn["answer"])
    return answers


def _turns(root, model, case, repeat, left, right):
    a, b = [_answers(root, model, case, repeat, extra) for extra in (left, right)]
    return [
        {"prompt": t["prompt"], "reference": t["reference"], "A": x, "B": y}
        for t, x, y in zip(case["turns"], a, b, strict=True)
    ]


def export(root, out, *, observed=False):
    from scripts.four_analyze import absent

    """Build the entire panel before opening any output. Never resume a run."""
    root = run.private(root)
    if set(run.gate(root, "pilot")["routes"]) != set(run.ROUTES):
        raise ValueError("Unavailable route")
    cases = run.cases.load("fresh")
    rng = SystemRandom()
    pairs = []
    n = len(cases) * len(run.ROUTES) * 2
    for model in run.ROUTES:
        arms = run.finalists(root, model)
        missing = absent(root, model, arms) if observed else []
        n -= len(missing)
        for case in cases:
            for repeat in (1, 2):
                if any(
                    case["id"] == k["case"] and repeat == k["repeat"] for k in missing
                ):
                    continue
                a, b = rng.sample(list(arms), 2)
                turns = _turns(root, model, case, repeat, arms[a], arms[b])
                if len(turns) != 5 or IDENTITY.search(json.dumps(turns)):
                    raise ValueError("Wrong length or identity in visible text")
                key = {
                    "model": model,
                    "case": case["id"],
                    "repeat": repeat,
                    "A": a,
                    "B": b,
                }
                pairs.append((turns, key))
    if len(pairs) != n or len({c["id"] for c in cases}) != 6:
        raise ValueError("Incomplete panel")
    rng.shuffle(pairs)
    folder = run.private(out)
    if any(folder.iterdir()):
        raise ValueError("Use an empty review directory")
    with (
        (folder / "packets.jsonl").open("x") as p,
        (folder / "labels.jsonl").open("x") as l,
    ):
        keys = []
        for i, (turns, key) in enumerate(pairs, 1):
            print(json.dumps({"pair": i, "turns": turns}, ensure_ascii=False), file=p)
            blank = {k: [None] * 5 for k in "AB"}
            print(json.dumps({"pair": i, "helpful": blank}), file=l)
            keys.append(dict(pair=i, **key))
    run.put(folder / "key.json", keys)
    # The random assignment cannot be recovered from two identical replies.
    packets = (folder / "packets.jsonl").read_text()
    run.put(folder / "binding.json", run.digest([keys, packets]))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--observed",
        action="store_true",
        help="Verify and exclude unserved pairs from the reviewed incident record.",
    )
    args = parser.parse_args()
    export(args.root, args.out, observed=args.observed)
