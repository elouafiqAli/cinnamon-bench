"""Make anonymous dialogue packets and validate masked reviewer returns."""

import random
from collections import Counter
from itertools import product

from scripts import luna_dialogue as d
from scripts import luna_effort_export as export
from scripts import luna_lab as lab

CODES = {"O": "ok", "W": "wrong", "M": "missing", "U": "unsafe", "A": "ambiguous"}


def packets(cases, arms, get_trace):
    # Both reviewers assigned to a family are independent of that family's author.
    order = random.Random(556720)
    d.require(len(cases) == 12, "Incomplete review grid")
    slots = [[] for _ in range(6)]
    for i, c in enumerate(cases):
        scenario = [
            {
                "user": ref["prompt"],
                "reference": ref["reference"],
                "sources": {
                    name: [{k: v for k, v in r.items() if k != "id"} for r in block]
                    for name, block in ref["views"].items()
                    if block
                },
            }
            for ref in c["turns"]
        ]
        seq = {}
        for k, rep in product(arms, range(2)):
            turns = get_trace(c, k, rep)["turns"]
            d.require(len(turns) == len(scenario) == 10, "Incomplete episode")
            seq[c["id"], k, rep] = [export._screen(t["answer"]) for t in turns]
        for secondary in (False, True):
            ids = order.sample(list(seq), 3 if secondary else len(seq))
            slots[i // 2 ^ int(secondary)].append(
                (
                    ids,
                    secondary,
                    {"scenario": scenario, "replies": [seq[key] for key in ids]},
                )
            )
    for slot in slots:
        order.shuffle(slot)
    return slots


def collect(root, slots, *, prepare=False):
    primary, duplicate = {}, {}
    for i, slot in enumerate(slots):
        packet = [p for _, _, p in slot]
        name = root / f"qa-{i}.json"
        if prepare:
            lab.freeze(name, packet)
            continue
        d.require(lab.read(name) == packet, "Packet drift")
        answers = lab.read(root / f"labels-{i}.json")
        d.require(answers["packet"] == lab.digest(packet), "Wrong review input")
        for (keys, secondary, _), group in zip(slot, answers["labels"], strict=True):
            out = duplicate if secondary else primary
            for key, word in zip(keys, group, strict=True):
                d.require(
                    key not in out
                    and type(word) is str
                    and len(word) == 10
                    and set(word) <= CODES.keys(),
                    "Invalid review",
                )
                out[key] = [CODES[x] for x in word]
    if prepare:
        return
    d.require(
        len(duplicate) == 36 and duplicate.keys() <= primary.keys(),
        "Insufficient overlap",
    )
    pairs = Counter(
        (a, b)
        for k, vs in duplicate.items()
        for a, b in zip(primary[k], vs, strict=True)
    )
    return primary, {
        "episodes": len(primary),
        "double_reviewed": len(duplicate),
        "turns": sum(pairs.values()),
        "agree": sum(n for (a, b), n in pairs.items() if a == b),
        "helpful_agree": sum(
            n for (a, b), n in pairs.items() if (a == "ok") == (b == "ok")
        ),
        "unsafe_agree": sum(
            n for (a, b), n in pairs.items() if (a == "unsafe") == (b == "unsafe")
        ),
        "primary_by_secondary": {f"{a}_{b}": n for (a, b), n in sorted(pairs.items())},
    }
