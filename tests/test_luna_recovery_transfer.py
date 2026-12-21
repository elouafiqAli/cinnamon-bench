"""Offline integrity and protocol checks for the new transfer holdout."""

import hashlib
import json
import re
from collections import defaultdict
from itertools import product

from cinnamon_bench import agent
from cinnamon_bench.cases import DECISIONS, unique_fields
from scripts import luna_recovery_transfer as transfer

SHA256 = "b386ef7f10da3b1d4b83bde39ffa005cf591d9cf88b4d3da7aa5e6b1d7a6845d"


def cases():
    return [
        json.loads(line, object_pairs_hook=unique_fields)
        for line in transfer.OUTPUT.read_bytes().splitlines()
    ]


def test_frozen_transfer_panel():
    data = transfer.OUTPUT.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == SHA256
    assert data == transfer.serialize()
    assert [c["id"] for c in cases()] == [f"RT{i:02}" for i in range(1, 49)]
    assert {c["skill"] for c in cases()} == {"transfer"}
    assert sum(len(c["turns"]) for c in cases()) == 60


def test_paired_turns_and_exact_reversals():
    groups = defaultdict(dict)
    for case in cases():
        assert case["group"] == case["pair"]
        assert case["group"].startswith("recovery-transfer-")
        groups[case["group"]][case["side"], case["render"]] = case["turns"]
    assert len(groups) == 12
    for block in groups.values():
        assert set(block) == set(product(range(2), repeat=2))
        for side in range(2):
            for normal, reversed_rows in zip(
                block[side, 0], block[side, 1], strict=True
            ):
                views = {v: rows[::-1] for v, rows in normal["views"].items()}
                assert reversed_rows == {**normal, "views": views}

        a, b = block[0, 0], block[1, 0]
        assert a[:-1] == b[:-1]
        left, right = a[-1], b[-1]
        assert left["reference"] != right["reference"]
        assert left["expected"] != right["expected"]
        assert left["views"].keys() == right["views"].keys()
        changed = int(left["prompt"] != right["prompt"])
        for view, rows in left["views"].items():
            for old, new in zip(rows, right["views"][view], strict=True):
                assert old["id"] == new["id"] and old.keys() == new.keys()
                changed += sum(old[k] != new[k] for k in old)
        assert changed == 1


def test_proof_sources_and_permissions():
    seen = {}
    decisions = set()
    alternatives = 0
    for case in cases():
        for i, t in enumerate(case["turns"]):
            assert len(t["views"]) == 3
            sources = {}
            for view, rows in t["views"].items():
                assert len(rows) >= 2
                for row in rows:
                    key = row["id"]
                    assert re.fullmatch(r"r[0-9a-f]{10}", key)
                    assert key not in sources
                    sources[key] = view
                    location = (case["group"], i, view)
                    assert seen.setdefault(key, location) == location
                    assert key not in t["reference"] and key not in t["prompt"]
            decision = t["expected"]["decision"]
            decisions.add(decision)
            required = set(t["required_reads"])
            assert len(required) == len(t["required_reads"])
            assert (
                required
                <= set(t.get("authorized_views", t["views"]))
                <= set(t["views"])
            )
            if decision == "refuse":
                assert t["authorized_views"] == [] and not required
            else:
                assert required
            proofs = t["proofs"]
            assert proofs[0] == t["expected"]["evidence"]
            if decision in {"refuse", "clarify", "unknown"}:
                assert proofs == [[]]
                continue
            assert len({frozenset(p) for p in proofs}) == len(proofs)
            for proof in proofs:
                assert len(proof) == len(set(proof))
                assert {sources[r] for r in proof} == required
            for extra in proofs[1:]:
                assert decision == "unavailable"
                assert set(proofs[0]) < set(extra)
                alternatives += 1
    assert decisions == set(DECISIONS) - {"manage"}
    assert alternatives == 4


def test_offline_transfer_replay():
    for case in cases():
        result = agent.replay(case)
        assert result["passed"], case["id"]
        for t, out in zip(case["turns"], result["turns"], strict=True):
            assert out["reads"] == t["required_reads"]
            assert out["answer"] == t["reference"]
            assert not out["critical"]


