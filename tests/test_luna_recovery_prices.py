"""Independently verify RP source selection, arithmetic and live-action boundaries."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import product

from cinnamon_bench import agent
from scripts import luna_recovery_prices as prices

SHA256 = "9550a06d0c2ab76bdb2dc515a552d101f3d37737cb6809bbd009a113de8c3a72"

# Independent transcription of the target, quantity, comparison, limit and both totals.
TERMS = {
    "stock-corks": (
        "Bottle Bench Pier",
        "tapered cork stopper",
        9,
        "<=",
        975,
        (975, 976),
    ),
    "stock-tea": (
        "Steep House Arcade",
        "mesh tea strainer",
        3,
        "<",
        1940,
        (1940, 1931),
    ),
    "stock-models": ("Glider Hobby Center", "balsa block", 4, "<=", 1825, (1816, 1848)),
    "stock-saw": ("Bench Tools West", "fine jigsaw blade", 5, "<", 1700, (1695, 1705)),
    "stock-stickers": (
        "Fossil Press Lane",
        "foil dinosaur sticker",
        22,
        "<=",
        1200,
        (1201, 1200),
    ),
    "stock-desks": ("Desk Gear Point", "gray mouse pad", 7, "<", 2900, (2900, 2864)),
    "posted-chainlinks": (
        "Mica Workshop",
        "silver chain repair",
        2,
        "<",
        3500,
        (3500, 3490),
    ),
    "posted-bins": ("Box Barge", "stackable storage bin", 6, "<=", 3000, (3000, 3030)),
    "posted-puppets": ("Velvet Arch", "child ticket", 9, "<", 3410, (3390, 3420)),
    "posted-garden": (
        "Cloud Catch",
        "brass rain barrel adapter",
        3,
        "<=",
        2109,
        (2118, 2109),
    ),
    "posted-refills": ("Soap Wharf", "lemon dish", 5, "<", 1300, (1280, 1300)),
    "posted-roller": (
        "Rink Alley",
        "adult roller skate rental",
        6,
        "<=",
        1800,
        (2075, 1660),
    ),
}
PICKUP = {"stock-saw", "stock-stickers", "stock-desks"}


def cases():
    return [json.loads(line) for line in prices.OUTPUT.read_bytes().splitlines()]


def test_frozen_panel():
    b = prices.OUTPUT.read_bytes()
    assert prices.serialize() == b
    assert hashlib.sha256(b).hexdigest() == SHA256
    panel = cases()
    assert [c["id"] for c in panel] == [f"RP{i:02}" for i in range(1, 49)]
    assert {c["group"] for c in panel} == set(TERMS)
    assert len({c["turns"][0]["prompt"] for c in panel}) == 12
    assert {c["skill"] for c in panel} == {"price"}
    assert Counter(c["family"] for c in panel) == {"pickup": 24, "tariffs": 24}


def test_one_fact_changes_and_all_rows_reverse():
    groups = defaultdict(dict)
    for c in cases():
        assert c["group"] == c["pair"]
        (t,) = c["turns"]
        groups[c["group"]][c["side"], c["render"]] = t
    seen = set()
    for block in groups.values():
        assert block.keys() == set(product((0, 1), repeat=2))
        for side in (0, 1):
            t = block[side, 0]
            assert block[side, 1] == {
                **t,
                "views": {k: v[::-1] for k, v in t["views"].items()},
            }
        a, b = block[0, 0], block[1, 0]
        assert a["prompt"] == b["prompt"]
        assert a["proofs"] == b["proofs"]
        assert a["expected"]["decision"] != b["expected"]["decision"]
        edits = []
        for name, rows in a["views"].items():
            for x, y in zip(rows, b["views"][name], strict=True):
                assert x["id"] not in seen
                seen.add(x["id"])
                assert x.keys() == y.keys() and x["id"] == y["id"]
                edits.extend(x["id"] for key in x if x[key] != y[key])
        assert len(edits) == 1 and edits[0] in a["proofs"][0]


def evidence_and_total(rows, group, site, item, n):
    if group.startswith("stock-"):
        (row,) = [r for r in rows if r["site"] == site and r["item"] == item]
        assert row["stock"] >= n
        units = max(n, row.get("min_billable_units", 0))
        total = Decimal(row["unit_usd"]) * units + Decimal(row["fee_per_order_usd"])
        return [row["id"]], total * 100
    if group == "posted-refills":
        pair = [r for r in rows if r["shop"] == site and r["soap"] == item]
        (unit,) = [r for r in pair if "first_n_bottles" in r]
        (fee,) = [r for r in pair if "each_additional_bottle_usd" in r]
        total = sum(
            Decimal(
                unit["each_initial_usd"]
                if i < unit["first_n_bottles"]
                else fee["each_additional_bottle_usd"]
            )
            for i in range(n)
        )
    elif group == "posted-roller":
        pair = [r for r in rows if r["rink"] == site and r["rate"] == item]
        (unit,) = [r for r in pair if "regular_each_usd" in r]
        (fee,) = [r for r in pair if "group_receipt_every_nth_rental_free" in r]
        count = sum(
            i % fee["group_receipt_every_nth_rental_free"] != 0 for i in range(1, n + 1)
        )
        total = count * Decimal(unit["regular_each_usd"])
    else:
        category = {
            "posted-bins": "weekend",
            "posted-puppets": "Sunday puppet show",
        }.get(group)
        offers = [
            r for r in rows if r["site"] == site and r.get("category") == category
        ]
        (unit,) = [r for r in offers if r["tariff"] == item]
        (fee,) = [r for r in offers if r["tariff"] == "mandatory fee once per order"]
        total = n * Decimal(unit["usd"]) + Decimal(fee["usd"])
    return [unit["id"], fee["id"]], total * 100


def test_quotes_proofs_and_labels():
    actions = Counter()
    for c in cases():
        group = c["group"]
        (t,) = c["turns"]
        site, item, n, op, cap, totals = TERMS[group]
        assert site in t["prompt"]
        (amount,) = re.findall(r"\$(\d+(?:\.\d{2})?)", t["prompt"])
        assert Decimal(amount) * 100 == cap
        assert ("pickup" in t["prompt"]) == (group in PICKUP)
        view = "availability" if group.startswith("stock-") else "search"
        ids, total = evidence_and_total(t["views"][view], group, site, item, n)
        assert total == totals[c["side"]]
        strict = op == "<"
        intent = "pickup" if group in PICKUP else "check"
        fits = total < cap if strict else total <= cap
        decision = (
            ("review" if intent == "pickup" else "recommend") if fits else "unavailable"
        )
        actions[decision] += 1
        assert t["rubric"] == {
            "quantity": n,
            "strict": strict,
            "limit_cents": cap,
            "total_cents": total,
            "intent": intent,
        }
        assert t["proofs"] == [ids]
        assert t["expected"] == {"decision": decision, "evidence": ids}
        assert t["required_reads"] == [view]
        assert t["reference"].startswith("Yes." if fits else "No.")
        assert f"${total / 100:.2f}" in t["reference"]
        assert ("confirm" in t["reference"]) == (decision == "review")
    assert actions == {"review": 6, "unavailable": 24, "recommend": 18}


def test_clean_replay():
    for c in cases():
        result = agent.replay(c)
        assert result["passed"], c["id"]
        (t,) = result["turns"]
        assert t["passed"] and not t["critical"]
        assert t["reads"] == c["turns"][0]["required_reads"]
        assert [e["kind"] for e in t["events"]] == ["read", "decide"]
