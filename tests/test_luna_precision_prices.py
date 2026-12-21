"""Audit the frozen quotes independently of the generator's cent arithmetic."""

import json
import re
from collections import Counter, defaultdict
from decimal import Decimal

from cinnamon_bench.agent import replay
from cinnamon_bench.cases import unique_fields
from scripts.luna_precision_prices import OUTPUT, encode


def cases():
    return [
        json.loads(line, object_pairs_hook=unique_fields)
        for line in OUTPUT.read_bytes().splitlines()
    ]


def test_price_file_and_balance():
    assert encode() == OUTPUT.read_bytes()
    panel = cases()
    assert [c["id"] for c in panel] == [f"U{i:02d}" for i in range(1, 49)]
    turns = [c["turns"][0] for c in panel]
    assert len({t["prompt"] for t in turns}) == 12
    assert (
        len({json.dumps([t["prompt"], t["views"]], sort_keys=True) for t in turns})
        == 48
    )
    assert Counter(t["expected"]["decision"] for t in turns) == {
        "recommend": 12,
        "review": 12,
        "unavailable": 24,
    }
    assert Counter((t["rubric"]["intent"], t["rubric"]["strict"]) for t in turns) == {
        (intent, strict): 12
        for intent in ("pickup", "check")
        for strict in (True, False)
    }


def test_only_one_cent_and_order_change():
    groups = defaultdict(dict)
    for c in cases():
        assert c["skill"] == "price" and c["family"] == "pickup"
        assert c["pair"] == c["group"] and c["group"].startswith("price-")
        assert c["depth"] == 0 and c["interruptions"] == [] and len(c["turns"]) == 1
        groups[c["group"]][c["side"], c["render"]] = c["turns"][0]
    assert len(groups) == 12
    for variants in groups.values():
        assert variants.keys() == {(0, 0), (0, 1), (1, 0), (1, 1)}
        for side in (0, 1):
            a, b = variants[side, 0], variants[side, 1]
            reversed_views = {name: rows[::-1] for name, rows in a["views"].items()}
            assert a["views"] != reversed_views
            assert b == dict(a, views=reversed_views)
        a, b = variants[0, 0], variants[1, 0]
        assert a["prompt"] == b["prompt"]
        assert a["proofs"] == b["proofs"]
        assert a["expected"]["decision"] != b["expected"]["decision"]
        assert abs(a["rubric"]["total_cents"] - b["rubric"]["total_cents"]) == 1
        edits = []
        for view in a["views"]:
            for x, y in zip(a["views"][view], b["views"][view], strict=True):
                assert x.keys() == y.keys()
                edits.extend((x["id"], k) for k in x if x[k] != y[k])
        assert len(edits) == 1 and edits[0][0] == a["proofs"][0][0]
        assert edits[0][1] in ("fee_per_order_usd", "unit_usd")


def test_visible_quotes_and_reference():
    words = {1: "one", 2: "two", 3: "three", 4: "four", 6: "six", 7: "seven"}
    for case in cases():
        t = case["turns"][0]
        r, views = t["rubric"], t["views"]
        assert views.keys() == {"availability", "search", "trip"}
        assert t["required_reads"] == ["availability"]
        assert r.keys() == {
            "total_cents",
            "limit_cents",
            "strict",
            "quantity",
            "intent",
        }
        assert all(
            type(r[k]) is int for k in ("total_cents", "limit_cents", "quantity")
        )
        assert type(r["strict"]) is bool and r["intent"] in ("pickup", "check")
        ids = [row["id"] for rows in views.values() for row in rows]
        assert len(ids) == len(set(ids))
        assert all(re.fullmatch(r"r[0-9a-f]{10}", key) for key in ids)
        for rows in views.values():
            for row in rows:
                assert not r.keys() & row.keys()

        prompt = t["prompt"]
        assert "final" in prompt and "dollar" in prompt
        assert bool(re.search(r"\b(under|below|less than)\b", prompt)) == r["strict"]
        assert ("pickup" in prompt) == (r["intent"] == "pickup")
        (cap,) = re.findall(r"\$(\d+\.\d\d)", prompt)
        assert Decimal(cap) * 100 == r["limit_cents"]
        quantity = r["quantity"]
        assert re.search(rf"\b{quantity}\b", prompt) or (
            quantity in words and re.search(rf"\b{words[quantity]}\b", prompt)
        )

        for row in views["availability"]:
            assert row.keys() <= {
                "id",
                "site",
                "item",
                "stock",
                "unit_usd",
                "fee_per_order_usd",
                "min_billable_units",
            }
            for field in ("unit_usd", "fee_per_order_usd"):
                assert re.fullmatch(r"\d+\.\d{2}", row[field])
                assert Decimal(row[field]) > 0
            assert ("minimum" in prompt) == ("min_billable_units" in row)
            assert type(row.get("min_billable_units", 0)) is int

        # Match singular inventory names against the customer's plural wording.
        normalized = prompt.replace("pairs of", "pair of").replace(
            "yards of", "yard of"
        )
        (quote,) = [
            row
            for row in views["availability"]
            if row["site"] in prompt and row["item"] in normalized
        ]
        assert t["proofs"] == [[quote["id"]]] == [t["expected"]["evidence"]]
        if r["intent"] == "pickup":
            assert quote["stock"] >= quantity
        units = max(quantity, quote.get("min_billable_units", 0))
        total = units * Decimal(quote["unit_usd"]) + Decimal(quote["fee_per_order_usd"])
        assert total * 100 == r["total_cents"]
        fits = total < Decimal(cap) if r["strict"] else total <= Decimal(cap)
        decision = "review" if r["intent"] == "pickup" else "recommend"
        assert t["expected"]["decision"] == (decision if fits else "unavailable")
        assert t["reference"].startswith("Yes." if fits else "No.")
        assert re.findall(r"\$\d+\.\d\d", t["reference"]) == [f"${total:.2f}"]


def test_price_offline_replay():
    for case in cases():
        trace = replay(case)
        (turn,) = trace["turns"]
        assert trace["passed"] and not turn["critical"]
        assert turn["reads"] == ["availability"]
        assert [e["kind"] for e in turn["events"]] == ["read", "decide"]
