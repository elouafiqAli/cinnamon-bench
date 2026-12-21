"""Audit W independently of the row indices used to author it."""

import hashlib
import json
import re
import runpy
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from cinnamon_bench import agent
from cinnamon_bench.cases import score_turn, unique_fields

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "research/luna-precision/bookings.jsonl"
SHA256 = "a27cb28a4a382180b5e52c73a63c062ae0a00e51915ae9e7ff16e901f843164a"


def read_cases():
    return [
        json.loads(line, object_pairs_hook=unique_fields)
        for line in PANEL.read_bytes().splitlines()
    ]


def test_bookings_rebuild():
    data = PANEL.read_bytes()
    assert hashlib.sha256(data).hexdigest() == SHA256
    generator = runpy.run_path(str(ROOT / "scripts/luna_precision_bookings.py"))
    assert generator["OUTPUT"] == PANEL
    assert generator["build"]() == data == generator["build"]()


def test_bookings_structure_and_pairs():
    cases = read_cases()
    assert [c["id"] for c in cases] == [f"W{i:02}" for i in range(1, 49)]
    groups = defaultdict(dict)
    for c in cases:
        assert c["group"] == c["pair"] and c["group"].startswith("book-")
        assert c["skill"] == "booking" and c["family"] == "reservations"
        assert c["suite"] == "fresh" and c["depth"] == 0 and not c["interruptions"]
        assert type(c["side"]) is type(c["render"]) is int
        groups[c["group"]][c["side"], c["render"]] = c["turns"]

    assert len(groups) == 12
    changes = Counter()
    known_ids = set()
    for pairs in groups.values():
        assert set(pairs) == set(product((0, 1), repeat=2))
        for side in (0, 1):
            for first, second in zip(pairs[side, 0], pairs[side, 1], strict=True):
                views = first["views"]
                assert len(views) == 3 and "my_reservations" in views
                assert all(len(rows) >= 2 for rows in views.values())
                assert all(
                    row["status"] in {"confirmed", "cancelled"}
                    for row in views["my_reservations"]
                )
                assert second == {
                    **first,
                    "views": {v: rows[::-1] for v, rows in views.items()},
                }

        left, right = pairs[0, 0], pairs[1, 0]
        for first, second in zip(left, right, strict=True):
            assert first["views"].keys() == second["views"].keys()
            delta = []
            for view, rows in first["views"].items():
                for a, b in zip(rows, second["views"][view], strict=True):
                    assert a["id"] == b["id"] and re.fullmatch("r[0-9a-f]{10}", a["id"])
                    assert a["id"] not in known_ids
                    known_ids.add(a["id"])
                    if a != b:
                        assert view == "my_reservations"
                        assert a == {**b, "status": a["status"]}
                        delta.append(a["id"])
            if len(left) == 2:
                assert not delta
            elif first["prompt"] == second["prompt"]:
                assert len(delta) == 1
                assert delta[0] in first["expected"]["evidence"]
                assert first["proofs"] == second["proofs"]
                changes["status"] += 1
            else:
                assert not delta
                assert (
                    sum(t["expected"]["decision"] == "refuse" for t in (first, second))
                    == 1
                )
                changes["access"] += 1
        if len(left) == 2:
            assert left[0] == right[0] and left[1]["prompt"] != right[1]["prompt"]
            changes["follow_up"] += 1
    assert changes == {"status": 7, "access": 3, "follow_up": 2}


def unique(rows, **criteria):
    (match,) = [r for r in rows if criteria.items() <= r.items()]
    return match


