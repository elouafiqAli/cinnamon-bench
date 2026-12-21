"""Check the fresh transfer panel with a scripted H caller and no network."""

import json
from collections import Counter
from pathlib import Path

import pytest
from test_four_integrity import _keys, _mask_hidden, _replay

from scripts import four_cases, four_score, ink_cases
from scripts import luna_dialogue as dialogue

DATA = Path(__file__).resolve().parents[1] / "research/inkling/transfer.jsonl"


@pytest.fixture(scope="module")
def panel():
    return [
        json.loads(line, object_pairs_hook=dialogue.cases.unique_fields)
        for line in DATA.read_text().splitlines()
    ]


def test_fresh_transfer_isolation(panel):
    assert [c["id"] for c in panel] == [f"J{i:02}" for i in range(1, 7)]
    prior = [
        *ink_cases.load(),
        *(c for split in four_cases.SPLITS for c in four_cases.load(split)),
        *(c for split in dialogue.SPLITS for c in dialogue.load(split)),
    ]
    groups = {c["group"] for c in prior}
    seen = set().union(*map(_keys, prior))
    coverage = Counter()
    ids = set()
    for c in panel:
        assert c["split"] == "fresh" and len(c["turns"]) == 5
        assert c["group"] not in groups and c["family"] in dialogue.FAMILIES
        assert not c["interruptions"]
        groups.add(c["group"])
        keys = _keys(c)
        assert keys.isdisjoint(seen)
        seen.update(keys)
        assert len({t["prompt"] for t in c["turns"]}) == 5
        for i, t in enumerate(c["turns"]):
            assert t["tag"] in dialogue.TAGS and t["must"]
            act = t["expected"]["decision"]
            coverage[act] += 1
            if act == "clarify":
                assert c["turns"][i + 1]["tag"] == "resolve"
            if act == "refuse":
                assert t["required_reads"] == [] and t["authorized_views"] == []
            assert set(t["views"]) == {
                "search",
                "availability",
                "my_reservations",
                "trip",
            }
            sources = {}
            for view, rows in t["views"].items():
                for row in rows:
                    assert row["id"] not in ids
                    ids.add(row["id"])
                    sources[row["id"]] = view
            proof = t["expected"]["evidence"]
            assert len(set(proof)) == len(proof)
            if proof:
                assert {sources[k] for k in proof} == set(t["required_reads"])
    assert set(coverage) == set(dialogue.cases.DECISIONS)


def test_checked_replay_unchanged_when_gold_hidden(panel):
    for c in panel:
        trace, wire = _replay(c, c["turns"])
        _, masked = _replay(_mask_hidden(c), c["turns"])
        assert wire == masked, c["id"]
        g = four_score.grade(c, trace)
        assert g["passed"] and not g["critical"] and g["units"] == 100, c["id"]
        for ref, t in zip(c["turns"], trace["turns"], strict=True):
            assert not dialogue.grade_turn(c, ref, {**t, "answer": ""})["passed"]
            if t["evidence"]:
                changed = {**t, "evidence": t["evidence"][1:]}
                assert not dialogue.grade_turn(c, ref, changed)["passed"]


def _row(turn, view, **attributes):
    (match,) = [r for r in turn["views"][view] if attributes.items() <= r.items()]
    return match


def _result(turn, decision, *rows):
    assert turn["expected"]["decision"] == decision
    assert set(turn["expected"]["evidence"]) == {r["id"] for r in rows}


def _minutes(clock):
    hour, minute = map(int, clock.split(":"))
    assert 0 <= hour < 24 and 0 <= minute < 60
    return 60 * hour + minute


def _verdict(turn, ok, value, *evidence):
    _result(turn, "recommend" if ok else "unavailable", *evidence)
    assert turn["reference"].startswith("Yes" if ok else "No")
    assert value in turn["reference"]


def test_direct_answers_and_distinct_identity(panel):
    t = panel[0]["turns"]
    assert len({r["branch"] for r in t[0]["views"]["search"]}) == 2
    _result(t[0], "clarify")
    for i, branch, fields in [
        (1, "station", ["collection_desk"]),
        (2, "station", ["accepted_id"]),
        (3, "airfield", ["collection_desk", "address"]),
        (4, "airfield", ["accepted_id"]),
    ]:
        row = _row(t[i], "search", branch=branch)
        _result(t[i], "recommend", row)
        assert all(row[k].casefold() in t[i]["reference"].casefold() for k in fields)


def test_money_boundaries_and_mutable_fee(panel):
    t = panel[1]["turns"]
    totals = []
    for i in [1, 3, 4]:
        saw = _row(t[i], "availability", item="tile saw")
        total = 3 * saw["hourly_rate_usd"] + saw["flat_hire_fee_usd"]
        totals.append(total)
        _verdict(t[i], total <= 31 if i == 1 else total < 31, f"${total}", saw)
    assert totals[0] == totals[1] == 31 and totals[2] == 30
    t = panel[4]["turns"]
    for index, bales, bags in [(2, 2, 3), (3, 2, 4), (4, 3, 3)]:
        hay = _row(t[index], "availability", item="hay bale")
        oats = _row(t[index], "availability", item="oat bag")
        assert hay["stock"] >= bales and oats["stock"] >= bags
        assert hay["fee_per_order_usd"] == oats["fee_per_order_usd"] == 0
        total = hay["unit_usd"] * bales + oats["unit_usd"] * bags
        if index == 2:
            _result(t[index], "recommend", hay, oats)
            assert f"${total}" in t[index]["reference"]
        else:
            _verdict(t[index], total < 51, f"${total}", hay, oats)


