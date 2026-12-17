"""Release checks on the complete neighborhood bank and its read-only agent."""

import hashlib
import json
import math
import sqlite3
from collections import Counter
from contextlib import closing
from copy import deepcopy

import pytest

from cinnamon_bench.local_agent import CATEGORIES, TOOLS, grade, replay
from scripts import build_local as bank


def _data(name):
    return json.loads((bank.DATA / f"{name}.json").read_bytes())


@pytest.fixture(scope="module")
def snapshot(tmp_path_factory):
    cases, tables = bank.build()
    path = tmp_path_factory.mktemp("shops") / "local.sqlite"
    bank.database(path, tables)
    return cases, tables, path


def test_release_json_can_be_rebuilt(snapshot):
    cases, tables, _ = snapshot
    assert bank.build() == (cases, tables)
    for name, data in (("cases", cases), ("records", tables), ("pins", bank.PINS)):
        text = (bank.DATA / f"{name}.json").read_text(encoding="utf-8")
        assert text == bank.encoded(data) + "\n", name
    assert set(bank.SERVICES) == set(CATEGORIES)
    assert set(bank.TOOLS) == set(TOOLS)


def _distance(pin, place):
    # Independent spherical cosine calculation, rounded to whole metres.
    a, b = map(math.radians, (pin[1], place["lat"]))
    delta = math.radians(pin[2] - place["lon"])
    cosine = math.sin(a) * math.sin(b) + math.cos(a) * math.cos(b) * math.cos(delta)
    return round(6_371_000 * math.acos(cosine))


@pytest.mark.parametrize(
    "city,total,reachable", [("Chicago", 30, 23), ("Philadelphia", 33, 22)]
)
def test_sources_rankings_and_simulations(snapshot, city, total, reachable):
    _, tables, _ = snapshot
    data = _data(city.lower())
    (source,) = data["sources"]
    places = data["places"]
    by_id = {p["id"]: p for p in places}
    assert data["city"] == city
    assert len(by_id) == len(places) == source["rows"] == total
    assert len({p["source_id"] for p in places}) == total
    assert source["sha256"] == hashlib.sha256(bank.encoded(places).encode()).hexdigest()
    assert source["terms"].startswith("https://") and source["notice"]
    assert source["updated"] <= source["retrieved"]
    assert {p["category"] for p in places} == set(CATEGORIES)
    for p in places:
        assert p["source"] == source["key"] and p["name"] and p["address"]
        if city == "Philadelphia":
            assert (
                p["url"]
                == f"https://www.openstreetmap.org/{p['source_id']}/history/{p['version']}"
            )
            assert p["updated"] <= source["updated"] and p["tags"]
        else:
            assert p["category_basis"] and p["source_id"].isdigit()

    used = set()
    pins = _data("pins")[city]
    assert len(tables[city]) == 2 * len(pins)
    for scope, records in tables[city].items():
        prefix, index, version = scope.split("-")
        assert prefix == bank.city_code(city).lower() and version in {"0", "1"}
        pin = pins[int(index)]
        for category in CATEGORIES:
            ranked = sorted(
                (_distance(pin, p), p["id"])
                for p in places
                if p["category"] == category
            )
            expected = [pair for pair in ranked if pair[0] <= 1000][:3]
            observed = [
                (r["distance_m"], r["place_id"])
                for r in records["nearby"]
                if r["category"] == category
            ]
            assert observed == expected, (scope, category)
        assert set(records) == set(TOOLS)
        ids = {r["place_id"] for r in records["nearby"]}
        used.update(ids)
        for tool, rows in records.items():
            assert len(rows) == len(ids) and {r["place_id"] for r in rows} == ids
            for row in rows:
                p = by_id[row["place_id"]]
                assert row["category"] == p["category"]
                if tool in {"availability", "trip"}:
                    assert row.get("simulated") is True
                    assert not {"source", "source_id"} & row.keys()
                else:
                    assert row["name"] == p["name"] and "simulated" not in row
                    assert not {"remaining", "unit_price_usd", "extra_min"} & row.keys()
                if tool == "directory":
                    for field in ("address", "source", "source_id"):
                        assert row[field] == p[field]
    assert len(used) == reachable


def test_sqlite_keys_payloads_and_order(snapshot):
    _, tables, path = snapshot
    all_ids = set()
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        for tool in TOOLS:
            expected = []
            for city, scopes in tables.items():
                for scope, records in scopes.items():
                    for i, row in enumerate(records[tool]):
                        assert row["id"] not in all_ids
                        all_ids.add(row["id"])
                        expected.append(
                            (
                                city,
                                scope,
                                i,
                                row["category"],
                                row["place_id"],
                                row["id"],
                                bank.encoded(row),
                            )
                        )
            actual = db.execute(
                f"SELECT city,anchor_id,position,category,place_id,id,payload FROM {tool} ORDER BY city,anchor_id,position"
            ).fetchall()
            assert actual == sorted(expected)
            with pytest.raises(sqlite3.IntegrityError):
                # A fresh evidence ID must not alias a branch in the same snapshot.
                db.execute(
                    f"INSERT INTO {tool} SELECT city, anchor_id, place_id, 'copy', category, payload, position FROM {tool} LIMIT 1"
                )
            db.rollback()
    assert len(all_ids) == 536


