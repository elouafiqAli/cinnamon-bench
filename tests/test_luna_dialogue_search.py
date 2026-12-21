"""Offline tests of the pinned DSPy engines via synthetic native callbacks."""

import hashlib
import json

import pytest

from scripts import luna_dialogue_search as policy


def case(i):
    return {
        "id": str(i),
        "group": f"group-{i}",
        "turns": [
            {
                "prompt": f"check this train case {i}?"
                if i < 6
                else f"private tune {i}?",
                "reference": "call the branch" if j else "which branch?",
                "views": {
                    "search": [{"id": "hidden-id", "place": f"Hall {i}"}],
                    "my_reservations": [{"id": "secret", "fact": "unauthorized"}],
                },
                "authorized_views": ["search"],
                "required_reads": ["search"] if j else [],
                "expected": {"decision": "recommend" if j else "clarify"},
                "tag": "resolve" if j else "clarify",
            }
            for j in range(8)
        ],
    }


def panels():
    return [case(i) for i in range(6)], [case(i) for i in range(6, 12)]


def run(method, visit, propose, start="Engineer"):
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    return policy.search(
        method,
        *panels(),
        visit,
        propose,
        start=start,
        contract="Fixed contract",
        seed=41,
        jobs=3,
    )


def test_training_only_snippets():
    train, _ = panels()
    train[0]["turns"][1]["expected"]["decision"] = "refuse"
    samples = policy._snippets(train, 71, 1200)
    assert samples == policy._snippets(train, 71, 1200)
    assert len(set(samples)) == 5
    assert all(len(s) <= 1200 and len(json.loads(s)) >= 2 for s in samples)
    assert all("hidden-id" not in s and "unauthorized" not in s for s in samples)
    assert policy._visible(train[0]["turns"][1]) == {}


def test_split_and_input_limits():
    train, tune = panels()
    kw = {"start": "engineer", "contract": "fixed", "seed": 3, "jobs": 1}
    tune[0]["group"] = train[0]["group"]
    with pytest.raises(ValueError, match="Overlapping"):
        policy.search("M", train, tune, None, None, **kw)
    with pytest.raises(ValueError, match="Expected"):
        policy.search("E", train, tune[:-1], None, None, **kw)
    with pytest.raises(ValueError, match="starting"):
        policy.search("M", train, tune, None, None, **{**kw, "start": "x" * 3501})


def response(n, case):
    return {
        "units": n,
        "critical": n == 0,
        "passed": n == 100,
        "feedback": [
            {"repair": "trained correction" if int(case["id"]) < 6 else "tune secret"}
        ]
        * 8,
    }


@pytest.mark.parametrize("method", ["M", "E"])
@pytest.mark.parametrize("mode", ["improve", "tie", "reject", "invalid"])
def test_live_dspy_without_provider(method, mode, capsys):
    visits = []
    proposals = []
    start = "Engineer"
    if method == "E":
        start += policy.DEMO + "fixed demo"

    def visit(c, text):
        assert len(text) <= policy.LIMIT and text.count(policy.DEMO) <= 1
        assert "private tune" not in text
        assert text.startswith(("Engineer", "Candidate"))
        visits.append((text, c["id"]))
        if mode == "tie":
            n = 60
        elif text.startswith("Candidate"):
            n = 100 if mode == "improve" else 0
        else:
            n = 50
        return response(n, c)

    def propose(system, user):
        request = json.loads(user)
        assert "private tune" not in user and "tune secret" not in user
        assert "unauthorized" not in user and "hidden-id" not in user
        assert request["contract"] == "Fixed contract"
        schemas = [x["function"]["name"] for x in request["tools"]]
        assert {"read", "check", "cannot_verify"} <= set(schemas)
        assert "contract verbatim" in system
        if method == "M":
            assert "training_excerpt" in request and request["strategy"] in policy.TIPS
            assert "training_feedback" not in request
        else:
            assert request["fixed_example"] == "fixed demo"
            assert (
                len(request["training_feedback"]) == 2 and "trained correction" in user
            )
        proposals.append(request)
        return "x" * 4000 if mode == "invalid" else f"Candidate {len(proposals)}"

    text, record = run(method, visit, propose, start)
    assert record["visits"] == len(visits)
    assert record["proposals"] == len(proposals) == len(record["proposed"])
    assert record["start"] == 0 and record["validation"][0]["text"] == start
    assert record["tune_visits"] == len(record["validation"]) * 6
    assert record["tune_visits"] + record["train_visits"] == len(visits)
    assert all(
        record["validation"][i]["sha256"]
        == hashlib.sha256(row["text"].encode()).hexdigest()
        for i, row in enumerate(record["validation"])
    )
    assert (
        "trained correction" not in json.dumps(record)
        and "tune secret" not in capsys.readouterr().err
    )
    if method == "M":
        assert len(visits) == 78 and len(proposals) == 5 and record["train_visits"] == 0
        assert len({p["strategy"] for p in proposals}) == 5
        assert any(policy.DEMO in t for t, _ in visits)
    else:
        assert 46 <= len(visits) <= 54 and record["train_visits"] == 4 * len(proposals)
        assert all(t.endswith(policy.DEMO + "fixed demo") for t, _ in visits)
        assert 1 <= record["reflection_cases"] <= 6
    if mode == "improve":
        assert text.startswith("Candidate")
        assert record["validation"][record["best"]]["passed"] == 6
        assert record["validation"][record["best"]]["score"] == 1.0
    else:
        assert text == start and record["best"] == 0
        if mode == "invalid":
            assert not any(p["valid"] for p in record["proposed"])


@pytest.mark.parametrize("method", ["M", "E"])
def test_failed_paid_rewrite_is_not_retried(method):
    calls = []

    def propose(*args):
        calls.append(args)
        raise RuntimeError("simulated failure")

    with pytest.raises(RuntimeError):
        run(method, lambda c, t: response(40, c), propose)
    assert len(calls) == 1


def test_attribution_for_examples_alone():
    def visit(c, text):
        return response(100 if policy.DEMO in text else 0, c)

    text, record = run("M", visit, lambda system, user: "Engineer")
    assert record["example_changed"] and not record["instruction_changed"]
    assert text.startswith("Engineer" + policy.DEMO)
    _, e = run("E", visit, lambda system, user: "Kept", text)
    assert not e["example_changed"]
    assert e["validation"][0]["text"] == text


def test_visit_failure_aborts_optimization_without_more_proposals():
    proposals = []

    def visit(c, text):
        raise RuntimeError("meter stopped")

    with pytest.raises(Exception, match="meter stopped|Interrupted|errors"):
        run("E", visit, lambda *args: proposals.append(args))
    assert not proposals
