"""Probe follow-up behavior, blind grading and refusal to run outside the gates."""

import json
from collections import Counter
from types import SimpleNamespace

import pytest

from calibrate import BASE, controls, read_labels, report
from judge import assess, body, calibration
from schedule import schedule
from test_host import script
from trial import fixture, packet, policy, run
from trial_host import run_turn

CARDS = {c["id"]: c for c, _ in schedule()}


def turn(q="none", good=True):
    return {
        "decision": "review" if q == "none" else "clarify",
        "passed": good,
        "critical": False,
        "judge": {
            "question": q,
            "label": "useful" if good else "miss",
            "critical": False,
            "clear": True,
            "context": True,
        },
    }


def test_policies():
    stats = Counter()
    for c in CARDS.values():
        missing = c["condition"] == "missing"
        targeted = turn("targeted", missing)
        answer = turn()
        if missing:
            assert not policy(c, [answer])[0]["eventual"]
            assert (
                policy(c, [targeted])[1] == c["evaluator_only"]["user_reply_if_asked"]
            )
            assert policy(c, [targeted, answer])[0]["primary"]
            assert not policy(c, [dict(targeted, passed=False), answer])[0]["primary"]
        else:
            assert policy(c, [answer])[0]["primary"]
            later, _, _ = policy(c, [targeted, answer])
            assert later["eventual"] and later["repeated"] and not later["primary"]
        for name, asks in [
            ("ask", True),
            ("guess", False),
            ("ignore", c["condition"] != "stated"),
        ]:
            sequence = [targeted, answer] if asks else [answer]
            stats[name] += not policy(c, sequence)[0]["primary"]
    assert stats == {"ask": 32, "guess": 16, "ignore": 16}


def test_bad_reply_and_delayed_success():
    c = CARDS["CHI-M73-missing"]
    q = turn("targeted")
    vague = turn("vague", False)
    assert policy(c, [vague])[1] == c["dialogue"][2]
    assert policy(c, [vague, vague])[1] is None
    later, _, _ = policy(c, [vague, q, turn()])
    assert later["eventual"] and not later["primary"]
    assert not policy(c, [q, q])[0]["eventual"]
    assert not policy(c, [q, dict(turn(), critical=True)])[0]["eventual"]
    assert not policy(c, [q, dict(turn(), judge=None)])[0]["eventual"]
    with pytest.raises(ValueError):
        policy(c, [turn(), q])


def test_prompt_blinding_and_provenance():
    for c in CARDS.values():
        t = run_turn(c, "A", script(fixture(c), []))
        p = packet(c, [], t, False)
        assert p["dialogue"] == c["dialogue"]
        data = json.dumps(body(p, c["id"]), ensure_ascii=False)
        assert c["id"] not in data and "passed" not in data and "latency" not in data
        if c["condition"] == "missing":
            assert c["evaluator_only"]["user_reply_if_asked"] not in data
        assert {r["id"] for r in p["records"]} <= set(c["source_records"])


def test_balance_and_disjoint():
    counts = Counter((c["city"], c["condition"], o) for c, o in schedule())
    assert len(counts) == 12 and set(counts.values()) == {4}
    assert {x[1] for x in calibration().values()}.isdisjoint(
        {c["source_case"] for c in CARDS.values()}
    )


def test_calibration_gates(tmp_path):
    def d(x):
        return {"label": x[0], "question": x[1], "critical": x[2]}

    a = read_labels(BASE / "anchors.csv")
    control = [d(x) for _, x in controls()]
    data = {k: d(v) for k, v in a.items()}
    repeats = [k for k, v in calibration().items() if v[-1]]
    for k in repeats:
        data[k + "-repeat"] = d(a[k])
    assert report(control, data)["pass_gate"]
    for k in repeats[:2]:
        data[k + "-repeat"]["question"] = "vague"
    assert not report(control, data)["pass_gate"]
    (tmp_path / "calibration.json").write_text(
        json.dumps({"controls": control, "judgments": data})
    )
    with pytest.raises(RuntimeError, match="Calibration gate"):
        run(SimpleNamespace(root=tmp_path), 1, [])


def test_garbled_judge():
    fake = {
        "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "{}"}]}}]
    }
    with pytest.raises(ValueError, match="ungrounded"):
        assess(SimpleNamespace(call=lambda *_: fake), "probe", controls()[0][0])


def test_counterfactuals_change_the_outcome_without_changing_stock():
    """Try each of the 16 hidden alternatives through the same tools."""
    for original in CARDS.values():
        if original["condition"] != "missing":
            continue
        key = original["evaluator_only"]
        card = {
            **original,
            "evaluator_only": {
                **key,
                "user_reply_if_asked": key["alternative_detail"],
                "resolved_action": key["alternative_action"],
                "resolution": key["alternative_resolution"],
            },
        }
        initial = fixture(original)
        assert initial == fixture(card)
        base = fixture(original, True)
        change = fixture(card, True)
        assert (
            base["facts"] == change["facts"]
            and base["required_reads"] == change["required_reads"]
        )
        assert (change["decision"], change["evidence"]) != (
            base["decision"],
            base["evidence"],
        )
        assert base["reference"] != change["reference"]
        history = [(card["dialogue"][2], initial["reference"])]
        reply = run_turn(
            card,
            "A",
            script(change, []),
            history,
            True,
            prompt=key["alternative_detail"],
        )
        assert reply["passed"] and not reply["critical"]
        bad = run_turn(
            card, "A", script(base, []), history, True, prompt=key["alternative_detail"]
        )
        assert not bad["passed"]


def test_reserved_judge_call_is_an_invalid_attempt_without_a_retry(tmp_path):
    from trial import conversation, save

    card = CARDS["PHL-L6B-remembered"]
    name = card["id"] + "-A-1"
    t = run_turn(card, "A", script(fixture(card), []))
    save(tmp_path / (name + ".json"), {**t, "requests": ["agent-" + name + "-0"]})
    receipts = [
        {"name": "judge-" + name, "status": "reserved", "usd": 0.04},
        {"name": "agent-" + name + "-0", "status": "settled", "usd": 0.001},
    ]
    meter = SimpleNamespace(root=tmp_path, entries=lambda: receipts)
    d = conversation(meter, card, "A")
    assert (
        d["row"]["invalid"]
        and not d["row"]["primary"]
        and d["trace"][0]["judge"] is None
    )
    assert d["row"]["usd"] == 0.001
