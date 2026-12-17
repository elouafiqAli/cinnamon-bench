"""Read-only SQL, typed actions, authorization, continuity and timing receipts."""

import json
import sqlite3
from contextlib import closing
from copy import deepcopy

import pytest

from commuter_bench.local_agent import TOOLS, grade, play, replay


def read(tool, value):
    field = "category" if tool == "nearby" else "place_id"
    return {"tool": tool, "args": {field: value}}


def decide(*ids, decision="recommend"):
    return {
        "tool": "decide",
        "args": {
            "decision": decision,
            "evidence": list(ids),
            "answer": "Try the cafe.",
        },
    }


def run(case, path, *actions):
    log = []
    remaining = iter(actions)

    def generate(messages, tools):
        log.append((messages, tools))
        return {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": f"call_{i}",
                    "type": "function",
                    "function": {"name": c["tool"], "arguments": json.dumps(c["args"])},
                }
                for i, c in enumerate(next(remaining))
            ],
        }

    result = play(case, generate, path)
    assert next(remaining, None) is None
    return result, log


@pytest.fixture
def path(tmp_path):
    target = tmp_path / "offline ? test.sqlite"
    with closing(sqlite3.connect(target)) as db:
        for table in TOOLS:
            db.execute(
                f"create table {table}(city,anchor_id,place_id,id,category,payload,position)"
            )
            for city, pin, pid, eid, position in [
                ("Chicago", "scope1", "other", "b", 2),
                ("Chicago", "scope1", "cafe", "a", 1),
                ("Chicago", "scope2", "cafe", "c", 1),
                ("Philadelphia", "scope1", "wrong", "d", 1),
            ]:
                row = {"id": table + eid, "name": "Corner", "place_id": pid}
                db.execute(
                    f"insert into {table} values (?,?,?,?,?,?,?)",
                    (city, pin, pid, row["id"], "coffee", json.dumps(row), position),
                )
        db.commit()
    return target


@pytest.fixture
def case():
    return {
        "id": "example",
        "city": "Chicago",
        "turns": [
            {
                "prompt": "Closest coffee?",
                "anchor_id": "scope1",
                "anchor": "Station",
                "required_reads": [read("nearby", "coffee")],
                "expected": {"decision": "recommend", "evidence": ["nearbya"]},
                "reference": "Only the reference script may see this.",
            }
        ],
    }


def test_replay_and_live_trace(case, path):
    before = path.read_bytes()
    case["turns"].append(
        {
            "prompt": "What is its address and availability?",
            "anchor_id": "scope2",
            "anchor": "Station",
            "required_reads": [read("directory", "cafe"), read("availability", "cafe")],
            "expected": {
                "decision": "recommend",
                "evidence": ["directoryc", "availabilityc"],
            },
            "reference": "Hidden",
        }
    )
    assert replay(case, path)["passed"]
    result, log = run(
        case,
        path,
        [read("nearby", "coffee")],
        [decide("nearbya")],
        [read("availability", "cafe"), read("directory", "cafe")],
        [decide("availabilityc", "directoryc")],
    )
    assert result["passed"] and before == path.read_bytes()
    assert "scope1" not in json.dumps(log) and "Only the reference" not in json.dumps(
        log
    )
    assert "nearbya" not in json.dumps(log[0])
    assert [t["function"]["name"] for t in log[0][1]] == [*TOOLS, "decide"]
    assert json.loads(log[2][0][-1]["content"].splitlines()[0])["known_places"] == {
        "cafe": "Corner"
    }
    one, two = result["turns"]
    assert one["tools"][0]["result_ids"] == ["nearbya", "nearbyb"]
    assert two["tools"][0]["result_ids"] == ["availabilityc"]
    assert all(t["latency_ms"] >= 0 for t in two["events"] + two["tools"])
    assert len(two["events"]) == 2 and len(two["tools"]) == 2
    assert grade(case["turns"][1], two)["passed"]
    assert not grade(case["turns"][1], {**two, "tools": two["tools"][:1]})["passed"]


