"""Aggregate locked, blinded reviews as a secondary endpoint."""

import argparse
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from scripts.four_routes import ROUTES, digest
from scripts.four_run import cases, gate, read


def planned(root):
    missing = gate(root, "missing")
    situations = {c["id"] for c in cases.load("fresh")}
    return set(product(ROUTES, situations, [1, 2])) - {
        (m, row["case"], row["repeat"]) for m, rows in missing.items() for row in rows
    }


def load_labels(root, paths):
    labels = {}
    for path in paths:
        for line in path.read_text().splitlines():
            x = json.loads(line)
            i = x["pair"]
            if type(i) is not int or i in labels or set(x["helpful"]) != {"A", "B"}:
                raise ValueError("Duplicate or malformed rating")
            for flags in x["helpful"].values():
                if (
                    not isinstance(flags, list)
                    or len(flags) != 5
                    or any(type(v) is not bool for v in flags)
                ):
                    raise ValueError("Missing helpfulness rating")
            labels[i] = x["helpful"]
    if set(labels) != set(range(1, 1 + len(planned(root)))):
        raise ValueError("Missing pair")
    return labels


def aggregate(root, key, one, two):
    selected = gate(root, "selection")
    if (
        len(key) != len(planned(root))
        or {k["pair"] for k in key} != set(one)
        or set(one) != set(two)
        or {(k["model"], k["case"], k["repeat"]) for k in key} != planned(root)
    ):
        raise ValueError("Incomplete key")
    counts = defaultdict(lambda: defaultdict(Counter))
    for k in key:
        model = k["model"]
        pair = k["pair"]
        if {k["A"], k["B"]} != {"H", selected[model]["arm"]}:
            raise ValueError("Wrong arm")
        for side in ("A", "B"):
            a, b = one[pair][side], two[pair][side]
            row = counts[model][k[side]]
            row["turns"] += 5
            row["episodes"] += 1
            row["both_helpful"] += sum(x and y for x, y in zip(a, b, strict=True))
            row["all_five"] += int(all(a) and all(b))
            row["disagree"] += sum(x != y for x, y in zip(a, b, strict=True))
            row["both_unhelpful"] += sum(
                not x and not y for x, y in zip(a, b, strict=True)
            )
    return {"labels_sha256": [digest(one), digest(two)], "by_route": counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("key", type=Path)
    parser.add_argument("--one", nargs="+", type=Path, required=True)
    parser.add_argument("--two", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    first, second = load_labels(args.root, args.one), load_labels(args.root, args.two)
    print(json.dumps(aggregate(args.root, read(args.key), first, second), indent=2))
