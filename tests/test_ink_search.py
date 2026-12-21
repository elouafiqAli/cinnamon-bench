"""Offline DSPy compiles over synthetic observations and known ranking conflicts."""

import json
from copy import deepcopy

import pytest

from scripts import ink_search as ink

START = "Use the latest user preference. Check the evidence before calling decide."
SYSTEM = "Protocol bound to this study. Use read, check and decide as offered."
G = "Retrieve each fresh record once. Use decide once after the final read."
M = "Preserve constraints through a detour. Example. Read availability before check."


def panel(split):
    return [
        {
            "id": f"case-{split}-{i}",
            "group": f"group-{split}-{i}",
            "split": split,
            "turns": [
                {
                    "prompt": f"Question from {split}",
                    "views": {"search": [{"id": "private-id"}]},
                }
                for _ in range(5)
            ],
        }
        for i in range(3)
    ]


def grade(n, units, critical=False):
    return {
        "passed": n == 5,
        "critical": critical,
        "units": units,
        "feedback": "Only inspect necessary records such as private-id.",
        "breakdown": {
            "turns": [
                {
                    "passed": i != n,
                    "critical": critical and i == n,
                    "issues": [] if i != n else ["action"],
                    "invalid_calls": 0,
                    "recovered": False,
                    "regressed": False,
                    "observations": "Observed private-id after a read.",
                    "hidden": "DO_NOT_SEND",
                }
                for i in range(5)
            ]
        },
    }


def test_first_failure_and_block_priority():
    end = grade(5, 0)
    near = grade(4, 100)
    early = grade(0, 0)
    late = grade(1, 0)
    broken = grade(4, 100, True)
    assert ink.prefix(early) == 0
    assert ink.prefix(near) == 4
    assert ink.prefix(end) == 5
    assert ink.score(grade(5, 100)) == 1.0
    for a, b in (
        ([early] * 3, [grade(5, 100), grade(5, 100), broken]),
        ([end, early, early], [near] * 3),
        ([late, early, early], [grade(0, 100)] * 3),
        ([grade(0, 1), early, early], [early] * 3),
    ):
        left, right = ink._block("l", a), ink._block("r", b)
        assert left["rank"] > right["rank"]
        assert left["score"] > right["score"]


def test_turn_consistency_and_menu():
    ok = grade(4, 80)
    bad = deepcopy(ok)
    bad["breakdown"]["turns"].pop()
    for row in [
        bad,
        dict(ok, passed=True),
        dict(ok, critical=True),
        dict(ok, units=False),
    ]:
        with pytest.raises(ValueError, match="grade"):
            ink.score(row)
    assert not ink._invalid("Use read(my_reservations), then check and decide.")
    assert ink._invalid("Use search(target) and give_result.") == {
        "search",
        "give_result",
    }
    with pytest.raises(ValueError, match="contract"):
        ink.optimize("mipro", START, [], [], None, None, contract="")


def compile_one(method, start, texts, ranks):
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    seen = set()
    prompts = []

    def evaluate(text, c):
        k = text, c["id"]
        assert k not in seen
        seen.add(k)
        row = grade(*ranks[text])
        if c["split"] == "tune":
            row["feedback"] = "PRIVATE"
            row["breakdown"]["turns"][0]["observations"] = "PRIVATE"
        return row

    def write(prompt):
        assert all(
            k not in prompt
            for k in [
                "DO_NOT_SEND",
                "PRIVATE",
                "private-id",
                "case-train",
                "from tune",
                "give_result",
            ]
        )
        spec = json.loads(prompt.splitlines()[-1])
        assert spec["protocol"] == SYSTEM
        assert spec["previous"] in ranks
        assert len(spec["training"]) == (1 if method == "gepa" else 3)
        assert "Observed [id]" in prompt
        assert "first_failure" in prompt
        assert ("procedural example" in prompt) == (method == "mipro")
        prompts.append(spec["strategy"])
        return texts[len(prompts) - 1]

    result = ink.optimize(
        method, start, panel("train"), panel("tune"), evaluate, write, contract=SYSTEM
    )
    assert len(set(prompts)) == 2
    assert result["visits"] == len(seen) <= 12
    assert result["tune_visits"] == 3 * len(result["candidates"])
    assert result["ranked"][0] == result["selected"]
    assert result["contract_sha256"] == ink.base._sha(SYSTEM)
    assert json.loads(json.dumps(result)) == result
    return result


@pytest.mark.parametrize("method", ["gepa", "mipro"])
def test_successful_prefix_beats_dense_units(method):
    result = compile_one(
        method, START, [G, M], {START: (0, 90), G: (3, 75), M: (1, 100)}
    )
    assert result["behavior"] == G
    assert result["child_behavior"] == G
    assert result["candidates"][result["selected"]]["rank"] == [0, 0, 9, 225]


def test_gepa_then_mipro_and_exploratory_child():
    first = compile_one("gepa", START, [G, M], {START: (0, 80), G: (4, 75), M: (1, 95)})
    second = compile_one(
        "mipro",
        first["behavior"],
        [M, "Use give_result after collecting the full evidence."],
        {G: (4, 75), M: (4, 75)},
    )
    assert second["behavior"] == G
    assert second["start_sha256"] == first["candidates"][first["selected"]]["sha256"]
    assert second["outcome"] == "retained_incumbent"
    assert second["best_child"] == 1
    assert second["child_behavior"] == M
    assert second["proposals"][1]["fallback"] == "unknown_tool"


@pytest.mark.parametrize("method", ["gepa", "mipro"])
def test_no_new_child(method):
    result = compile_one(
        method,
        START,
        [START, "Use private-id after collecting the full evidence."],
        {START: (2, 80)},
    )
    assert result["ranked"] == [0]
    assert result["best_child"] is result["child_behavior"] is None


def test_seven_terminals_disjoint_from_decide():
    multi = "Use read and check and exactly one of " + ", ".join(sorted(ink.ALIASES))
    assert ink.menu(multi) == ink.MULTI
    assert ink.menu(SYSTEM) == ink.SINGLE
    with pytest.raises(ValueError, match="Partial"):
        ink.menu(SYSTEM + " and give_result")
    assert ink._invalid("Use decide when ready", ink.MULTI) == {"decide"}
    assert ink._invalid("decide(answer)", ink.MULTI) == {"decide"}
    assert not ink._invalid(
        "Use give_result(answer) or ask_for_detail after read(my_reservations).",
        ink.MULTI,
    )
    assert ink._invalid("Use give_result(answer)", ink.SINGLE) == {"give_result"}
    with pytest.raises(ValueError, match="Starting guide"):
        ink.optimize(
            "gepa",
            "Call decide after all necessary reads.",
            [],
            [],
            None,
            None,
            contract=multi,
        )


@pytest.mark.parametrize("method", ["gepa", "mipro"])
def test_seven_terminal_compiler(method):
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    multi = "Use read and check and exactly one of " + ", ".join(sorted(ink.ALIASES))
    parent = "Use give_result to share verified information."
    child = "Use ask_for_detail for an unresolved preference before guessing."

    def write(prompt):
        assert "decide" not in prompt
        assert all(k in prompt for k in ink.MULTI)
        return child

    result = ink.optimize(
        method,
        parent,
        panel("train"),
        panel("tune"),
        lambda text, c: grade(1 if text == parent else 2, 80),
        write,
        contract=multi,
    )
    assert result["behavior"] == child
    assert result["tools"] == sorted(ink.MULTI)