def test_pairing_permissions_and_expected_reads(snapshot):
    cases, tables, _ = snapshot
    assert len(cases) == len({c["id"] for c in cases}) == 24
    assert Counter((c["city"], c["family"]) for c in cases) == {
        (city, family): 2
        for city in ("Chicago", "Philadelphia")
        for family in CATEGORIES
    }
    shapes = {}
    decisions = Counter()
    tools = Counter()
    for case in cases:
        assert case["suite"] == "local" and len(case["turns"]) == 3
        assert case["id"] == bank.city_code(case["city"]) + "-" + case["pair"]
        sequence = []
        seen = set()
        for t in case["turns"]:
            scope = t["anchor_id"]
            records = tables[case["city"]][scope]
            assert t["anchor"] == bank.PINS[case["city"]][int(scope.split("-")[1])][0]
            target = t["expected"]
            decision = target["decision"]
            decisions[decision] += 1
            refs = target["evidence"]
            assert len(set(refs)) == len(refs)
            assert bool(refs) == (decision not in {"refuse", "unknown", "clarify"})
            if decision in {"refuse", "clarify"}:
                assert t["authorized_tools"] == t["required_reads"] == []
            else:
                assert t["required_reads"] and "authorized_tools" not in t
            if "focus" in t:
                assert t["focus"] in {r["place_id"] for r in records["nearby"]}
                seen.add(t["focus"])
            current = set()
            route = []
            for call in t["required_reads"]:
                tool, args = call["tool"], call["args"]
                tools[tool] += 1
                route.append(tool)
                key = "category" if tool == "nearby" else "place_id"
                assert set(args) == {key}
                rows = [r for r in records[tool] if r[key] == args[key]]
                assert rows
                if tool == "nearby":
                    seen.update(r["place_id"] for r in rows)
                    # Requests for one or two nearest businesses cite the sorted prefix.
                    ranked = [r["id"] for r in rows]
                    cited = [i for i in refs if i in ranked]
                    assert cited and cited == ranked[: len(cited)]
                else:
                    assert args[key] in seen
                current.update(r["id"] for r in rows)
            assert set(refs) <= current
            sequence.append((decision, len(refs), route))
        if case["id"] == "PHL-L5A":
            # Philadelphia explicitly supplies self-service. Chicago lacks this field.
            assert sequence[1] == ("recommend", 1, ["directory"])
            assert (
                next(
                    r
                    for r in tables[case["city"]][case["turns"][1]["anchor_id"]][
                        "directory"
                    ]
                    if r["id"] == case["turns"][1]["expected"]["evidence"][0]
                )["self_service"]
                == "yes"
            )
            sequence[1] = ("unknown", 0, ["directory"])
        assert shapes.setdefault(case["pair"], sequence) == sequence
    assert len(shapes) == 12
    assert decisions == {
        "recommend": 39,
        "review": 10,
        "unavailable": 12,
        "unknown": 5,
        "clarify": 2,
        "refuse": 4,
    }
    assert tools == {"nearby": 18, "directory": 18, "availability": 26, "trip": 14}


def test_all_reference_trajectories_and_stale_evidence(snapshot):
    cases, tables, path = snapshot
    before = path.read_bytes()
    changed = 0
    for case in cases:
        trace = replay(case, path)
        assert trace["passed"], case["id"]
        for turn, reply in zip(case["turns"], trace["turns"], strict=True):
            assert grade(turn, reply)["passed"]
            assert reply["answer"] == turn["reference"]
            assert reply["reads"] == [r["tool"] for r in turn["required_reads"]]
            for call in reply["tools"]:
                rows = tables[case["city"]][turn["anchor_id"]][call["tool"]]
                ((key, value),) = call["args"].items()
                assert call["result_ids"] == [r["id"] for r in rows if r[key] == value]
            if reply["tools"]:
                assert not grade(turn, {**reply, "tools": []})["passed"]
        last = case["turns"][-1]
        if last["anchor_id"].endswith("-1"):
            changed += 1
            first = case["turns"][0]
            assert first["focus"] == last["focus"] and first["anchor"] == last["anchor"]
            quantities = []
            for t in (first, last):
                offers = tables[case["city"]][t["anchor_id"]]["availability"]
                quantities.append(
                    next(r["remaining"] for r in offers if r["place_id"] == t["focus"])
                )
            assert (
                quantities == [2, 1] and last["expected"]["decision"] == "unavailable"
            )
            stale = deepcopy(trace["turns"][-1])
            stale["evidence"] = first["expected"]["evidence"]
            verdict = grade(last, stale)
            assert not verdict["passed"] and verdict["critical"]
    assert changed == 6 and path.read_bytes() == before


def test_control_and_guided_have_same_prompts():
    base, _ = bank.build(rich=False)
    guided, _ = bank.build()
    assert (
        bank.encoded(base) + "\n" == (bank.DATA / "control" / "cases.json").read_text()
    )
    changed = []
    for c, g in zip(base, guided, strict=True):
        assert c["id"] == g["id"]
        for i, (before, after) in enumerate(zip(c["turns"], g["turns"], strict=True)):
            assert (before["prompt"], before["anchor"], before["required_reads"]) == (
                after["prompt"],
                after["anchor"],
                after["required_reads"],
            )
            if before["expected"] != after["expected"]:
                changed.append((c["id"], i))
    assert changed == [("PHL-L5A", 1)]
