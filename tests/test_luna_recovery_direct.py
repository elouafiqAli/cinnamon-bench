"""Exercise the direct GEPA arm on synthetic conversations without a provider."""

import json

import pytest

from scripts import luna_recovery_direct as direct


@pytest.fixture
def panels():
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")

    def case(panel, i):
        return {
            "id": f"{panel}-{i}",
            "group": f"{panel}-group-{i // 2}",
            "turns": [
                {
                    "prompt": f"{panel} question {i}?",
                    "reference": "hidden-reference",
                    "views": {
                        "search": [
                            {
                                "id": "opaque-id",
                                "available": bool(i % 2),
                                "name": f"{panel}-shop",
                            }
                        ],
                        "my_reservations": [{"id": "private", "note": "hidden-row"}],
                    },
                    "authorized_views": ["search"],
                    "expected": {"decision": "recommend" if i % 2 else "unavailable"},
                }
            ],
        }

    return [case("train", i) for i in range(12)], [case("tune", i) for i in range(16)]


def outcome(units, trace):
    return {
        "units": units,
        "passed": units >= 97,
        "critical": units == 0,
        "feedback": {"draft": trace, "check": "repaired"},
    }


@pytest.mark.parametrize(
    ("mode", "best", "child"),
    [
        ("tie", 0, 1),
        ("duplicate", 0, 2),
        ("worse", 0, 2),
        ("better", 2, 2),
        ("rejected", 0, 0),
    ],
)
def test_direct_gepa_separates_validation_winner_and_challenger(
    panels, mode, best, child
):
    train, tune = panels
    instructions = [direct.COMPACT]
    visits = []
    requests = []

    def run(case, text):
        visits.append(text)
        index = instructions.index(text)  # Exact match excludes appended demos.
        if case["id"].startswith("train-"):
            grade = 97 if case["turns"][0]["views"]["search"][0]["available"] else 40
            if mode == "rejected" and index:
                grade = 0
            return outcome(grade, "training-draft")
        grade = 97
        if mode == "better" and index == 2:
            grade = 100
        elif mode == "worse" and index:
            grade = 40 if index == 2 else 0
        return outcome(grade, "tune-secret")

    def propose(system, user):
        assert system == direct.SYSTEM
        request = json.loads(user)
        requests.append(request)
        if mode == "duplicate" and len(requests) == 1:
            instructions.append(direct.COMPACT)
        else:
            instructions.append(f"Direct proposal {len(requests)}")
        return instructions[-1]

    text, diag = direct.search(train, tune, run, propose, seed=141, jobs=3)
    assert visits[0] == requests[0]["previous"] == direct.COMPACT
    assert diag["best"] == best and diag["child"] == child
    assert text == instructions[child]
    trials = diag["validation"]
    assert len(trials) == (1 if mode == "rejected" else len(instructions))
    assert [t["sha256"] for t in trials] == [
        direct.gepa_luna.digest(s.encode()) for s in instructions[: len(trials)]
    ]
    assert trials[0]["passed"] == len(tune)
    if mode == "worse":
        assert trials[1]["critical"] == len(tune)
        assert trials[child]["score"] == 0.4
    assert diag["proposals"] == len(requests)
    assert diag["train_visits"] == 2 * direct.BATCH * len(requests)
    assert diag["tune_visits"] == len(tune) * len(trials)
    assert diag["visits"] == len(visits) == diag["train_visits"] + diag["tune_visits"]
    assert direct.GEPA_TARGET <= len(visits) <= 204
    assert "training-draft" not in json.dumps(diag)
    assert "tune-secret" not in json.dumps(diag)
    for request in requests:
        assert request["active_examples"] == []
        assert request["tools"][-1]["function"]["name"] == "check"
        serialized = json.dumps(request)
        for hidden in (
            "tune-",
            "tune question",
            "hidden-row",
            "hidden-reference",
            "opaque-id",
        ):
            assert hidden not in serialized
        feedback = request["training_feedback"]
        assert len(feedback) == direct.BATCH
        scores = [item["diagnostics"]["units"] for item in feedback]
        assert scores == sorted(scores)
        for item in feedback:
            (turn,) = item["turns"]
            assert turn["request"].startswith("train question")
            assert set(turn["records"]) == {"search"}
            assert turn["records"]["search"][0]["name"] == "train-shop"
            assert item["diagnostics"]["trace"]["draft"] == "training-draft"


@pytest.mark.parametrize("failure", ["run", "propose"])
def test_direct_gepa_stops_dispatch_after_failure(panels, failure):
    calls = []

    def run(case, text):
        calls.append("run")
        if failure == "run":
            raise RuntimeError("visit failed")
        return outcome(40, "draft")

    def propose(system, user):
        calls.append("propose")
        raise RuntimeError("proposal failed")

    with pytest.raises(RuntimeError, match="Interrupted"):
        direct.search(*panels, run, propose, seed=141, jobs=1)
    assert calls.count(failure) == 1
    assert calls[-1] == failure
