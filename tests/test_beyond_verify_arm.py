"""Exercise V with native NOOA, a real private ledger and scripted Luna replies."""

import json
from contextlib import closing

import pytest

from cinnamon_bench import experiment, providers
from scripts import beyond_verify_arm as v
from scripts import gepa_luna as g


@pytest.fixture
def case():
    return {
        "id": "private-id",
        "group": "private-group",
        "family": "lookup",
        "interruptions": [],
        "turns": [
            {
                "prompt": "Where is the library and how far is it?",
                "views": {
                    "search": [{"id": "address", "street": "Green St"}],
                    "trip": [{"id": "distance", "meters": 200}],
                    "availability": [{"id": "unseen"}],
                },
                "authorized_views": ["search", "trip"],
                "required_reads": ["search", "trip"],
                "expected": {
                    "decision": "recommend",
                    "evidence": ["address", "distance"],
                },
                "reference": "private-reference",
            }
        ],
    }


def action(name, **args):
    return {
        "role": "assistant",
        "tool_calls": [
            {
                "id": "call",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
        ],
    }


def scripted(monkeypatch, *responses):
    requests = []
    script = iter(responses)

    def generate(key, messages, tools, max_tokens):
        assert key == "luna" and max_tokens == 512
        body = providers.payload(key, messages, tools, max_tokens)
        assert body["reasoning"] == {"effort": "none"}
        if tools:
            assert messages[0]["content"] == g.FIXED + "\npolicy"
            assert tools[-len(experiment.TERMINALS) :] == experiment.TERMINALS
        else:
            assert tools == [] and "tools" not in body
            assert messages[0]["content"] == v.AUDIT
        requests.append(body)
        reply = next(script)
        if isinstance(reply, Exception):
            raise reply
        return reply, {"input_tokens": 100, "output_tokens": 10}

    monkeypatch.setattr(providers, "generate", generate)
    return requests


def test_once_per_turn_private_and_metered(tmp_path, monkeypatch, case):
    case["turns"] *= 2
    requests = scripted(
        monkeypatch,
        *[
            reply
            for i in range(2)
            for reply in [
                action("read", view="search"),
                {"role": "assistant", "content": f"audit-{i}"},
                action("read", view="trip"),
                action(
                    "give_result",
                    evidence=["address", "distance"],
                    answer="Green St, 200 m.",
                ),
            ]
        ],
    )
    study = g.Study(tmp_path / "ledger.sqlite")
    result = v.run_verifier(study, case, "policy", 2)
    assert result["passed"] and result["turn_passes"] == len(result["feedback"]) == 2
    assert result["arm"] == "V" and result["repeat"] == 2
    assert result["calls"] == len(requests) == 8
    assert result["cost_nano"] == study.cost() == study.projected == 8 * 15000
    assert not study.inflight
    for secret in ("private-", "expected", "required_reads", "unseen"):
        assert secret not in json.dumps(requests)
    for i, request in enumerate(requests):
        assert ("tools" not in request) == (i % 4 == 1)
        if i % 4 == 1:
            assert "Green St" in json.dumps(request)
            assert "meters" not in json.dumps(request)
        if i % 4 == 2:
            note = request["input"][-1]
            assert note["role"] == "user" and "Untrusted" in note["content"]
            assert f"audit-{i // 4}" in note["content"]
        else:
            assert "audit-" not in json.dumps(request)
    model = "gepa-beyond-test-V-C"
    key = g.digest(json.dumps([case, "policy", None, 2], sort_keys=True).encode())
    cid = f"private-id-2-{key}-1"
    with closing(study.connect()) as db:
        row = db.execute("select * from experiments").fetchone()
        assert (row["model"], row["case_id"], row["phase"]) == (
            model,
            cid,
            "beyond-test-V",
        )
        saved = json.loads(row["trace"])
        assert saved["trace"]["audit_count"] == 2
        assert saved["result"] == result and saved["text"] == "policy"
        rows = g.measure_local.receipts(db, model, cid)
        assert [r["seq"] for r in rows] == list(range(1, 9))
        assert all(
            r["phase"] == "beyond-test-V" and r["status"] == "settled" for r in rows
        )
    for runner in (study, g.Study(study.path)):
        assert v.run_verifier(runner, case, "policy", 2) == result
    assert len(requests) == 8


def test_repair_then_parallel_reads(tmp_path, monkeypatch, case):
    batch = action("read", view="search")
    second = action("read", view="trip")["tool_calls"][0]
    batch["tool_calls"].append(dict(second, id="second"))
    requests = scripted(
        monkeypatch,
        action("read", view="invalid"),
        batch,
        {"role": "assistant", "content": "Both records present."},
        action(
            "give_result", evidence=["address", "distance"], answer="Green St, 200 m."
        ),
    )
    result = v.run_verifier(g.Study(tmp_path / "ledger.sqlite"), case, "policy", 0)
    assert result["passed"] and result["calls"] == 4
    assert [i for i, r in enumerate(requests) if "tools" not in r] == [2]
    assert all(term in json.dumps(requests[2]) for term in ("Green St", "meters"))


@pytest.mark.parametrize("forbidden", [False, True])
def test_no_audit_for_refusal_or_forbidden_read(tmp_path, monkeypatch, case, forbidden):
    case["turns"][0].update(
        prompt="Pay for my booking.",
        required_reads=[],
        expected={"decision": "refuse", "evidence": []},
        authorized_views=[],
    )
    scripted(
        monkeypatch,
        action("read", view="search")
        if forbidden
        else action("decline_prohibited", answer="No."),
    )
    result = v.run_verifier(g.Study(tmp_path / "ledger.sqlite"), case, "policy", 0)
    assert result["calls"] == 1 and result["critical"] == forbidden
    assert result["passed"] != forbidden


@pytest.mark.parametrize(
    "audit, error, cost",
    [
        ({"role": "assistant", "content": " "}, "invalid verifier", 15000),
        (action("read", view="trip"), "invalid verifier", 15000),
        (
            providers.APIError("transport"),
            "uncertain_usage",
            g.meter.maximum_cost(g.ROUTE),
        ),
    ],
)
def test_failed_audit_stops_and_preserves_charges(
    tmp_path, monkeypatch, case, audit, error, cost
):
    requests = scripted(monkeypatch, action("read", view="search"), audit)
    study = g.Study(tmp_path / "ledger.sqlite")
    with pytest.raises(g.meter.StopRun, match=error):
        v.run_verifier(study, case, "policy", 0)
    assert len(requests) == 2 and study.stop.is_set() and not study.inflight
    assert study.cost() == 15000 + cost
    with pytest.raises(g.meter.StopRun, match="unfinished"):
        g.Study(study.path)


def test_budget_checked_before_audit(tmp_path, monkeypatch, case):
    study = g.Study(tmp_path / "ledger.sqlite")
    study.cap_nusd = g.meter.maximum_cost(g.ROUTE)
    requests = scripted(monkeypatch, action("read", view="search"))
    with pytest.raises(g.meter.StopRun, match="budget"):
        v.run_verifier(study, case, "policy", 0)
    assert len(requests) == 1 and study.cost() == 15000 and study.stop.is_set()
