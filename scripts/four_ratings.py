"""Aggregate locked, blinded reviews as a secondary endpoint."""

import argparse
import json
import os
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from scripts import four_blind as blind
from scripts import four_run as run
from scripts.four_routes import ROUTES, digest
from scripts.four_run import cases, gate, read


def planned(root):
    missing = gate(root, "missing")
    situations = {c["id"] for c in cases.load("fresh")}
    return set(product(ROUTES, situations, [1, 2])) - {
        (m, row["case"], row["repeat"]) for m, rows in missing.items() for row in rows
    }


class _Labels(dict):
    """Keep file provenance out of the JSON label digest."""

    def __init__(self):
        super().__init__()
        self.paths = set()
        self.files = set()


def load_labels(root, paths):
    labels = _Labels()
    for path in paths:
        path = path.resolve(strict=True)
        with path.open() as f:
            st = os.fstat(f.fileno())
            identity = (st.st_dev, st.st_ino)
            if path in labels.paths or identity in labels.files:
                raise ValueError("Duplicate reviewer shard")
            labels.paths.add(path)
            labels.files.add(identity)
            lines = f.read().splitlines()
        for line in lines:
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


def _verify_panel(root, folder, key):
    expected = planned(root)
    if (
        len(key) != len(expected)
        or any(type(k["pair"]) is not int or type(k["repeat"]) is not int for k in key)
        or {k["pair"] for k in key} != set(range(1, len(key) + 1))
        or {(k["model"], k["case"], k["repeat"]) for k in key} != expected
    ):
        raise ValueError("Incomplete key")
    raw = (folder / "packets.jsonl").read_text()
    binding = digest([key, raw])
    if (
        not (folder / "binding.json").is_file()
        or read(folder / "binding.json") != binding
    ):
        raise ValueError("Missing or changed review binding")
    packets = {}
    for line in raw.splitlines():
        row = json.loads(line)
        pair = row["pair"]
        if type(pair) is not int or pair in packets or set(row) != {"pair", "turns"}:
            raise ValueError("Duplicate or malformed packet")
        packets[pair] = row["turns"]
    if set(packets) != {k["pair"] for k in key}:
        raise ValueError("Incomplete packet set")
    fresh = {c["id"]: c for c in cases.load("fresh")}
    arms = {m: run.finalists(root, m) for m in {k["model"] for k in key}}
    for k in key:
        model = k["model"]
        case = fresh[k["case"]]
        if {k["A"], k["B"]} != set(arms[model]):
            raise ValueError("Wrong arm")
        turns = blind._turns(
            root, model, case, k["repeat"], arms[model][k["A"]], arms[model][k["B"]]
        )
        if packets[k["pair"]] != turns:
            raise ValueError("Packet does not match the keyed trace")
    return binding


def aggregate(root, key, one, two, *, folder=None):
    if not all(isinstance(x, _Labels) for x in (one, two)):
        raise ValueError("Load both reviewer passes from shards")
    if one.paths & two.paths or one.files & two.files:
        raise ValueError("Overlapping reviewer shards")
    if set(one) != set(two) or set(one) != {k["pair"] for k in key}:
        raise ValueError("Missing pair")
    binding = _verify_panel(root, folder or root / "mask", key)
    counts = defaultdict(lambda: defaultdict(Counter))
    for k in key:
        model = k["model"]
        pair = k["pair"]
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
    return {
        "binding_sha256": binding,
        "labels_sha256": [digest(one), digest(two)],
        "by_route": counts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("key", type=Path)
    parser.add_argument("--one", nargs="+", type=Path, required=True)
    parser.add_argument("--two", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    first, second = load_labels(args.root, args.one), load_labels(args.root, args.two)
    report = aggregate(args.root, read(args.key), first, second, folder=args.key.parent)
    print(json.dumps(report, indent=2))
