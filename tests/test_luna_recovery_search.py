"""Meter-free regression tests for the actual DSPy search loop."""

import json
import sys
from types import SimpleNamespace

import pytest

from scripts import luna_recovery_search as lab


def example(i):
    return {
        "id": str(i),
        "group": f"group-{i // 2}",
        "turns": [
            {
                "prompt": f"Does this fit {i // 2}?",
                "reference": "yes" if i % 2 else "no",
                "views": {
                    "search": [{"id": "opaque", "available": bool(i % 2)}],
                    "my_reservations": [{"id": "hidden", "secret": "not-authorized"}],
                },
                "authorized_views": ["search"],
                "required_reads": ["search"],
                "expected": {"decision": "recommend" if i % 2 else "unavailable"},
            }
        ],
    }


def panels():
    return [example(i) for i in range(12)], [example(i) for i in range(12, 28)]


def test_preflight_split():
    train, tune = panels()
    tune[0]["group"] = train[0]["group"]
    with pytest.raises(ValueError, match="overlapping"):
        lab.search(train, tune, None, None, seed=42, jobs=3)


def test_demonstrations_exclude_unobserved_rows_and_conflicting_answers():
    train, _ = panels()
    train[1]["turns"][0]["views"] = train[0]["turns"][0]["views"]
    train[2]["turns"][0]["expected"]["decision"] = "refuse"
    assert lab._visible(train[2]["turns"][0]) == {}
    samples = lab._illustrations(train, 42)
    assert samples == lab._illustrations(train, 42)
    for demos in samples:
        for text in demos:
            assert "fit 0?" not in text
            assert "not-authorized" not in text and '"id"' not in text
            assert "observed" in text and "reply" in text


@pytest.mark.parametrize(
    ("score", "passed", "critical"),
    [
        (50, True, False),
        (80, False, False),
        (1, False, True),
        (100, True, True),
        (0.1, False, False),
    ],
)
def test_invalid_scores(score, passed, critical):
    with pytest.raises(ValueError):
        lab._units({"units": score, "passed": passed, "critical": critical})


@pytest.fixture
def stub(monkeypatch):
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    monkeypatch.setitem(
        sys.modules,
        "scripts.luna_recovery_agent",
        SimpleNamespace(
            PROTOCOL="check-contract", CHECK={"function": {"name": "check"}}
        ),
    )


@pytest.mark.parametrize("mode", ["improve", "reject", "tie"])
def test_real_optimizers(mode, stub, capsys):
    train, tune = panels()
    proposals = []
    visits = []

    def run(case, text):
        visits.append(text)
        assert "not-authorized" not in text and "opaque" not in text
        assert all(c["turns"][0]["prompt"] not in text for c in tune)
        grade = (
            100
            if mode == "tie"
            else (100 if mode == "improve" else 0)
            if text.startswith("GEPA ")
            else 97
            if text.startswith("MIPRO ")
            else 0
        )
        return {
            "units": grade,
            "passed": grade >= 97,
            "critical": grade == 0,
            "feedback": {
                "draft": "tune-secret" if case in tune else "training-draft",
                "check": "repaired",
            },
        }

    def propose(system, user):
        request = json.loads(user)
        assert "tune-secret" not in user and "not-authorized" not in user
        assert all(c["turns"][0]["prompt"] not in user for c in tune)
        assert request["protocol"] == "check-contract"
        assert request["tools"][-1]["function"]["name"] == "check"
        proposals.append(user)
        if "training_examples" in request:
            return f"MIPRO {len(proposals)}"
        assert (
            "training-draft" in user and len(request["training_feedback"]) == lab.BATCH
        )
        return f"GEPA {len(proposals)}"

    texts, diag = lab.search(train, tune, run, propose, seed=49, jobs=4)
    m, e = diag["M"], diag["E"]
    assert m["visits"] == 368 and 180 <= e["visits"] <= 204
    assert len(visits) == m["visits"] + e["visits"]
    assert m["proposals"] == 7 and len(proposals) == 7 + e["proposals"]
    assert e["train_visits"] == 2 * lab.BATCH * e["proposals"]
    assert e["validation"][0]["sha256"] == m["validation"][m["best"]]["sha256"]
    assert visits[0] == lab.COMPACT and visits[368] == texts["M"]
    assert "training-draft" not in json.dumps(diag)
    assert "training-draft" not in capsys.readouterr().err
    if mode == "tie":
        assert texts["E"] == texts["M"] == lab.COMPACT
    else:
        assert m["validation"][0]["critical"] == 16
        assert m["validation"][m["best"]]["passed"] == 16
        assert m["validation"][m["best"]]["score"] == 0.97
        if mode == "improve":
            assert texts["E"].startswith("GEPA ")
        else:
            assert texts["E"] == texts["M"]
            assert e["proposals"] == 14 and len(e["validation"]) == 1


def test_proposal_failure_exits_without_retry(stub):
    calls = []

    def propose(system, user):
        calls.append(user)
        if "training_feedback" in user:
            raise RuntimeError("stop")
        return " "

    def run(case, text):
        return {"units": 40, "passed": False, "critical": False, "feedback": []}

    with pytest.raises(RuntimeError, match="Interrupted"):
        lab.search(*panels(), run, propose, seed=42, jobs=3)
    assert len(calls) == lab.CANDIDATES + 1
