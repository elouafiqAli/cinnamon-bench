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
    assert len(models) == 18
    for model in models.values():
        assert model["matched"]["tasks"] == 48
        assert model["matched"]["passed"] == sum(
            model[name]["passed"] for name in ("chicago", "philadelphia")
        )
        assert (model["city"]["tasks"], model["errands"]["tasks"]) == (160, 24)
    assert models["gemini-flash"]["city"]["passed"] == 139
    assert models["ember-v2"]["city"]["passed"] == 136
    plans = [m["plan"] for m in models.values() if "plan" in m]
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
