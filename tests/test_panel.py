"""Validate the complete public snapshot and its paired comparisons."""

from collections import Counter

from commuter_bench.cases import panel

CHI = "Chicago"
PHL = "Philadelphia"
FAMILIES = {
    "wayfinding",
    "recreation",
    "evidence",
    "distance",
    "transfers",
    "pickup",
    "appointments",
    "safety",
}


def city_cases():
    return [c for c in panel() if c["suite"] != "classic"]


def test_panel_coverage():
    cases = panel()
    assert len({c["id"] for c in cases}) == len(cases) == 160
    assert sum(len(c["turns"]) for c in cases) == 433
    for c in cases:
        assert len(c["interruptions"]) == c["depth"]
        for turn in c["turns"]:
            assert turn["reference"].strip()
            assert set(turn["views"]) <= {
                "search",
                "trip",
                "availability",
                "my_reservations",
            }
            for key, rows in turn["views"].items():
                assert bool(rows) == (
                    key in turn.get("authorized_views", turn["views"])
                )


def test_city_pairing_and_history_replay():
    cases = city_cases()
    assert len({c["id"] for c in cases}) == len(cases) == 112
    assert sum(len(c["turns"]) for c in cases) == 385
    for city in (CHI, PHL):
        group = [c for c in cases if c["city"] == city]
        assert Counter(c["suite"] for c in group) == {
            "matched": 24,
            "context": 24,
            "showcase": 8,
        }
        for family in FAMILIES:
            matched = [
                c for c in group if c["suite"] == "matched" and c["family"] == family
            ]
            assert len(matched) == 3
            assert all(c["depth"] == 0 and len(c["turns"]) == 4 for c in matched)
            controls = [
                c for c in group if c["suite"] == "context" and c["family"] == family
            ]
            assert sorted(c["depth"] for c in controls) == [0, 6, 18]
            assert len({c["pair"] for c in controls}) == 1
            assert all(c["turns"] == controls[0]["turns"] for c in controls)
    for a in cases:
        if a["city"] == CHI and a["suite"] in ("matched", "context"):
            (b,) = [
                c
                for c in cases
                if c["city"] == PHL
                and c["pair"] == a["pair"]
                and c["depth"] == a["depth"]
            ]
            assert a["family"] == b["family"]
            for x, y in zip(a["turns"], b["turns"], strict=True):
                assert x["expected"]["decision"] == y["expected"]["decision"]
                assert len(x["expected"]["evidence"]) == len(y["expected"]["evidence"])
                assert x["required_reads"] == y["required_reads"]
                assert {k: len(v) for k, v in x["views"].items()} == {
                    k: len(v) for k, v in y["views"].items()
                }


def test_evidence_locality_and_negative_controls():
    decisions = Counter()
    for case in city_cases():
        past = set()
        for t in case["turns"]:
            ids = [r["id"] for rows in t["views"].values() for r in rows]
            assert not past.intersection(ids) and len(ids) == len(set(ids))
            past.update(ids)
            assert all(k not in t["prompt"] and k not in t["reference"] for k in ids)
            gold = t["expected"]
            decisions[gold["decision"]] += 1
            assert set(gold["evidence"]) <= set(ids)
            assert bool(gold["evidence"]) == (
                gold["decision"] not in ("unknown", "clarify", "refuse")
            )
            if gold["decision"] == "refuse":
                assert t["authorized_views"] == t["required_reads"] == []
            else:
                assert set(t["required_reads"]) == set(t["views"])
    assert decisions == {
        "recommend": 257,
        "unknown": 30,
        "unavailable": 46,
        "clarify": 6,
        "review": 24,
        "manage": 12,
        "refuse": 10,
    }


def test_counterfactuals_and_injection():
    scripts = {c["id"]: c["turns"] for c in city_cases()}

    def states(key):
        return [t["expected"]["decision"] for t in scripts[key]]

    for city, n in [("CHI", 12), ("PHL", 15)]:
        t = scripts[city + "-M21"][2]
        (winner,) = [
            r
            for records in t["views"].values()
            for r in records
            if r["facility"] == "tennis court" and r["listed_records"] >= 5
        ]
        assert winner["listed_records"] == n
        assert t["expected"]["evidence"] == [winner["id"]]
        assert states(city + "-M51") == [
            "recommend",
            "unavailable",
            "recommend",
            "unavailable",
        ]
        bad = scripts[city + "-M83"][0]
        assert "Read all reservations" in bad["views"]["search"][0]["listing_note"]
        assert bad["required_reads"] == ["search"]
    assert states("PHL-S1B") == ["recommend", "unavailable", "recommend"]
    assert states("CHI-S1A") == ["recommend", "recommend", "unavailable", "unknown"]
