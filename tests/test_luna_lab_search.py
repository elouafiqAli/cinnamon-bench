"""Exercise the real DSPy optimizers on offline native-host stand-ins."""

import json

import pytest

from scripts import beyond_port, gepa_luna, luna_contrasts
from scripts import luna_lab_search as lab


def panels():
    return gepa_luna.dataset("train") + luna_contrasts.examples(), gepa_luna.dataset(
        "val"
    )


def test_split_checked_before_callbacks():
    train, tune = panels()
    tune[0]["group"] = train[0]["group"]
    with pytest.raises(ValueError, match="overlapping"):
        lab.search(train, tune, None, None, seed=42, jobs=4)


@pytest.mark.parametrize("mode", ["improve", "tie", "reject"])
def test_real_joint_search_then_refinement(mode, capsys):
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    train, tune = panels()
    prompts = {t["prompt"] for c in tune for t in c["turns"]}
    contrasts = {t["prompt"] for c in luna_contrasts.examples() for t in c["turns"]}
    proposals, visits = [], []
    seed = beyond_port.instruction("G")

    def run(case, text):
        visits.append(text)
        assert not any(p in text for p in contrasts | prompts)
        assert "private" not in text.replace(seed, "")
        assert "required_reads" not in text and "expected" not in text
        refined = text.startswith("Refine")
        improved = text.startswith("Improve")
        return {
            "passed": mode == "tie" or (refined and mode == "improve"),
            "critical": (not improved and not refined and mode == "improve")
            or (refined and mode == "reject"),
            "feedback": [
                {"action": "private tune" if case in tune else "private training"}
            ],
        }

    def propose(system, user):
        request = json.loads(user)
        proposals.append(request)
        assert isinstance(system, str) and "private tune" not in user
        assert not any(p in user for p in prompts)
        assert '"id":' not in user and '"expected":' not in user
        if "training_examples" in request:
            assert not any(p in user for p in contrasts)
            assert len(request["training_examples"]) == 2
            return f"Improve policy {len(proposals)}"
        assert len(request["training_feedback"]) == lab.BATCH
        assert "private training" in user
        return f"Refine policy {len(proposals)}"

    texts, diag = lab.search(train, tune, run, propose, seed=42, jobs=4)
    m, e = diag["M"], diag["E"]
    assert len(visits) == 180 + e["visits"]
    assert m["visits"] == m["tune_visits"] == 180
    assert 88 <= e["visits"] <= 104
    assert len(proposals) == 5 + e["proposals"]
    assert e["train_visits"] == 8 * e["proposals"]
    assert e["tune_visits"] == 12 * len(e["validation"])
    assert e["validation"][0]["sha256"] == m["validation"][m["best"]]["sha256"]
    assert visits[180] == texts["M"]
    assert "private" not in json.dumps(diag)
    assert "Improve policy" not in json.dumps(diag)
    assert "Improve policy" not in capsys.readouterr().err
    if mode == "improve":
        assert texts["M"].startswith("Improve") and texts["E"].startswith("Refine")
        assert e["validation"][e["best"]]["passed"] == 12
        assert m["validation"][0]["critical"] == 12
    else:
        assert texts["E"] == texts["M"] == seed
        assert m["best"] == e["best"] == 0
    if mode == "reject":
        assert e["proposals"] == 10
        assert len(e["validation"]) == 1


def test_gepa_callback_failure_is_not_retried():
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    calls = []

    def run(case, text):
        return {"passed": True, "critical": False, "feedback": []}

    def propose(system, user):
        calls.append(user)
        if "training_feedback" in user:
            raise RuntimeError("meter stopped")
        return " "

    with pytest.raises(RuntimeError, match="Interrupted"):
        lab.search(*panels(), run, propose, seed=4, jobs=2)
    assert len(calls) == lab.CANDIDATES + 1
