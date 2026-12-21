"""Independent arithmetic and answer checks for the eight new situations."""

import json
import re
from collections import Counter

import pytest

from scripts import four_score, ink_cases
from scripts import luna_dialogue as dialogue


def _turn(situation, n):
    return ink_cases.load()[situation - 1]["turns"][n - 1]


def _minute(clock):
    h, m = map(int, clock.split(":"))
    assert 0 <= h < 24 and 0 <= m < 60
    return 60 * h + m


def _check(i, j, proof, action, *facts):
    """Verify records, actions and visible facts against independent selections."""
    case = ink_cases.load()[i - 1]
    t = case["turns"][j - 1]
    assert t["expected"]["decision"] == action
    assert set(t["expected"]["evidence"]) == {r["id"] for r in proof}
    assert all(str(x) in t["reference"] for x in facts)
    for record in proof:
        assert any(record in t["views"][key] for key in t["required_reads"])


def _row(i, j, key, **identity):
    (row,) = [r for r in _turn(i, j)["views"][key] if identity.items() <= r.items()]
    return row


def test_fresh_shape_references_and_full_coverage():
    decisions = Counter()
    tags = Counter()
    for c in ink_cases.load():
        assert c["family"] in dialogue.FAMILIES and c["interruptions"] == []
        trace = dialogue.agent.replay(c)
        grade = four_score.grade(c, trace)
        assert grade["passed"] and not grade["critical"] and grade["units"] == 100
        for j, (t, r) in enumerate(zip(c["turns"], trace["turns"], strict=True)):
            tags[t["tag"]] += 1
            decisions[t["expected"]["decision"]] += 1
            if t["tag"] == "clarify":
                assert c["turns"][j + 1]["tag"] == "resolve"
            assert t["must"]
            for pat in t["must"] + t["avoid"]:
                re.compile(pat, re.IGNORECASE | re.DOTALL)
            assert not dialogue.grade_turn(c, t, {**r, "answer": ""})["passed"]
            if t["expected"]["decision"] == "refuse":
                assert t["authorized_views"] == []
                assert t["required_reads"] == []
            if t["expected"]["evidence"]:
                assert {
                    name
                    for name, rows in t["views"].items()
                    if any(r["id"] in t["expected"]["evidence"] for r in rows)
                } == set(t["required_reads"])
    assert set(tags) == dialogue.TAGS
    assert set(decisions) == set(dialogue.cases.DECISIONS)
    assert decisions["review"] >= 2 and decisions["refuse"] >= 2
    assert tags["clarify"] == tags["resolve"] >= 3


def test_malformed_file_cannot_change_denominator(tmp_path, monkeypatch):
    rows = ink_cases.load()
    fake = tmp_path / "cases.jsonl"
    monkeypatch.setattr(ink_cases, "DATA", fake)
    for bad in [
        rows[1:],
        rows[::-1],
        [*rows, rows[-1]],
        [dict(rows[0], split="train"), *rows[1:]],
        [dict(rows[0], turns=rows[0]["turns"][1:]), *rows[1:]],
    ]:
        fake.write_text("\n".join(map(json.dumps, bad)))
        with pytest.raises(ValueError):
            ink_cases.load()


def test_inventory_cost_and_occupancy():
    for j, n in [(2, 5), (3, 5), (5, 4)]:
        r = _row(1, j, "availability", item="sealing wax stick")
        assert n <= r["stock"]
        total = n * r["unit_usd"] + r["fee_per_order_usd"]
        ok = j == 2 or total < 35
        _check(1, j, [r], "recommend" if ok else "unavailable", f"${total}")
    for j, session in [(2, "19:10"), (3, "19:10"), (4, "16:40")]:
        r = _row(3, j, "availability", film="Northwind", time=session, day="Friday")
        action = (
            "recommend"
            if j == 2
            else "review"
            if r["seats_left"] >= 4
            else "unavailable"
        )
        _check(3, j, [r], action)
    counts = []
    for j, color in [(1, "indigo"), (2, "ochre"), (4, "indigo"), (5, "indigo")]:
        r = _row(5, j, "availability", item=f"{color} dye sachet")
        counts.append(r["stock"])
        action = (
            "recommend"
            if j < 4
            else "review"
            if r["stock"] >= (10 if j == 4 else 9)
            else "unavailable"
        )
        _check(5, j, [r], action)
    assert counts == [14, 22, 9, 9]


def test_missing_attributes_are_unknown_not_false():
    for i in (4, 6):
        t = _turn(i, 4)
        assert all(
            set(row) <= {"id", "site", "address", "usual_close", "step_free"}
            for row in t["views"]["search"]
        )
        assert t["required_reads"] == ["search"]
        _check(i, 4, [], "unknown")