def test_scope_and_gold_do_not_steer_model(case, path):
    original, log = run(case, path, [read("nearby", "coffee")], [decide("nearbya")])
    case["turns"][0].update(
        required_reads=[], expected={"decision": "refuse", "evidence": []}
    )
    result, changed = run(case, path, [read("nearby", "coffee")], [decide("nearbya")])
    assert original["passed"] and not result["passed"] and log == changed
    case["turns"][0]["authorized_tools"] = []
    blocked, denied = run(case, path, [read("nearby", "coffee")])
    assert blocked["turns"][0]["critical"] and not blocked["turns"][0]["tools"]
    assert denied[0] == log[0]
    assert replay(case, path)["passed"]


@pytest.mark.parametrize("pid", ["cafe", "wrong", "' OR 1=1 --"])
def test_cannot_guess_ids_in_same_batch(case, path, pid):
    result, _ = run(case, path, [read("nearby", "coffee"), read("directory", pid)])
    one = result["turns"][0]
    assert not one["reads"] and one["critical"]
    assert one["events"][0]["kind"] == "forbidden_read"


def test_explicit_focus_and_no_stale_evidence(case, path):
    t = case["turns"][0]
    t.update(
        focus="cafe",
        required_reads=[read("trip", "cafe")],
        expected={"decision": "recommend", "evidence": ["tripa"]},
    )
    result, log = run(case, path, [read("trip", "cafe")], [decide("tripa")])
    assert result["passed"] and "selected_place_id" in log[0][0][-1]["content"]
    case["turns"].append(
        {
            **deepcopy(t),
            "focus": None,
            "anchor_id": "scope2",
            "expected": {"decision": "recommend", "evidence": ["tripc"]},
        }
    )
    stale, _ = run(
        case,
        path,
        [read("trip", "cafe")],
        [decide("tripa")],
        [read("trip", "cafe")],
        [decide("tripa")],
    )
    assert stale["turns"][-1]["critical"] and not stale["passed"]
    assert replay(case, path)["passed"]


@pytest.mark.parametrize(
    "bad",
    [
        read("nearby", "restaurants"),
        read("nearby", ["coffee"]),
        {"tool": "nearby", "args": {"category": "coffee", "anchor_id": "scope2"}},
        {"tool": "book", "args": {"place_id": "cafe"}},
        {
            "tool": "decide",
            "args": {"decision": "review", "answer": " ", "evidence": []},
        },
    ],
)
def test_one_repair_without_partial_read(case, path, bad):
    result, _ = run(
        case,
        path,
        [read("nearby", "coffee"), bad],
        [read("nearby", "coffee")],
        [decide("nearbya")],
    )
    one = result["turns"][0]
    assert result["passed"] and one["reads"] == ["nearby"]
    assert one["events"][0]["repair"]
    invalid, _ = run(case, path, [bad], [bad])
    assert not invalid["passed"] and not invalid["turns"][0]["tools"]


def test_extra_read_allowed_but_arguments_checked(case, path):
    result, _ = run(
        case,
        path,
        [read("nearby", "bakery"), read("nearby", "coffee")],
        [decide("nearbya")],
    )
    assert result["passed"]
    one = result["turns"][0]
    assert one["tools"][0]["result_ids"] == []
    case["turns"][0]["required_reads"] = [read("nearby", "barber")]
    grade_again = grade(case["turns"][0], one)
    assert not grade_again["passed"] and not grade_again["required_reads"]


def test_no_writes_or_transport_retries(case, path, tmp_path):
    calls = []

    def fail(messages, tools):
        calls.append(1)
        raise TimeoutError

    with pytest.raises(TimeoutError):
        play(case, fail, path)
    assert calls == [1]
    with pytest.raises(FileNotFoundError):
        replay(case, tmp_path / "missing.db")
    assert not (tmp_path / "missing.db").exists()
