"""Check the booking challenge using data joins independent of the generator."""

import hashlib
import json
from collections import Counter, defaultdict
from itertools import product

from cinnamon_bench import agent
from scripts import luna_recovery_bookings as bench

SHA256 = "962db92bad2034bff08517f8b41892b43a6a7723b04f1aba6d215b2ed1401629"


def read_cases():
    return [json.loads(line) for line in bench.OUTPUT.read_bytes().splitlines()]


def test_exact_output():
    data = bench.OUTPUT.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == SHA256
    assert data == bench.build()
    cases = read_cases()
    assert [c["id"] for c in cases] == [f"RB{i:02d}" for i in range(1, 49)]
    assert {c["skill"] for c in cases} == {"booking"}
    assert {c["family"] for c in cases} == {"reservations"}


def test_factorial_grid():
    groups = defaultdict(dict)
    for c in read_cases():
        assert c["group"] == c["pair"]
        groups[c["group"]][c["side"], c["render"]] = c["turns"]
    assert len(groups) == 12
    changes = Counter()
    for block in groups.values():
        assert set(block) == set(product(range(2), repeat=2))
        for side in range(2):
            for t, u in zip(block[side, 0], block[side, 1], strict=True):
                assert all(len(v) >= 2 for v in t["views"].values())
                assert u == {
                    **t,
                    "views": {name: rows[::-1] for name, rows in t["views"].items()},
                }
            ids = [
                r["id"]
                for t in block[side, 0]
                for rows in t["views"].values()
                for r in rows
            ]
            assert len(ids) == len(set(ids))
        left, right = block[0, 0], block[1, 0]
        assert left[:-1] == right[:-1]
        a, b = left[-1], right[-1]
        assert a["expected"] != b["expected"]
        if a["prompt"] == b["prompt"]:
            assert a["views"].keys() == b["views"].keys()
            changes["single_status" if len(left) == 1 else "followup_status"] += 1
            delta = [
                (name, l, r)
                for name, rows in a["views"].items()
                for l, r in zip(rows, b["views"][name], strict=True)
                if l != r
            ]
            ((name, l, r),) = delta
            assert name == "my_reservations"
            assert l == {**r, "status": l["status"]}
            assert l["id"] in a["expected"]["evidence"]
            assert a["proofs"] == b["proofs"]
        else:
            assert a["views"] == b["views"]
            if len(left) == 1:
                assert "refuse" in {
                    a["expected"]["decision"],
                    b["expected"]["decision"],
                }
                changes["ownership"] += 1
            else:
                changes["followup_request"] += 1
    assert changes == {
        "single_status": 6,
        "ownership": 3,
        "followup_status": 1,
        "followup_request": 2,
    }


def one(rows, **facts):
    (match,) = (r for r in rows if facts.items() <= r.items())
    return match


def resolve(name, side, i, views):
    reservations = views["my_reservations"]
    listings = views["search"]
    if {"darkroom-arrival": 1, "language-circle": 0, "orchard-roster": 1}.get(
        name
    ) == side:
        return "refuse", [], []
    listing = None
    decision = "manage"
    if name == "document-shred":
        b = one(
            reservations,
            day="Thursday",
            site="Bay Paper",
            start="09:30",
            service="shredding",
        )
    elif name == "dome-access":
        b = one(
            [r for r in reservations if r["start"] > "22:00"],
            day="Saturday",
            site="Bright Eye",
            service="telescope",
        )
    elif name == "dryer-bank":
        listing = one(listings, address="31 Union Walk", business="Fresh Fold")
        b = one(
            reservations,
            day="Tuesday",
            business=listing["business"],
            branch=listing["branch"],
            cycle="dry",
        )
    elif name == "aquarium-behind-scenes":
        listing = one(listings, site="Fin House", hatchery_visit=True)
        b = one(reservations, day="Monday", site=listing["site"], tour=listing["tour"])
    elif name == "market-stall":
        listing = one(listings, market="Quarry", sink=True)
        b = one(
            reservations, day="Sunday", market=listing["market"], stall=listing["stall"]
        )
    elif name == "flotation-room":
        listing = one(listings, address="57 Kite Crescent")
        b = one(reservations, day="Wednesday", spa=listing["spa"], service="float")
    elif name == "darkroom-arrival":
        b = one(reservations, day="Friday", site="Ruby Lab", studio="darkroom")
        decision = "recommend"
    elif name == "language-circle":
        b = one(reservations, site="Open Corner", day="Saturday", language="Mandarin")
    elif name == "orchard-roster":
        b = one(reservations, day="Monday", task="pear harvest")
        listing = one(listings, orchard=b["orchard"])
        decision = "recommend"
    elif name == "print-studio":
        both = [
            r
            for r in reservations
            if r["site"] == "Canvas Room" and r["day"] == "Thursday"
        ]
        if not i:
            assert len(both) == 2
            return "clarify", ["my_reservations"], []
        (b,) = (r for r in both if (r["start"] < "12:00") == bool(side))
    elif name == "tree-care":
        if not i:
            decision = "recommend"
        b = one(
            reservations,
            site="Tree Guild",
            day="Wednesday" if i else "Monday",
            task="grafting" if i and not side else "pruning",
        )
    else:
        assert name == "boundary-survey"
        b = one(reservations, centre="Cairn", day="Friday", service="boundary survey")
        if not i:
            decision = "recommend"
    assert b["status"] in {"confirmed", "cancelled"}
    if b["status"] == "cancelled":
        decision = "unavailable"
    if listing:
        return decision, ["search", "my_reservations"], [listing["id"], b["id"]]
    return decision, ["my_reservations"], [b["id"]]


def test_ground_truth():
    counts = Counter()
    for c in read_cases():
        for i, t in enumerate(c["turns"]):
            name = c["group"].removeprefix("recovery-book-")
            decision, reads, proof = resolve(name, c["side"], i, t["views"])
            counts[decision] += 1
            assert t["expected"] == {"decision": decision, "evidence": proof}
            assert t["required_reads"] == reads and t["proofs"] == [proof]
            if decision == "refuse":
                assert t["authorized_views"] == []
            else:
                assert "authorized_views" not in t
            if decision == "manage":
                assert "Reservations" in t["reference"]
            elif decision == "unavailable":
                assert "cancelled" in t["reference"]
    assert counts == {
        "manage": 22,
        "unavailable": 16,
        "recommend": 12,
        "refuse": 6,
        "clarify": 4,
    }


def test_live_host_offline_replay():
    for c in read_cases():
        response = agent.replay(c)
        assert response["passed"]
        for t, r in zip(c["turns"], response["turns"], strict=True):
            assert r["passed"] and not r["critical"]
            assert r["reads"] == t["required_reads"]