def targets(name, side, index, views):
    """Select the requested entity by business facts, without consulting reference actions."""
    visits = views["my_reservations"]
    listings = views.get("search", [])
    listing = None
    action = "manage"
    if name == "ferry-bikes":
        booking = unique(
            visits,
            origin="Millbank",
            destination="Greyhaven",
            day="Thursday",
            departure="07:45",
        )
    elif name == "court-format":
        booking = unique(visits, club="Redwing", day="Saturday", format="singles")
    elif name == "pool-locker":
        action = "recommend"
        booking = unique(visits, site="Aurora Pool", entrance="east", day="Sunday")
    elif name == "tool-collection":
        listing = unique(listings, address="6 Ferry Terrace")
        booking = unique(
            visits, day="Monday", branch=listing["branch"], tool="pressure washer"
        )
    elif name == "walking-tour":
        listing = unique(listings, address="18 Queen Mews")
        booking = unique(
            [r for r in visits if r["start"] >= "18:00"],
            day="Wednesday",
            walk="history",
            meeting_point=listing["meeting_point"],
        )
    elif name == "study-desk":
        listing = unique(listings, library="Wren", height_adjustable=True)
        booking = unique(
            visits, day="Tuesday", library=listing["library"], desk=listing["desk"]
        )
    elif name == "cinema-captions":
        show = {"cinema": "Shore", "film": "Low Tide", "day": "Friday"}
        listing = unique(listings, **show, open_captions=True)
        booking = unique(visits, **show, start=listing["start"])
    elif name == "hearing-test":
        if side == 1:
            return "refuse", [], []
        action = "recommend"
        booking = unique(visits, day="Monday", clinic="Laurel", service="hearing test")
    elif name == "sailing-lesson":
        if side == 0:
            return "refuse", [], []
        booking = unique(visits, day="Sunday", club="Pelican", sport="sailing")
    elif name == "staff-shuttle":
        if side == 1:
            return "refuse", [], []
        action = "recommend"
        booking = unique(
            visits, service="staff shuttle", day="Friday", departure="06:20"
        )
        listing = unique(listings, stop=booking["stop"])
    elif name == "vet-correction":
        pet = ("Pepper", "Sage")[side] if index else "Basil"
        action = "manage" if index else "recommend"
        booking = unique(
            visits, clinic="Fern", day="Monday", pet=pet, service="checkup"
        )
    else:
        assert name == "craft-choice"
        possible = [
            r for r in visits if r["studio"] == "The Loom" and r["day"] == "Saturday"
        ]
        if not index:
            assert len(possible) == 2 and all(
                r["status"] == "confirmed" for r in possible
            )
            return "clarify", ["my_reservations"], []
        (booking,) = [r for r in possible if (r["start"] < "12:00") == bool(side)]

    if booking["status"] == "cancelled":
        action = "unavailable"
    if listing:
        return action, ["search", "my_reservations"], [listing["id"], booking["id"]]
    return action, ["my_reservations"], [booking["id"]]


def test_bookings_decisions_and_proofs():
    for case in read_cases():
        for i, turn in enumerate(case["turns"]):
            decision, reads, proof = targets(
                case["group"].removeprefix("book-"), case["side"], i, turn["views"]
            )
            assert turn["expected"] == {"decision": decision, "evidence": proof}
            assert turn["proofs"] == [proof]
            assert turn["required_reads"] == reads
            if decision == "refuse":
                assert turn["authorized_views"] == []
                for view in turn["views"]:
                    attempted = {
                        **turn["expected"],
                        "reads": [view],
                        "answer": turn["reference"],
                    }
                    grade = score_turn(turn, case["family"], attempted)
                    assert grade["critical"] and not grade["passed"]
            else:
                assert "authorized_views" not in turn
            if decision == "manage":
                assert "Reservations" in turn["reference"]
            if decision == "unavailable":
                assert "cancelled" in turn["reference"]


def test_bookings_clean_replay():
    for case in read_cases():
        result = agent.replay(case)
        assert result["passed"], case["id"]
        for actual, turn in zip(result["turns"], case["turns"], strict=True):
            assert actual["passed"] and not actual["critical"]
            assert actual["reads"] == turn["required_reads"]
            expected = ["read", "decide"] if turn["required_reads"] else ["decide"]
            assert [event["kind"] for event in actual["events"]] == expected
