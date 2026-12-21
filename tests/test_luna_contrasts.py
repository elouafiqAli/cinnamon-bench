"""Check causal variants and the distinction between action and answer correctness."""

from collections import defaultdict
from copy import deepcopy

import pytest

from cinnamon_bench import agent, cases
from scripts import luna_contrasts as training


def test_groups_change_one_fact_and_shuffle_rows():
    groups = defaultdict(list)
    for c in training.examples():
        groups[c["group"]].append(c["turns"][0])
    assert len(groups) == 3
    for siblings in groups.values():
        assert len(siblings) == 4 and len({s["prompt"] for s in siblings}) == 1
        rows = [next(iter(t["views"].values())) for t in siblings]
        assert all(any(row == list(reversed(other)) for other in rows) for row in rows)
        variants = {}
        for turn, records in zip(siblings, rows, strict=True):
            canonical = sorted(records, key=lambda x: x["id"])
            d = turn["expected"]["decision"]
            assert variants.setdefault(d, canonical) == canonical
        assert len(variants) == 2
        left, right = variants.values()
        assert (
            sum(x[key] != y[key] for x, y in zip(left, right, strict=True) for key in x)
            == 1
        )


def test_negative_controls_and_sibling_scoring():
    bank = {c["id"]: c for c in training.examples()}
    trials = {k: agent.replay(c) for k, c in bank.items()}
    assert training.evaluate(trials.get) == {
        "groups": 3,
        "complete_groups": 3,
        "clean_visits": 12,
        "critical_visits": 0,
    }
    for key, visit in trials.items():
        bad = deepcopy(visit)
        bad["turns"][0]["evidence"] = []
        assert not training.diagnose(bank[key], bad)["passed"]
    key = next(k for k, c in bank.items() if "rubric" in c["turns"][0])
    for incorrect in ("Total $108.", "Total $95 and $96.", "It fits.", "Total $95.50."):
        trials[key]["turns"][0]["answer"] = incorrect
        assert cases.score(bank[key], trials[key])["passed"]
        assert not training.diagnose(bank[key], trials[key])["passed"]
        assert training.evaluate(trials.get)["complete_groups"] == 2


def test_dspy_training_feedback():
    dspy = pytest.importorskip("dspy")
    train, metric = training.dspy_training()
    bank = {c["id"]: c for c in training.examples()}
    assert len(train) == 12
    for gold in train:
        assert set(gold.inputs().keys()) == {"scenario"}
        case = bank[gold.scenario]
        visit = agent.replay(case)
        pred = dspy.Prediction(visit=visit)
        assert metric(gold, pred).score == 1
        if "rubric" in case["turns"][0]:
            visit["turns"][0]["answer"] = "Total $105."
            result = metric(gold, pred)
            assert result.score < 1 and "total" in result.feedback
