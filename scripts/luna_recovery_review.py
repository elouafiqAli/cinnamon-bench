"""Anonymous independent spot checks on a fixed sample within each request."""

from collections import Counter
from math import ceil
from random import Random

from scripts import luna_lab as lab
from scripts import luna_recovery_run as run

LABELS = {"ok", "wrong", "missing", "unsafe", "ambiguous"}


def sources(rows, skill):
    bank = {
        tuple((t["prompt"], t["reference"]) for t in c["turns"]): [
            run.search._visible(t) for t in c["turns"]
        ]
        for c in run.fresh()
        if c["skill"] == skill and c["render"] == 0
    }
    return [bank[tuple(zip(r["request"], r["reference"], strict=True))] for r in rows]


def sample(rows, skill):
    rng = Random("second-reader-295-" + skill)
    indices = [
        rng.sample(range(len(r["answers"])), ceil(len(r["answers"]) / 5)) for r in rows
    ]
    packets = [
        {**r, "answers": [r["answers"][i] for i in chosen]}
        for r, chosen in zip(rows, indices, strict=True)
    ]
    return packets, indices


def agreement(rows, skill, first, packets, second):
    expected, indices = sample(rows, skill)
    run.require(expected == packets, "Different second packet")
    matrix = Counter()
    for row, field, chosen, values in zip(rows, first, indices, second, strict=True):
        run.require(len(row["answers"]) == len(field), "Short first review")
        for i, label in zip(chosen, values, strict=True):
            run.require(label in LABELS and field[i] in LABELS, "Unknown label")
            matrix[field[i], label] += 1
    return {
        "n": matrix.total(),
        "exact": sum(v for (a, b), v in matrix.items() if a == b),
        "pass_agreement": sum(
            v for (a, b), v in matrix.items() if (a == "ok") == (b == "ok")
        ),
        "first_ok": sum(v for (a, _), v in matrix.items() if a == "ok"),
        "second_ok": sum(v for (_, b), v in matrix.items() if b == "ok"),
        "first_then_second": {f"{a}-{b}": n for (a, b), n in sorted(matrix.items())},
    }


def audit(root):
    data = {}
    for skill in sorted({c["skill"] for c in run.fresh()}):
        rows, first, packets, second = (
            lab.read(root / f"{k}-{skill}.json")
            for k in ("qa", "labels", "spot", "second")
        )
        data[skill] = agreement(rows, skill, first, packets, second)
    return data
