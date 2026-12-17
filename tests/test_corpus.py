import csv
import json
from collections import Counter
from pathlib import Path

from cinnamon_bench.cases import DECISIONS, panel

ROOT = Path(__file__).resolve().parents[1]


def test_corpus_examples_match_the_source_turns():
    local = json.loads((ROOT / "docs/data/local/cases.json").read_bytes())
    cases = {case["id"]: case for case in panel() + local}
    with (ROOT / "corpus/turns.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len({(r["case_id"], r["turn"]) for r in rows}) == len(rows)
    coverage = Counter()
    for row in rows:
        assert set(row) == {"case_id", "turn", "goal", "fact", "action", "check"}
        assert all(value.strip() for value in row.values())
        case = cases[row["case_id"]]
        number = int(row["turn"])
        assert 1 <= number <= len(case["turns"])
        assert row["action"] == case["turns"][number - 1]["expected"]["decision"]
        coverage[case["city"], row["action"]] += 1
    assert coverage == {
        (city, move): 1 for city in ("Chicago", "Philadelphia") for move in DECISIONS
    }
