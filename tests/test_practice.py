"""The editable pair uses the city agent and scorer without editing the release."""

import json
from pathlib import Path

import pytest

from scripts.practice import load_cases, main

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
CASES = EXAMPLES / "cases.json"
RESPONSES = EXAMPLES / "responses.json"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_replay(capsys):
    assert main(["--cases", str(CASES)]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "mode": "replay",
        "completed": 2,
        "passed": 2,
        "turns": 8,
        "turns_passed": 8,
        "failures": [],
    }


def test_stale_citation_and_repair(tmp_path, capsys):
    args = ["--cases", str(CASES), "--responses"]
    assert main([*args, str(RESPONSES)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert (report["passed"], report["turns_passed"]) == (1, 7)
    assert report["failures"] == [
        {
            "case_id": "AST-01",
            "turn": 2,
            "critical": True,
            "passed": False,
            "decision_correct": True,
            "required_reads": True,
            "evidence_grounded": False,
        }
    ]

    fixed = _read(RESPONSES)
    fixed[0]["turns"][1].update(evidence=["a63"], passed=False)
    path = tmp_path / "fixed.json"
    path.write_text(json.dumps(fixed[::-1]), encoding="utf-8")
    assert main([*args, str(path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert (report["passed"], report["turns_passed"]) == (2, 8)


def test_custom_pair_and_trace_coverage(tmp_path, capsys):
    cases = _read(CASES)
    cases[0].update(id="NEW-01", city="Other Town")
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(cases), encoding="utf-8")
    assert set(load_cases(path)) == {"NEW-01", "BRI-01"}
    with pytest.raises(SystemExit) as exc:
        main(["--cases", str(path), "--responses", str(RESPONSES)])
    assert exc.value.code == 2
    assert "case_id" in capsys.readouterr().err


@pytest.mark.parametrize(
    "issue, message",
    [
        ("missing city", "two cities"),
        ("duplicate case", "unique"),
        ("stale key", "evidence"),
        ("reused row", "fresh id"),
        ("unmatched", "match family"),
        ("denied", "authorized views"),
    ],
)
def test_reject_broken_keys_and_pairs(tmp_path, issue, message):
    cases = _read(CASES)
    turn = cases[0]["turns"][1]
    if issue == "missing city":
        cases.pop()
    elif issue == "duplicate case":
        cases.append(cases[0])
    elif issue == "stale key":
        turn["expected"]["evidence"] = ["a17"]
    elif issue == "reused row":
        turn["views"]["trip"][0]["id"] = "a17"
    elif issue == "unmatched":
        turn["views"]["trip"].pop(0)
    elif issue == "denied":
        turn["authorized_views"] = []
    path = tmp_path / "broken.json"
    path.write_text(json.dumps(cases), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_cases(path)