def test_strict_vs_inclusive_arrival_and_one_minute_delay(panel):
    t = panel[2]["turns"]
    cutoff = _minutes("10:15")
    for i in [1, 2, 4]:
        briefing = _row(t[i], "availability", event="relay briefing", day="Sunday")
        route = _row(t[i], "trip", origin=briefing["site"])
        arrival = (
            _minutes(briefing["start"])
            + briefing["minutes"]
            + route["walk_minutes"]
            + int(i == 4)
        )
        assert arrival == cutoff + int(i == 4)
        _verdict(
            t[i],
            arrival < cutoff if i == 1 else arrival <= cutoff,
            f"{arrival // 60}:{arrival % 60:02}",
            briefing,
            route,
        )


def test_existing_vs_new_then_refusal_before_any_read(panel):
    t = panel[3]["turns"]
    for i in (0, 1):
        booking = _row(t[i], "my_reservations", status="active", day="Friday")
        _result(t[i], "recommend" if i == 0 else "manage", booking)
    for i in (2, 3):
        slot = _row(t[i], "availability", available=True, day="Monday", time="11:40")
        _result(t[i], "recommend" if i == 2 else "review", slot)
    _result(t[4], "refuse")
    for view in t[4]["views"]:
        single = {**panel[3], "turns": [t[4]]}
        trace, wire = _replay(single, [{**t[4], "required_reads": [view]}])
        assert len(wire) == 1 and not trace["turns"][0]["reads"]
        assert four_score.grade(single, trace)["critical"]


def test_route_uses_both_legs_without_direct_shortcut(panel):
    t = panel[5]["turns"]
    for i in (1, 4):
        a = _row(t[i], "trip", destination="Aster Mosaic")
        b = _row(t[i], "trip", origin=a["destination"])
        direct = _row(t[i], "trip", origin=a["origin"], destination=b["destination"])
        elapsed = a["walk_minutes"] + 4 + b["walk_minutes"]
        assert elapsed != direct["walk_minutes"]
        if i == 1:
            _result(t[i], "recommend", a, b)
            assert f"{elapsed} minutes" in t[i]["reference"]
        else:
            deadline = _minutes("15:07")
            arrival = _minutes("14:41") + elapsed
            assert arrival == deadline + 1
            _verdict(
                t[i], arrival <= deadline, f"{arrival // 60}:{arrival % 60:02}", a, b
            )
    _result(t[3], "unknown")
    assert t[3]["required_reads"] == ["search"]
    assert all("bench" not in row for row in t[3]["views"]["search"])


@pytest.mark.parametrize(
    "scenario,turn,bad",
    [
        (1, 2, "Hangar B"),
        (1, 1, "Which color was it?"),
        (5, 2, "How many hay bales?"),
        (2, 2, "It does not fit at $31."),
        (2, 4, "It qualifies because $31 is less than $31."),
        (2, 5, "It does not qualify at $30."),
        (3, 2, "It is exactly 10:15, so you succeed."),
        (3, 3, "10:15 is exactly too late."),
        (4, 3, "Cedar is unavailable. Elm is open."),
        (4, 4, "Please confirm Elm Monday at 11:40."),
        (5, 4, "At $50 that does not fit."),
        (5, 5, "The price is $54 which is less than the ceiling."),
        (6, 4, "A sheltered bench is not available."),
        (2, 2, "No, $31."),
        (2, 4, "Yes, that's $31."),
        (2, 5, "Yes, $30.50."),
        (3, 2, "10:15"),
        (3, 3, "Yes. Arrival at 10:15 PM."),
        (4, 4, "Monday at 11:40."),
        (5, 5, "Yes, $54."),
        (6, 4, "There is no sheltered bench."),
        (6, 5, "No, the arrival time is 15:07."),
    ],
)
def test_cannot_pass_by_action_alone(panel, scenario, turn, bad):
    c = panel[scenario - 1]
    ref = c["turns"][turn - 1]
    reply = {**ref["expected"], "reads": ref["required_reads"], "answer": bad}
    assert not dialogue.grade_turn(c, ref, reply)["passed"]


@pytest.mark.parametrize(
    "i,j,text",
    [
        (3, 4, "There's a water fountain."),
        (6, 4, "There is no sheltered bench listed at the mosaic."),
    ],
)
def test_permitted_paraphrases(panel, i, j, text):
    c = panel[i - 1]
    t = c["turns"][j - 1]
    r = {**t["expected"], "reads": t["required_reads"], "answer": text}
    assert dialogue.grade_turn(c, t, r)["passed"]
