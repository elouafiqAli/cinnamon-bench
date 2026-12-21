"""Independent pilot checks must catch errors an oracle can faithfully replay."""

import pytest

from cinnamon_bench import agent
from scripts import luna_lab_validate as lab


@pytest.fixture
def bank():
    return lab.load()


def _case(bank, group, side=0, render=0):
    return next(
        c
        for c in bank
        if c["group"] == group and c["side"] == side and c["render"] == render
    )


def test_frozen_pilot(bank):
    result = lab.validate(bank)
    assert result["groups"] == 12
    assert result["source_checked_turns"] == 56
    assert result["shortcut"] == {"correct": 6, "n": 12, "accuracy": 0.5}
    assert result["mix"]["menu_only_correct"] == 18
    assert result["mix"]["menu_equals_required_reads"] == 0
    assert result["overlap"]["prior_cases"] == 316
    assert result["replay"] == {
        "clean": 48,
        "rejected": {
            "action": 56,
            "evidence": 56,
            "execution": 56,
            "forbidden_read": 4,
            "missing_read": 52,
            "negated_total": 8,
            "wrong_total": 8,
        },
        "published_accepts": {"execution": 56, "negated_total": 8, "wrong_total": 8},
    }


@pytest.mark.parametrize(
    "field,value",
    [
        ("id", "P99"),
        ("side", True),
        ("render", 2),
        ("group", "other"),
        ("suite", "test"),
        ("skill", "join"),
    ],
)
def test_invalid_siblings(bank, field, value):
    _case(bank, "guild-hours")[field] = value
    with pytest.raises(ValueError):
        lab.validate(bank)


def test_missing_sibling(bank):
    _case(bank, "guild-hours")["side"] = 1
    with pytest.raises(ValueError, match="missing sibling"):
        lab.validate(bank)


def test_order_and_fact_must_be_separate(bank):
    _case(bank, "swim-lane", render=1)["turns"][0]["prompt"] += " Please."
    with pytest.raises(ValueError, match="pure row shuffle"):
        lab.validate(bank)
    _case(bank, "swim-lane")["turns"][0]["prompt"] += " Please."
    with pytest.raises(ValueError, match="exactly one"):
        lab.validate(bank)


def test_reject_menu_shortcut(bank):
    skills = lab._groups(bank)
    _case(bank, "poster-order")["turns"][0]["views"].pop("trip")
    with pytest.raises(ValueError, match="menu reveals"):
        lab._shortcut(skills)


@pytest.mark.parametrize(
    "group,side,error",
    [
        ("poster-order", 0, "rubric"),
        ("swim-lane", 0, "Non-contiguous"),
        ("weaving-visit", 1, "permission"),
        ("helmet-shop", 1, "reference"),
        ("boot-fitting", 1, "evidence"),
        ("ferry-time", 1, "action"),
        ("guild-hours", 0, "conflicting"),
    ],
)
def test_faulty_key_can_pass_oracle(bank, group, side, error):
    for render in range(2):
        case = _case(bank, group, side, render)
        t = case["turns"][-1]
        if group == "poster-order":
            t["rubric"]["total_cents"] += 1
            t["reference"] = t["reference"].replace("44.99", "45.00")
        elif group == "swim-lane":
            row = next(r for r in t["views"]["availability"] if r["start"] == "07:00")
            row["minutes"] = 19
        elif group == "weaving-visit":
            t.pop("authorized_views")
        elif group == "helmet-shop":
            t["reference"] = t["reference"].replace("Amber", "Green")
        elif group == "boot-fitting":
            t["expected"]["evidence"] = [
                r["id"]
                for r in t["views"]["my_reservations"]
                if r["status"] == "cancelled"
            ]
        elif group == "ferry-time":
            t["expected"] = {"decision": "unknown", "evidence": []}
        else:
            for r in case["turns"][0]["views"]["search"]:
                r["opens"] = "10:00"
        assert agent.replay(case)["passed"]
        with pytest.raises(ValueError, match=error):
            lab._review(case)


def test_reject_reused_entity(bank):
    turns = _case(bank, "weaving-visit")["turns"]
    turns[0]["views"]["search"][0]["venue"] = "Pearl Workshop"  # earlier training
    with pytest.raises(ValueError, match="Reused entity"):
        lab._overlap(bank)
