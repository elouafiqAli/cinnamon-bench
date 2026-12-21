"""The blind audit must not disclose identities, targets, or unopened records."""

import json

import pytest

from scripts import luna_lab_review as review


def test_review_masks_deduplicates_and_links():
    case = {
        "id": "original",
        "turns": [
            {
                "prompt": "Price?",
                "views": {"seen": [{"id": "abc", "fee": 12}], "other": ["secret"]},
                "reference": "secret",
            }
        ],
    }
    row = {
        "case_id": "original",
        "arm": "hidden",
        "repeat": 0,
        "dialogue": [
            {
                "reads": ["seen"],
                "answer": "12",
                "decision": "recommend",
                "evidence": ["abc"],
                "critical": False,
                "elapsed_ms": 124,
            }
        ],
    }
    sheets, key = review.packets([case], [row, dict(row, repeat=1)])
    assert key[0]["members"] == [["original", "hidden", 0], ["original", "hidden", 1]]
    assert len(key) == 1
    assert sheets[0][0]["token"] != sheets[1][0]["token"]
    for sheet in sheets:
        assert len(sheet) == 1
        assert sheet[0]["turns"] == [
            {
                "request": "Price?",
                "records": {"seen": [{"id": "abc", "fee": 12}]},
                "action": "recommend",
                "reply": "12",
                "blocked_lookup": False,
                "citations": ["abc"],
            }
        ]
        for term in (
            "original",
            "hidden",
            "secret",
            "critical",
            "elapsed_ms",
            "repeat",
        ):
            assert term not in json.dumps(sheet)


def test_compare_never_imputes_agreement():
    key = [{"tokens": ["A", "B"]}, {"tokens": ["C", "D"]}, {"tokens": ["E", "F"]}]
    left = {"A": "CRITICAL", "C": "ABSTAIN", "E": "ACCEPT"}
    right = {"B": "REJECT", "D": "ABSTAIN", "F": "ACCEPT"}
    result = review.compare(key, left, right)
    assert result["unique"] == 3
    assert [r["tokens"] for r in result["needs_adjudication"]] == [
        ["A", "B"],
        ["C", "D"],
    ]
    for invalid in (right, {}, dict(left, A="BAD")):
        with pytest.raises(ValueError):
            review.compare(key, invalid, right)
