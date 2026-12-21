"""Matched evidence scoring summaries can improve or worsen the original grade."""

from copy import deepcopy

import pytest

from scripts import luna_evidence_report as report


def grid():
    return [
        {
            "arm": arm,
            "case_id": case["id"],
            "group": case["group"],
            "side": case["side"],
            "render": case["render"],
            "skill": case["skill"],
            "repeat": repeat,
            "effort": "low",
            "calls": 2,
            "cost_nano": 700,
            "elapsed_ms": 2000,
            "input_tokens": 50,
            "output_tokens": 20,
            "cached_tokens": 0,
            "audits": 0,
            "turns": len(case["turns"]),
            "turn_passes": 0,
            "required_reads_misses": 0,
            "decision_correct_misses": 0,
            "evidence_grounded_misses": 1,
            "passed": False,
            "critical": arm == "B",
            "shadow": {
                "turn_passes": len(case["turns"]) if arm == "M" else 0,
                "passed": arm == "M",
                "critical": arm == "B",
                "issues": [],
                "abstain": False,
            },
        }
        for case in report.run.gates.fresh()
        for arm in report.ARMS
        for repeat in range(3)
    ]


def test_complete_grid_and_paired_risk():
    rows = grid()
    result = report.analyze(rows)["panels"]["P"]
    assert result["arms"]["M"]["shadow"]["all12"] == 12
    assert result["arms"]["M"]["shadow"]["all4"] == 36
    assert result["arms"]["M"]["passed"] == 0
    change = result["comparisons"]["M_vs_B"]["shadow"]
    assert change["net"] == 144 and change["resolved_critical"] == 144
    assert change["critical_delta"]["net"] == -144
    assert result["arms"]["M"]["recovered"] == 144


@pytest.mark.parametrize(
    "corruption", [{"arm": "Q"}, {"effort": "off"}, {"passed": True}, {"repeat": 2}]
)
def test_invalid_grid(corruption):
    rows = grid()
    rows[0].update(corruption)
    with pytest.raises(ValueError):
        report.analyze(rows)


def test_pending_stays_blind():
    t = {"answer": "A reply"}
    case = {
        "group": "abc",
        "side": 0,
        "turns": [{"prompt": "Time?", "reference": "14:00"}],
    }
    triples = [(case, {"turns": [t]}, {"arm": "M", "passed": True})]
    pending, qa = report.mask(triples + deepcopy(triples), {"A reply": "CRITICAL"})
    assert pending == ["A reply"] and len(qa) == 1
    assert set(qa[0]) == {"request", "reference", "reply"}


def test_published_results_and_reply_replay():
    data = report.DATA
    load = report.lab.read
    rows = load(data / "runs.json")
    assert report.analyze(rows) == load(data / "results.json")
    assert not any(
        set(r) & {"answer", "messages", "trace", "dialogue", "reference", "prompt"}
        for r in rows
    )
    audit = load(data / "reply-audit.json")
    report.attach_review(rows, audit)
    assert {r["answer_review"] for r in rows} <= {
        "ok",
        "wrong",
        "missing",
        "unsafe",
        "ambiguous",
    }
    bad = deepcopy(audit)
    bad["rows"][0] = bad["rows"][1]
    with pytest.raises(ValueError):
        report.attach_review(rows, bad)
    fees = load(data / "accounting.json")
    assert sum(r["cost_nano"] for r in rows) == fees["phases"]["evEval"]["cost_nano"]
    assert fees["total_nano"] == sum(
        x["cost_nano"] for x in fees["phases"].values()
    ) + sum(x["cost_nano"] for x in fees["interrupted"])
    assert fees["settled_calls"] == sum(x["calls"] for x in fees["phases"].values())


def test_frozen_experiment_contract_and_winners():
    data = report.DATA
    load = report.lab.read
    assert report.run.contract() == load(data / "contract.json")
    result = load(data / "selected.json")
    assert set(result["policies"]) == {"M", "E"}
    assert len(set(report.run.policies(result).values())) == 4
    table = result["selection"]
    for k, w in result["winners"].items():
        assert report.lab.digest(result["policies"][k]) == table[w]["sha256"]
        key = lambda n: (
            table[n]["passes"] - 2 * table[n]["penalties"],
            -table[n]["penalties"],
        )
        assert key(w) == max(map(key, result["entrants"][k]))
