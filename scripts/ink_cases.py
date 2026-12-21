"""Frozen fresh panel for the Inkling progressive evaluation."""

import json
from pathlib import Path

from cinnamon_bench.cases import unique_fields

DATA = Path(__file__).resolve().parents[1] / "research/inkling/cases.jsonl"


def load():
    rows = [
        json.loads(line, object_pairs_hook=unique_fields)
        for line in DATA.read_text().splitlines()
    ]
    if [r["id"] for r in rows] != [f"I{n:02}" for n in range(1, 9)] or any(
        r["split"] != "fresh" or len(r["turns"]) != 5 for r in rows
    ):
        raise ValueError("Expected eight complete fresh situations")
    return rows
