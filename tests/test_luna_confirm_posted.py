"""Frozen case integrity, price arithmetic and offline replay."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import product

from cinnamon_bench import agent
from cinnamon_bench.cases import unique_fields
from scripts import luna_confirm_posted as posted

SHA256 = "1bb604ce6eade72d5aeca1fd3ab189fbb201f3ec503fe73f973578bafde3eb2e"


def cases():
    return [
        json.loads(line, object_pairs_hook=unique_fields)
        for line in posted.OUTPUT.read_bytes().splitlines()
    ]


def test_posted_frozen():
    data = posted.OUTPUT.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == SHA256
    assert data == posted.serialize()
    assert [c["id"] for c in cases()] == [f"F{i:02}" for i in range(1, 49)]
    assert len({c["city"] for c in cases()}) == 12
    assert {c["skill"] for c in cases()} == {"tariff"}


def test_posted_pairs():
    groups = defaultdict(dict)
    for case in cases():
        assert case["group"] == case["pair"]
        (turn,) = case["turns"]
        groups[case["group"]][case["side"], case["render"]] = turn
    assert len(groups) == 12
    for variants in groups.values():
        assert set(variants) == set(product(range(2), repeat=2))
        for side in (0, 1):
            a, b = variants[side, 0], variants[side, 1]
            assert b == {**a, "views": {k: v[::-1] for k, v in a["views"].items()}}
        a, b = variants[0, 0], variants[1, 0]
        assert a["prompt"] == b["prompt"]
        assert a["proofs"] == b["proofs"]
        assert a["expected"]["decision"] != b["expected"]["decision"]
        assert a["rubric"]["total_cents"] != b["rubric"]["total_cents"]
        assert a["rubric"]["limit_cents"] in {
            v["rubric"]["total_cents"] for v in (a, b)
        }
        changed = []
        for view, rows in a["views"].items():
            for old, new in zip(rows, b["views"][view], strict=True):
                assert old.keys() == new.keys() and old["id"] == new["id"]
                changed.extend(old["id"] for k in old if old[k] != new[k])
        assert len(changed) == 1 and changed[0] in a["expected"]["evidence"]


def test_posted_proofs_and_budget():
    kinds = Counter()
    strict_counts = Counter()
    for case in cases():
        (t,) = case["turns"]
        assert t["required_reads"] == ["search"]
        assert set(t["views"]) == {"search", "trip", "availability"}
        ids = [r["id"] for rows in t["views"].values() for r in rows]
        assert len(ids) == len(set(ids))
        assert all(re.fullmatch(r"r[0-9a-f]{10}", key) for key in ids)
        assert t["proofs"] == [t["expected"]["evidence"]]
        rows = {r["id"]: r for r in t["views"]["search"]}
        unit, extra = [rows[k] for k in t["proofs"][0]]
        rubric = t["rubric"]
        q = rubric["quantity"]
        if "tariff" in unit:
            kinds["split"] += 1
            assert unit["site"] == extra["site"] and unit["site"] in t["prompt"]
            assert unit.get("category", "") == extra.get("category", "")
            assert unit.get("category", "") in t["prompt"]
            assert extra["tariff"] == "mandatory fee once per order"
            total = (Decimal(unit["usd"]) * q + Decimal(extra["usd"])) * 100
        elif "each_cents" in unit:
            kinds["offer"] += 1
            assert q == 10 and "fourth" in extra["offer"]
            total = 8 * unit["each_cents"]
        elif "cents_per_pound" in unit:
            kinds["minimum"] += 1
            total = max(
                unit["cents_per_pound"] * q, extra["minimum_bill_cents_per_load"]
            )
        else:
            kinds["deposits"] += 1
            total = (
                q * unit["drink_cents_per_bottle"]
                + q * extra["refundable_deposit_cents_per_bottle"]
            )
        assert total == rubric["total_cents"]
        assert rubric["intent"] == "check"
        cap = rubric["limit_cents"]
        assert f"${cap / 100:.2f}" in t["prompt"]
        assert "yes or no" in t["prompt"] and "total" in t["prompt"]
        strict_counts[rubric["strict"]] += 1
        fits = total < cap or (total == cap and not rubric["strict"])
        assert t["expected"]["decision"] == ("recommend" if fits else "unavailable")
        assert (
            t["reference"]
            == f"{'Yes' if fits else 'No'}. The total is ${total / 100:.2f}."
        )
    assert kinds == {"split": 36, "offer": 4, "minimum": 4, "deposits": 4}
    assert strict_counts == {True: 24, False: 24}


def test_posted_offline_replay():
    for case in cases():
        result = agent.replay(case)
        assert result["passed"], case["id"]
        (out,) = result["turns"]
        assert out["reads"] == ["search"]
        assert out["answer"] == case["turns"][0]["reference"]
        assert not out["critical"]
