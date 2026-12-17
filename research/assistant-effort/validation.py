"""Generate the independent solvability review without conditions or answer keys."""

import csv
import hashlib
import json
import random
from collections import Counter

from design import design
from pilot import load, read


def packets(cards):
    cases, _, _ = load()
    local = read("local/records.json")
    out = []
    for card in cards:
        t = cases[card["source_case"]]["turns"][card["snapshot_turn"] - 1]
        if "focus" in t:
            world = local[card["city"]][t["anchor_id"]]
            views = {
                k: [r for r in world[k] if r["place_id"] == t["focus"]]
                for k in ["availability", "trip"]
            }
        else:
            views = t["views"]
        code = hashlib.sha256(card["id"].encode()).hexdigest()[:8]
        out.append({"code": code, "dialogue": card["dialogue"], "records": views})
    random.Random(839).shuffle(out)
    return out


def verify(file):
    cards = design()
    answers = {
        hashlib.sha256(c["id"].encode()).hexdigest()[:8]: "ask"
        if c["condition"] == "missing"
        else "known"
        for c in cards
    }
    with open(file) as f:
        rows = list(csv.DictReader(f))
    assert (
        len(rows) == len(answers) == 48
        and {r["code"]: r["verdict"] for r in rows} == answers
    )
    return Counter(answers.values())


if __name__ == "__main__":
    for item in packets(design()):
        print(json.dumps(item, ensure_ascii=False))