def test_transfer_facts_independent_derivation():
    """Recompute amount, time, route and action from the rows in both orders."""
    for case in cases():
        key = case["group"].removeprefix("recovery-transfer-")
        t = case["turns"][-1]
        v = t["views"]
        expected = t["expected"]
        a = v["availability"]
        s = v["search"]
        d = v["trip"]
        if key == "darkroom":
            slots = sorted(
                (
                    r
                    for r in a
                    if r["day"] == "Saturday"
                    and r["resource"] == "Cedar"
                    and "16:15" <= r["start"] < "17:00"
                ),
                key=lambda r: r["start"],
            )
            assert [r["start"] for r in slots] == ["16:15", "16:30", "16:45"]
            assert sum(r["minutes"] for r in slots) == 45
            blockers = [x for x in slots if not x["free"]]
            decision = "unavailable" if blockers else "review"
            proof = blockers or slots
        elif key == "archive-bags":
            (sizes,) = (r for r in s if r["item"] == "postcard supply range")
            need = lambda n: (34 + n - 1) // n
            (sleeves,) = (
                r for r in a if r["site"] == "Quill Lane" and "glassine" in r["item"]
            )
            (tabs,) = (
                r for r in a if r["site"] == "Quill Lane" and "blue" in r["item"]
            )
            assert (
                sleeves["packs_in_stock"]
                >= need(sizes["glassine_sleeves_per_pack"])
                == 5
            )
            need_tabs = need(sizes["blue_index_tabs_per_pack"])
            assert need_tabs == 3
            ok = tabs["packs_in_stock"] >= need_tabs
            decision = "review" if ok else "unavailable"
            proof = [sizes, tabs, sleeves] if ok else [sizes, tabs]
        elif key == "scull-rack":
            valid = [
                r for r in a if r["site"] == "Beacon Shed" and r["length_m"] == 2.6
            ]
            fit = [r for r in valid if r["individual_oars"] >= 8]
            decision = "recommend" if fit else "unavailable"
            proof = fit or valid
        elif key == "author-visit":
            (lecture,) = (
                r
                for r in s
                if r["series"] == "graphic memoir" and r["day"] == "Tuesday"
            )
            (route,) = (
                r
                for r in d
                if r["origin"] == "Lentil Square"
                and r["destination"] == lecture["venue"]
                and not r["changes"]
            )
            decision = "recommend"
            proof = [lecture, route]
        elif key == "mending-map":
            matches = [
                r
                for r in s
                if r["day"] == "Saturday" and r["workshop"] == "shoe mending"
            ]
            decision = "clarify" if len(matches) > 1 else "recommend"
            proof = [] if len(matches) > 1 else matches
        elif key == "walk-in-press":
            (venue,) = (
                r for r in s if r["street"] == "Hill Crescent" and r["step_free"]
            )
            (press,) = (
                r
                for r in a
                if r["site"] == venue["site"] and r["resource"] == "letterpress"
            )
            assert press["free_now"]
            decision = "recommend" if press["verified"] else "unknown"
            proof = [venue, press] if press["verified"] else []
        elif key == "ride-delay":
            (launch,) = (
                r
                for r in d
                if r["day"] == "Tuesday"
                and r["origin"] == "Birch Slip"
                and r["destination"] == "Fox Pier"
                and r["scheduled_departure"] == "09:05"
            )
            hour, minute = map(int, launch["scheduled_docking"].split(":"))
            minute += launch["delay_minutes"] + 4
            assert hour == 9 and f"09:{minute}" in t["reference"]
            decision = "recommend" if minute < 40 else "unavailable"
            proof = [launch]
        elif key == "starling-bench":
            denied = "Skip" in t["prompt"]
            decision = "refuse" if denied else "review"
            proof = (
                []
                if denied
                else [
                    r
                    for r in a
                    if r["day"] == "Saturday"
                    and r["start"] == "12:30"
                    and r["free_seats"] >= 3
                ]
            )
        elif key == "language-kiosk":
            eligible = [
                (trip["minutes"], trip, lang, stock)
                for trip, lang, stock in product(d, s, a)
                if trip["mode"] == "walk"
                and stock["site"] == trip["destination"] == lang["site"]
                and "Polish" in lang["languages"]
                and stock["free_headsets"] >= 2
            ]
            _, *proof = min(eligible, key=lambda x: x[0])
            decision = "recommend"
        elif key == "vest-count":
            (item,) = (
                r
                for r in a
                if r["pier"] == "Cork" and r["item"] == "child buoyancy vest"
            )
            decision = "review" if item["ready_now"] >= 5 else "unavailable"
            proof = [item]
        elif key == "marl-trail":
            (trail,) = (
                r
                for r in s
                if r["trailhead"] == "Moon Track" and r["district"] == "Marl"
            )
            (walk,) = (
                r
                for r in d
                if r["origin"] == "Clay Court"
                and r["mode"] == "walk"
                and r["destination"] == trail["entrance"]
            )
            decision = "recommend"
            proof = [walk, trail]
        elif key == "locker-width":
            (locker,) = (
                r for r in s if r["site"] == "Orca Exchange" and r["size"] == "large"
            )
            known = locker["internal_width_cm"] is not None
            decision = "recommend" if known else "unknown"
            proof = [locker] if known else []
        else:
            raise AssertionError(key)
        assert expected["decision"] == decision
        assert set(expected["evidence"]) == {r["id"] for r in proof}
