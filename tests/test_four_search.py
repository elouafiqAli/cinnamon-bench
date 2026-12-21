"""Offline compilation through pinned optimizers. Every prediction is synthetic."""

import json

import pytest

from scripts import four_search as f

START = "Read current records for every new request and preserve active constraints."


def panel(split):
    return [
        {
            "split": split,
            "group": f"g-{split}-{i}",
            "id": f"key-{split}-{i}",
            "turns": [
                {"prompt": f"{split} user {i}", "views": {"search": [{"id": "row-99"}]}}
            ]
            * 5,
        }
        for i in range(3)
    ]


def grade(units):
    return {
        "units": units,
        "critical": units == 0,
        "passed": units == 100,
        "feedback": "Repair missing check on row-99",
    }


def run(method, outcome, seed=17):
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    prompts = []
    visits = []

    def evaluate(text, case):
        assert (text, case["id"]) not in visits
        visits.append((text, case["id"]))
        row = grade(50 if text == START else outcome)
        if case["split"] == "tune":
            row["feedback"] = "secret diagnosis"
        return row

    def write(prompt):
        prompts.append(prompt)
        assert json.loads(prompt.splitlines()[-1])["protocol"] == f.BASE["H"].system()
        assert "train user" in prompt and "Repair missing check" in prompt
        assert all(
            v not in prompt
            for v in ("row-99", "key-train-", "tune user", "secret diagnosis")
        )
        if outcome == -1:
            return "```analysis```" + START
        return "When a request changes: " + START + " Revision " + str(len(prompts))

    result = f.optimize(
        method, START, panel("train"), panel("tune"), evaluate, write, seed=seed
    )
    assert len(prompts) == len(result["proposals"]) == 2
    assert result["visits"] == len(visits) <= 12
    assert result["tune_visits"] == len(result["candidates"]) * 3
    assert all(v["behavior"] for v in result["candidates"])
    assert json.loads(json.dumps(result)) == result
    assert result["behavior"] == result["candidates"][result["selected"]]["behavior"]
    assert result["changed"] == (outcome > 50)
    return result


@pytest.mark.parametrize("method", ["mipro", "gepa"])
@pytest.mark.parametrize("outcome", [51, 50, 0, -1])
def test_live_compiler(method, outcome):
    result = run(method, outcome)
    if outcome == -1:
        assert all(p["fallback"] for p in result["proposals"])
        assert not result["selected"]
    if outcome == 51:
        assert result["selected"] == 1
        assert result["behavior"].startswith("When a request changes:")
    if outcome == 0 and method == "gepa":
        assert len(result["candidates"]) == 3
        assert not any(p["sampled"] for p in result["proposals"])


def test_bad_shapes_and_disjoint_splits_before_calls():
    train, tune = panel("train"), panel("tune")
    for invalid in ("", " " + START, "x" * (f.LIMIT + 1)):
        with pytest.raises(ValueError, match="canonical"):
            f.optimize("mipro", invalid, train, tune, None, None)
    tune[0]["split"] = "fresh"
    with pytest.raises(ValueError, match="partition"):
        f.optimize("gepa", START, train, tune, None, None)
    tune[0]["group"] = train[0]["group"]
    with pytest.raises(ValueError, match="Repeated"):
        f.optimize("gepa", START, train, tune, None, None)


def test_tool_names_and_aggregate_metric():
    assert not f.invalid_tools("Use read(my_reservations), check and give_result.")
    assert f.invalid_tools("Try lookup_today or trip(target).") == {
        "lookup_today",
        "trip",
    }
    with pytest.raises(ValueError, match="grade"):
        f._score({**grade(0), "passed": True})
    with pytest.raises(ValueError, match="grade"):
        f._score({**grade(50), "units": True})
    low = {"units": 0, "critical": False, "passed": False}
    high = {**low, "units": 100}
    one_pass = {**low, "passed": True}
    assert (
        f._block("a", [one_pass, low, low])["score"]
        > f._block("b", [high] * 3)["score"]
    )
    assert (
        f._block("a", [low] * 3)["score"]
        > f._block("b", [grade(100), grade(100), grade(0)])["score"]
    )


@pytest.mark.parametrize("method", ["mipro", "gepa"])
def test_fail_closed_on_missing_evidence(method):
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    writer = []

    def evaluate(text, case):
        return {**grade(60), "feedback": ""}

    with pytest.raises((ValueError, RuntimeError)):
        f.optimize(
            method, START, panel("train"), panel("tune"), evaluate, writer.append
        )
    assert not writer


def test_gepa_rejected_on_train_but_better_on_full_tune():
    pytest.importorskip("dspy")

    def evaluate(text, case):
        if text == START:
            return grade(50)
        return grade(100 if case["split"] == "tune" else 0)

    result = f.optimize(
        "gepa",
        START,
        panel("train"),
        panel("tune"),
        evaluate,
        lambda p: START + " Always verify totals.",
    )
    assert result["dspy_selected"] == 0
    assert result["selected"] == 1
    assert result["visits"] == 8
    assert result["cache_hits"] > 0
    assert len(result["candidates"]) == 2
    assert [p["candidate"] for p in result["proposals"]] == [1, 1]
