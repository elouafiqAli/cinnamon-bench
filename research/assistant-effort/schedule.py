"""Randomize independent pairs, balancing order in each city and condition."""

import json
import random
from collections import defaultdict
from pathlib import Path

SEED = 41267


def schedule():
    cards = list(
        map(
            json.loads, Path(__file__).with_name("cards.jsonl").read_text().splitlines()
        )
    )
    assert len(cards) == len({c["id"] for c in cards}) == 48
    blocks = defaultdict(list)
    rng = random.Random(SEED)
    for c in cards:
        blocks[c["city"], c["condition"]].append(c)
    plan = []
    assert len(blocks) == 6
    for block in blocks.values():
        assert len(block) == 8
        rng.shuffle(block)
        plan.extend((c, "AB" if i < 4 else "BA") for i, c in enumerate(block))
    rng.shuffle(plan)
    return plan
