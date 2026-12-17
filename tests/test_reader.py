import json
from copy import deepcopy
from decimal import Decimal

import pytest

from scripts import reader


def test_summary_rescores_all_published_setups():
    summary = reader.build()
    assert summary == json.loads(reader.SUMMARY.read_bytes())
    assert summary["modelCount"] == 12
    models = {m["key"]: m for m in summary["models"]}
    assert len(models) == 19
    for model in models.values():
        assert model["matched"]["tasks"] == 48
        assert model["matched"]["passed"] == sum(
            model[name]["passed"] for name in ("chicago", "philadelphia")
        )
        assert (model["city"]["tasks"], model["errands"]["tasks"]) == (160, 24)
    assert models["gemini-flash"]["city"]["passed"] == 139
    assert models["ember-v2"]["city"]["passed"] == 136
    assert models["luna-low"]["effort"] == "low"
    assert models["luna-low"]["plan"]["full"]["tasks"] == 184
    plans = [
        m["plan"] for m in models.values() if "plan" in m and m["key"] != "luna-low"
    ]
    assert len(plans) == 10
    for plan in plans:
        assert [plan[k]["tasks"] for k in ("probe", "pilot", "full")] == [2, 14, 184]
    assert sum(p["full"]["calls"] for p in plans) == 9845
    total = sum(Decimal(str(p["full"]["usd"])) for p in plans)
    assert round(total, 6) == Decimal("16.793437")


def test_rescoring_rejects_altered_grade():
    case = reader.read("local/cases.json")[0]
    row = next(
        r for r in reader.read("local/results.json") if r["case_id"] == case["id"]
    )
    reader.verify(case, row)
    changed = deepcopy(row)
    changed["turns"][0]["passed"] = not changed["turns"][0]["passed"]
    with pytest.raises(ValueError, match="Grade mismatch"):
        reader.verify(case, changed)


def test_breakdowns_link_to_real_cases_and_count_only_full_passes():
    study = reader.read("study.json")
    cases = {c["id"]: c for c in study["cases"]}
    results = {
        (r["model"], r["case_id"]): r
        for r in study["results"]
        + reader.read("experiment/results.json")
        + reader.read("luna/results.json")
    }
    for model in json.loads(reader.SUMMARY.read_bytes())["models"]:
        assert (
            sum(item["passed"] for item in model["families"].values())
            == model["matched"]["passed"]
        )
        for table, attr, total in (
            ("families", "family", 6),
            ("interruptions", "depth", 16),
        ):
            for key, item in model[table].items():
                cid = item["example"]
                assert str(cases[cid][attr]) == key
                assert reader.passed(results[model["key"], cid]) == (
                    item["passed"] == total
                )
        assert set(model["interruptions"]) == {"0", "6", "18"}
        assert len(model["families"]) == 8


def test_examples_quote_published_prompts_actions_and_replies_verbatim():
    study = reader.read("study.json")
    cases = {c["id"]: c for c in study["cases"] + reader.read("local/cases.json")}
    results = {
        (r["model"], r["case_id"]): r
        for r in study["results"]
        + reader.read("local/results.json")
        + reader.read("experiment/results.json")
        + reader.read("luna/results.json")
    }
    examples = json.loads(reader.SUMMARY.read_bytes())["examples"]
    assert set(examples) == {"CHI-L1B", "T42", "PHL-M83", "T15", "CHI-M11", "PHL-L4B"}
    for cid, example in examples.items():
        index = example["turn"] - 1
        assert example["prompt"] == cases[cid]["turns"][index]["prompt"]
        assert [r["passed"] for r in example["replies"]] == [True, False]
        for reply in example["replies"]:
            result = results[reply["key"], cid]
            assert reply["task_ms"] == result["latency_ms"]
            assert reply["task_usd"] == result["cost_usd"]
            turn = result["turns"][index]
            for field in ("answer", "passed", "decision"):
                assert reply[field] == turn[field]
