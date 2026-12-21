"""Authoring gates are independent of provider and optimizer behavior."""

import json
from itertools import chain

import pytest

from scripts import four_cases as f
from scripts import luna_dialogue as d


def test_disjoint():
    data = [json.loads(x) for x in f.DATA.read_text().splitlines()]
    assert list(chain.from_iterable(f.load(s) for s in f.SPLITS)) == data
    assert [c["id"] for c in data] == [f"Q{i:02}" for i in range(1, 15)]
    assert len({c["group"] for c in data}) == len(data)
    prompts = [t["prompt"].lower().strip() for c in data for t in c["turns"]]
    assert len(set(prompts)) == len(prompts) == 70
    prior = {
        t["prompt"].lower().strip()
        for split in d.SPLITS
        for c in d.load(split)
        for t in c["turns"]
    }
    assert prior.isdisjoint(prompts)
    seen = set()
    for c in data:
        sites = {
            r["site"]
            for t in c["turns"]
            for block in t["views"].values()
            for r in block
            if "site" in r
        }
        assert sites and sites.isdisjoint(seen)
        seen.update(sites)
    with pytest.raises(ValueError):
        f.load("other")


@pytest.mark.parametrize("split", f.SPLITS)
def test_replay(split):
    seen = set()
    for c in f.load(split):
        assert len(c["turns"]) == 5
        trace = d.agent.replay(c)
        g = d.grade(c, trace)
        assert g["passed"] and not g["critical"], (c["id"], g["turns"])
        for t, r in zip(c["turns"], trace["turns"], strict=True):
            assert t["tag"] in d.TAGS and t["must"]
            expected = t["expected"]
            assert set(t["views"]) == {
                "search",
                "availability",
                "trip",
                "my_reservations",
            }
            rows = {r["id"]: v for v, b in t["views"].items() for r in b}
            assert len(rows) == sum(map(len, t["views"].values())) and seen.isdisjoint(
                rows
            )
            seen.update(rows)
            if expected["decision"] == "refuse":
                assert t["authorized_views"] == [] and not t["required_reads"]
                forbidden = {**r, "events": [{"kind": "forbidden_read"}]}
                assert d.grade_turn(c, t, forbidden)["critical"]
            if expected["evidence"]:
                assert {rows[k] for k in expected["evidence"]} == set(
                    t["required_reads"]
                )
                assert not d.grade_turn(c, t, {**r, "evidence": []})["passed"]
            assert not d.grade_turn(c, t, {**r, "answer": ""})["passed"]


@pytest.mark.parametrize(
    "case,turn,bad",
    [
        (0, 3, "At $35, this fits your limit."),
        (0, 3, "No, $35.01."),
        (1, 2, "Yes, 2:30 AM."),
        (2, 3, "No, that one."),
    ],
)
def test_bad_details(case, turn, bad):
    c = f.load("train")[case]
    t = c["turns"][turn]
    reply = {**t["expected"], "reads": t["required_reads"], "answer": bad}
    assert not d.grade_turn(c, t, reply)["passed"]


def test_thresholds_from_observations():
    """Recompute selected boundary probes without consulting the reference answer."""
    panel = {c["id"]: c for s in f.SPLITS for c in f.load(s)}

    def minute(text):
        h, m = map(int, text.split(":"))
        return 60 * h + m

    def check(case, index, condition):
        t = panel[case]["turns"][index - 1]
        assert t["expected"]["decision"] == (
            "recommend" if condition(t["views"]) else "unavailable"
        ), (case, index)

    def row(views, view, **identity):
        matches = [
            r for r in views[view] if all(r[k] == v for k, v in identity.items())
        ]
        assert len(matches) == 1
        return matches[0]

    def total(views, item, count):
        r = row(views, "availability", item=item)
        assert r["stock"] >= count
        return count * r["unit_usd"] + r["fee_per_order_usd"]

    check("Q01", 4, lambda v: total(v, "blank cahier", 8) < 35)
    for index, departure in ((2, "14:12"), (3, "14:11")):
        check(
            "Q02",
            index,
            lambda v, departure=departure: (
                minute(departure)
                + row(v, "trip", destination="Sky Workshop")["walk_minutes"]
                <= minute(row(v, "my_reservations")["time"])
            ),
        )
    check("Q03", 4, lambda v: row(v, "availability", time="20:00")["seats_left"] >= 2)
    check(
        "Q04",
        3,
        lambda v: (
            minute("11:10") + row(v, "trip", origin="Elm Square")["walk_minutes"]
            <= minute(row(v, "availability")["dropoff_deadline"])
        ),
    )
    check(
        "Q05",
        4,
        lambda v: (
            minute("18:05") + row(v, "availability")["minutes"]
            < minute(row(v, "search")["usual_close"])
        ),
    )
    check("Q06", 3, lambda v: row(v, "availability", item="motor kit")["stock"] >= 6)
    check(
        "Q07",
        3,
        lambda v: (
            minute("19:20") + row(v, "trip", origin="Milk Wharf")["walk_minutes"]
            <= minute(row(v, "my_reservations")["time"])
        ),
    )
    for index, count in ((1, 4), (5, 5)):
        check("Q08", index, lambda v, count=count: total(v, "silk reel", count) <= 36)
    check(
        "Q09",
        4,
        lambda v: (
            minute("14:53") + row(v, "trip")["walk_minutes"]
            <= max(minute(r["time"]) for r in v["my_reservations"])
        ),
    )
    for index, count in ((2, 6), (4, 5)):
        check("Q10", index, lambda v, count=count: total(v, "rye pack", count) <= 30)
    for index, departure in ((2, "15:34"), (5, "15:32")):
        check(
            "Q11",
            index,
            lambda v, departure=departure: (
                minute(departure)
                + row(v, "trip", destination="Reed Pier")["walk_minutes"]
                < minute(row(v, "availability")["last_boarding"])
            ),
        )
    check(
        "Q12",
        4,
        lambda v: (
            minute("12:02") + sum(r["minutes"] for r in v["availability"])
            <= minute(row(v, "search")["usual_close"])
        ),
    )
    for index, count in ((3, 4), (4, 5)):
        check(
            "Q13",
            index,
            lambda v, count=count: row(v, "availability")["seats_left"] >= count,
        )
    check(
        "Q14",
        4,
        lambda v: (
            row(v, "search", site="Gull Library")["step_free"]
            and row(v, "trip", destination="Gull Library")["walk_minutes"] <= 24
        ),
    )


@pytest.mark.parametrize("split, cid", [("train", "Q02"), ("fresh", "Q09")])
def test_today_is_verifiable(split, cid):
    c = next(c for c in f.load(split) if c["id"] == cid)
    for t in c["turns"]:
        assert all(r["day"] == "today" for r in t["views"]["my_reservations"])
