"""Offline reconstruction of the published Low-only experiment."""

import json
from collections import Counter
from pathlib import Path

import pytest

from scripts import luna_lab as lab
from scripts import luna_lab_fresh as fresh
from scripts import luna_lab_judge as judge
from scripts import luna_lab_report as report
from scripts import luna_lab_stats as stats
from scripts import luna_lab_train as train


def get(name):
    return lab.read(lab.DATA / (name + ".json"))


def test_contracts_and_public_results():
    rows = get("runs")
    report.verify_rows(rows)
    with pytest.raises(ValueError):
        report.verify_rows(rows[1:])
    assert len(rows) == 1656
    for r in rows:
        assert r["effort"] == "low"
        assert not {
            "answer",
            "dialogue",
            "trace",
            "prompt",
            "events",
            "reference",
            "evidence",
        }.intersection(r)
        for shadow in ("shadow", "original_shadow"):
            assert set(r[shadow]) == {"passed", "critical", "issues", "abstain"}
    result = stats.analyze(rows)
    assert result == get("results")
    assert [
        (k, pair)
        for k, panel in result["panels"].items()
        for pair, v in panel["comparisons"].items()
        if v["primary"]
    ] == [("J", "M_vs_B")]
    assert get("protocol") == {panel: report.expected(panel)[2] for panel in "JP"}
    assert get("search-protocol")["split"] == lab.digest(list(train.split()))
    assert get("search-protocol")["host"] == lab.host()
    assert lab.host()["route"] == ["gpt-6-luna", "low", 512]


def test_charge_totals():
    ledger = get("accounting")
    phases = ledger["phases"]
    assert ledger["cost_or_reserved_nano"] == sum(
        p["cost_nano"] for p in phases.values()
    ) + sum(r["cost_or_reserved_nano"] for r in ledger["interrupted"])
    for panel in "JP":
        rows = [r for r in get("runs") if r["panel"] == panel]
        p = phases["eval" + panel]
        assert p["visits"] == len(rows)
        for k in ("calls", "cost_nano"):
            assert p[k] == sum(r[k] for r in rows)
    selected = get("selected")
    assert [s["seed"] for s in selected["seeds"]] == list(lab.SEEDS)
    for stage, key in (("search", "visits"), ("proposal", "proposals")):
        assert phases[stage]["visits"] == sum(
            s[k][key] for s in selected["seeds"] for k in ("M", "E")
        )
    assert phases["selection"]["visits"] == sum(
        s["n"] for s in selected["selection"].values()
    )


@pytest.mark.parametrize("source", judge.SOURCES)
def test_judge_fixtures_and_blinding(source):
    items = judge.load(source)
    phase = "judge" + source
    data = get(phase)
    assert data["lock"] == {
        "source": lab.digest(items),
        "code": lab.g.digest(Path(judge.__file__).read_bytes()),
        "rubric": lab.digest(judge.RUBRIC),
        "host": lab.host(),
    }
    cost = 0
    for (case, item), result in zip(items, data["rows"], strict=True):
        for k in ("case_id", "turn", "target", "category"):
            assert result[k] == item[k]
        assert judge.predicted_v2(case, item) == result["v2"]
        prompts = [
            json.loads(judge.inputs(case, item, flag)[1]["content"])
            for flag in (False, True)
        ]
        assert set(prompts[0]) == {"request", "prior", "reference", "candidate"}
        turn = case["turns"][item["turn"]]
        assert prompts[1].pop("read_results") == {
            k: turn["views"][k] for k in turn["required_reads"]
        }
        assert prompts[0] == prompts[1]
        cost += result["reference_cost_nano"] + result["records_cost_nano"]
    assert data["targets"] == dict(Counter(r["target"] for r in data["rows"]))
    assert data["metrics"] == {
        k: judge.summarize(data["rows"], k) for k in ("v2", "reference", "records")
    }
    receipt = get("accounting")["phases"][phase]
    assert cost == data["cost_nano"] == receipt["cost_nano"]
    assert receipt["calls"] == 2 * len(items)


def test_unopened_replay():
    assert fresh.evaluate() == get("claims-fresh")


def test_alternate_proof_changes_only_full_lane_schedule():
    case = next(c for c in lab.data("P") if c["id"] == "P07")
    turn = case["turns"][0]
    records = turn["views"]["availability"]
    schedule = [r["id"] for r in records if r["resource"] == "lane 5"]
    wrong = next(r["id"] for r in records if r["resource"] != "lane 5")

    def visit(evidence, decision="unavailable"):
        return {
            "case_id": "P07",
            "panel": "P",
            "arm": "B",
            "critical": False,
            "passed": False,
            "dialogue": [
                {
                    "decision": decision,
                    "reads": ["availability"],
                    "answer": "No opening",
                    "evidence": evidence,
                }
            ],
        }

    rows = [
        visit(schedule),
        visit(schedule + [wrong]),
        visit(schedule[1:]),
        visit(schedule, "recommend"),
        dict(visit(schedule), critical=True),
        dict(visit(schedule), case_id="P20"),
    ]
    assert report.sensitivity(rows)["arms"]["B"] == {
        "published": 0,
        "additional": 1,
        "alternative": 1,
    }
    for a, t in get("sensitivity")["arms"].items():
        assert t["published"] == get("results")["panels"]["P"]["arms"][a]["passed"]
        assert t["published"] + t["additional"] == t["alternative"]
