"""Short, disjoint consumer dialogues for paired NOOA adaptation."""

import json
from pathlib import Path

from cinnamon_bench import cases

DATA = Path(__file__).resolve().parents[1] / "research/four-models/cases.jsonl"
SPLITS = {"train": 3, "tune": 3, "select": 2, "fresh": 6}


def load(split):
    if split not in SPLITS:
        raise ValueError("Unknown four-model split")
    panel = [
        c
        for line in DATA.read_text().splitlines()
        if (c := json.loads(line, object_pairs_hook=cases.unique_fields))["split"]
        == split
    ]
    if len(panel) != SPLITS[split]:
        raise ValueError("Incomplete panel")
    return panel
