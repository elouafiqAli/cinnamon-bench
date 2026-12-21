"""Check the frozen price panel without consulting a policy, model, or grader."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import product
from math import ceil

from scripts import luna_stress_posted as posted

SHA256 = "77951dd5d96e5c3528db2787b00258b71033555f39210137901ce0cc13e1bdba"


def cases():
    return [json.loads(line) for line in posted.OUTPUT.read_bytes().splitlines()]


def test_stress_price_freeze():
    data = posted.OUTPUT.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == SHA256
    assert posted.serialize() == data
    rows = cases()
    assert [c["id"] for c in rows] == [f"J{i:02}" for i in range(1, 49)]
    assert len({c["city"] for c in rows}) == 12
    assert len({c["turns"][0]["prompt"] for c in rows}) == 12
    assert all(
        c["suite"] == "fresh" and c["skill"] == "tariff" and c["family"] == "tariffs"
        for c in rows
    )


def test_paired_counterfactuals_and_reversed_lists():
    groups = defaultdict(dict)
    for case in cases():
        (t,) = case["turns"]
        assert case["group"] == case["pair"]
        groups[case["group"]][case["side"], case["render"]] = t
    assert len(groups) == 12
    for variants in groups.values():
        assert set(variants) == set(product((0, 1), repeat=2))
        for side in (0, 1):
            a, b = variants[side, 0], variants[side, 1]
            assert b == {
                **a,
                "views": {k: rows[::-1] for k, rows in a["views"].items()},
            }
        a, b = variants[0, 0], variants[1, 0]
        assert a["prompt"] == b["prompt"]
        assert a["proofs"] == b["proofs"]
        assert a["expected"]["decision"] != b["expected"]["decision"]
        assert {k for k, v in a["rubric"].items() if b["rubric"][k] != v} == {
            "total_cents"
        }
        changed = []
        for k, rows in a["views"].items():
            for x, y in zip(rows, b["views"][k], strict=True):
                assert x.keys() == y.keys() and x["id"] == y["id"]
                changed.extend(x["id"] for key in x if x[key] != y[key])
        assert len(changed) == 1 and changed[0] in a["expected"]["evidence"]


def test_independent_arithmetic_and_polarity():
    kinds, decisions, equality = Counter(), Counter(), Counter()
    for case in cases():
        (t,) = case["turns"]
        assert t["required_reads"] == ["search"]
        assert set(t["views"]) == {"search", "trip", "availability"}
        ids = [row["id"] for rows in t["views"].values() for row in rows]
        assert len(set(ids)) == len(ids)
        assert all(re.fullmatch(r"r[0-9a-f]{10}", key) for key in ids)
        assert t["proofs"] == [t["expected"]["evidence"]]
        records = {row["id"]: row for row in t["views"]["search"]}
        first, second = (records[key] for key in t["expected"]["evidence"])
        r = t["rubric"]
        q = r["quantity"]
        if "tariff" in first:
            kinds["two rates"] += 1
            assert first["site"] == second["site"] and first["site"] in t["prompt"]
            assert first.get("category", "") == second.get("category", "")
            assert first.get("category", "") in t["prompt"]
            assert second["tariff"] == "mandatory fee once per order"
            cents = 100 * (q * Decimal(first["usd"]) + Decimal(second["usd"]))
        elif "first_hour_usd" in first:
            kinds["time blocks"] += 1
            assert (
                first["studio"] == second["studio"] and first["studio"] in t["prompt"]
            )
            assert first["room"] == second["room"] == "piano"
            blocks = ceil((q - 60) / 15)
            cents = 100 * (
                Decimal(first["first_hour_usd"])
                + blocks
                * Decimal(second["each_started_15_minutes_after_first_hour_usd"])
            )
        elif "card" in second:
            kinds["discount"] += 1
            assert first["store"] == second["store"] and first["store"] in t["prompt"]
            assert (
                second["card"] == "student" and second["applies_to"] == "all notebooks"
            )
            full = 100 * q * Decimal(first["price_each_usd"])
            cents = full - full * second["percent_off_purchase_total"] / 100
        else:
            kinds["pack size"] += 1
            assert (
                first["retailer"] == second["retailer"]
                and first["retailer"] in t["prompt"]
            )
            assert first["item"] == second["item"] == "paper bowls"
            cents = ceil(q / second["pieces_per_pack"]) * first["pack_price_cents"]
        assert r["intent"] == "check" and r["total_cents"] == cents
        cap = r["limit_cents"]
        assert (
            Decimal(re.findall(r"\$([0-9]+(?:\.[0-9]{2})?)", t["prompt"])[0]) * 100
            == cap
        )
        fits = cents < cap or (cents == cap and not r["strict"])
        assert t["expected"]["decision"] == ("recommend" if fits else "unavailable")
        assert (
            t["reference"]
            == f"{'Yes' if fits else 'No'}. The total is ${cents / 100:.2f}."
        )
        decisions[r["strict"], case["side"], fits] += 1
        if cents == cap:
            equality[r["strict"]] += 1
    assert kinds == {"two rates": 36, "time blocks": 4, "discount": 4, "pack size": 4}
    assert equality == {True: 8, False: 8}
    assert decisions == dict.fromkeys(product((False, True), (0, 1), (False, True)), 6)