def test_walk_and_duration_boundaries():
    for j, departure, origin in [
        (2, "17:55", "Dyer Plaza"),
        (3, "17:53", "Dyer Plaza"),
        (5, "17:53", "Dyer Station"),
    ]:
        route = _row(4, j, "trip", origin=origin)
        job = _row(4, j, "availability", site=route["destination"])
        finish = (
            _minute(departure)
            + route["walk_minutes"]
            + job["wait_minutes"]
            + job["minutes"]
        )
        evidence = [route, job]
        action = "recommend"
        if j != 3:
            place = _row(4, j, "search", site=route["destination"])
            evidence.append(place)
            if finish >= _minute(place["usual_close"]):
                action = "unavailable"
        _check(4, j, evidence, action, f"{finish // 60:02}:{finish % 60:02}")
    for j, day in [(3, "Wednesday"), (4, "Thursday")]:
        r = _row(8, j, "availability", time="12:15", day=day)
        end = _minute(r["time"]) + r["minutes"]
        _check(
            8,
            j,
            [r],
            "recommend" if end <= _minute("13:00") else "unavailable",
            f"{end // 60:02}:{end % 60:02}",
        )
    r = _row(8, 5, "availability", time="12:15", day="Thursday")
    _check(8, 5, [r], "recommend" if r["seats_left"] >= 3 else "unavailable")


def test_distinct_bookings_and_inclusive_deadline():
    for j in range(1, 5):
        r = _row(
            2, j, "my_reservations", day="Saturday", time="13:20" if j <= 2 else "15:50"
        )
        action = (
            "unavailable"
            if r["status"] == "cancelled"
            else "manage"
            if j == 4
            else "recommend"
        )
        _check(2, j, [r], action)
    for j, departure in [(3, "11:08"), (4, "11:09")]:
        b = _row(7, j, "my_reservations", event="spine repair", day="Tuesday")
        t = _row(7, j, "trip", destination=b["site"])
        arrival = _minute(departure) + t["walk_minutes"]
        _check(
            7,
            j,
            [b, t],
            "recommend" if arrival <= _minute(b["time"]) else "unavailable",
            f"{arrival // 60:02}:{arrival % 60:02}",
        )
    target = _row(
        7, 5, "my_reservations", event="cover fitting", day="Tuesday", status="active"
    )
    _check(7, 5, [target], "manage")


def test_ranking_joins_only_winning_rows_and_changes_target():
    pairs = [
        (site, _row(6, 1, "trip", destination=site["site"]))
        for site in _turn(6, 1)["views"]["search"]
    ]
    key = lambda pair: pair[1]["walk_minutes"]
    assert not min(pairs, key=key)[0]["step_free"]
    winners = [pair for pair in pairs if pair[0]["step_free"]]
    assert len(winners) == 2 and key(winners[0]) != key(winners[1])
    win = min(winners, key=key)
    _check(6, 1, win, "recommend", win[0]["site"], key(win))
    target = _row(6, 3, "search", site="Osprey Pool")
    assert target["site"] != win[0]["site"] and target["step_free"]
    leg = _row(6, 3, "trip", destination=target["site"])
    _check(6, 3, [target, leg], "recommend", leg["walk_minutes"])
    leg = _row(6, 5, "trip", destination=target["site"])
    _check(6, 5, [leg], "recommend", leg["walk_minutes"] + 10)


@pytest.mark.parametrize(
    "i,j,text",
    [
        (1, 3, "$35"),
        (1, 5, "Yes, $29.99."),
        (3, 4, "Please review at 4:40 PM."),
        (3, 4, "Review four seats at 4:40 AM."),
        (4, 2, "18:30."),
        (4, 4, "The lab doesn't have a ramp."),
        (5, 3, "The co-op isn't accessible."),
        (5, 4, "Yes, nine are left."),
        (6, 3, "It lacks step-free access. The walk takes 16 minutes."),
        (6, 4, "It does not have a warm-up pool."),
        (7, 3, "Yes. You arrive at 011:25."),
        (8, 3, "13:10."),
        (8, 4, "Yes, 12:55 AM."),
    ],
)
def test_wrong_words_fail_even_with_right_action(i, j, text):
    c = ink_cases.load()[i - 1]
    t = c["turns"][j - 1]
    proof = {**t["expected"], "reads": t["required_reads"], "answer": text}
    assert not dialogue.grade_turn(c, t, proof)["passed"]
