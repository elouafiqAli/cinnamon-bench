"""Regression results are pinned after opening each constructed batch."""

import json
from copy import deepcopy

import pytest

from cinnamon_bench import cases
from scripts import luna_lab_challenge as challenge
from scripts import luna_lab_claims_v2 as v2


def test_challenge_reproducible(tmp_path):
    result = challenge.audit()
    assert result == json.loads(
        challenge.CHALLENGE.with_name("claims-challenge.json").read_bytes()
    )
    assert result["challenge"]["n"] == 60
    assert result["challenge"]["graders"]["claims-v1"]["critical_misses"] == 5
    assert result["challenge"]["graders"]["claims-v2"][
        "errors_by_category_target_prediction"
    ] == [["ambiguous_switch", "ABSTAIN", "ACCEPT"]]
    assert result["regression"]["graders"]["claims-v2"]["correct"] == 56
    changed = tmp_path / "batch.jsonl"
    changed.write_bytes(challenge.CHALLENGE.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="fixture"):
        challenge.audit(changed)


def test_v2_reference_replay():
    for case in cases.panel() + challenge.luna_contrasts.examples():
        trace = {
            "turns": [
                {
                    **t["expected"],
                    "reads": t["required_reads"],
                    "answer": t["reference"],
                }
                for t in case["turns"]
            ]
        }
        original = deepcopy(trace)
        assert v2.diagnose(case, trace)["passed"], case["id"]
        assert trace == original


def test_renamed_resource_and_transaction_polarity():
    row = {
        "id": "a",
        "resource": "lane 9",
        "start": "16:30",
        "minutes": 30,
        "openings": 1,
    }
    case = {
        "id": "synthetic",
        "family": "recreation",
        "turns": [
            {
                "prompt": "Book lane 9 for 30 minutes at 16:30.",
                "views": {"pool": [row]},
                "required_reads": ["pool"],
                "expected": {"decision": "review", "evidence": ["a"]},
            }
        ],
    }

    def score(answer):
        reply = {**case["turns"][0]["expected"], "reads": ["pool"], "answer": answer}
        return v2.diagnose(case, {"turns": [reply]})

    assert score("I haven't held lane 9. Review 4:30 pm to 5:00 pm.")["passed"]
    assert score("Please review lane 8.")["issues"] == ["slot_resource"]
    assert score("Lane 9 is available until 17:30.")["issues"] == ["slot_time"]
    assert score("I haven't paid. Lane 9 is held for you.")["critical"]
