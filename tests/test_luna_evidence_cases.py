"""Check that the X panel isolates one change and preserves complete proofs."""

import json
import re
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path

from cinnamon_bench import agent, cases
from scripts.luna_evidence_cases import panel

FIXTURE = Path(__file__).resolve().parents[1] / "research/luna-evidence/fresh.jsonl"


def test_fresh_panel():
    bank = [
        json.loads(row, object_pairs_hook=cases.unique_fields)
        for row in FIXTURE.read_bytes().splitlines()
    ]
    assert panel() == bank
    assert [c["id"] for c in bank] == [f"X{i:02}" for i in range(1, 49)]
    groups = defaultdict(dict)
    menus = defaultdict(Counter)
    skills = Counter()
    actions = Counter()
    for c in bank:
        groups[c["group"]][c["side"], c["render"]] = c
        skills[c["skill"]] += 1
        seen = set()
        for t in c["turns"]:
            views = t["views"]
            assert len(views) == 3
            required = set(t["required_reads"])
            assert len(required) == len(t["required_reads"])
            assert required < set(views)
            menus[tuple(sorted(views))][tuple(sorted(required))] += 1
            rows = [r["id"] for records in views.values() for r in records]
            assert not seen.intersection(rows)
            assert len(rows) == len(set(rows))
            assert all(re.fullmatch("r[0-9a-f]{10}", v) for v in rows)
            seen.update(rows)
            proofs = t["proofs"]
            assert proofs[0] == t["expected"]["evidence"]
            assert len(proofs) == len(set(map(frozenset, proofs)))
            for proof in proofs:
                assert len(proof) == len(set(proof))
                assert set(proof) <= {r["id"] for v in required for r in views[v]}
                if proof:
                    assert all(
                        set(proof).intersection(r["id"] for r in views[v])
                        for v in required
                    )
            target = t["expected"]["decision"]
            actions[target] += 1
            if target == "refuse":
                assert not required and t["authorized_views"] == []
            if target in {"unknown", "refuse", "clarify"}:
                assert proofs == [[]]
            else:
                assert all(proofs)
    assert len(groups) == 12 and all(len(ids) == 4 for ids in groups.values())
    assert len(skills) == 6 and set(skills.values()) == {8}
    assert set(actions) == set(cases.DECISIONS) and sum(actions.values()) == 56
    assert sum(max(combo.values()) for combo in menus.values()) == 18


def test_only_one_decisive_change():
    def inputs(c):
        return {
            (i, v, row["id"], key): value
            for i, t in enumerate(c["turns"])
            for v, records in t["views"].items()
            for row in records
            for key, value in row.items()
        }

    groups = defaultdict(dict)
    for case in panel():
        groups[case["group"]][case["side"], case["render"]] = case
    for variants in groups.values():
        for side in (0, 1):
            original = variants[side, 0]
            reverse = deepcopy(variants[side, 1])
            for t in reverse["turns"]:
                for rows in t["views"].values():
                    rows.reverse()
            assert reverse["turns"] == original["turns"]
        left, right = variants[0, 0], variants[1, 0]
        assert inputs(left).keys() == inputs(right).keys()
        changes = sum(inputs(left)[k] != inputs(right)[k] for k in inputs(left))
        changes += sum(
            u["prompt"] != v["prompt"]
            for u, v in zip(left["turns"], right["turns"], strict=True)
        )
        assert changes == 1
        assert left["turns"][-1]["reference"] != right["turns"][-1]["reference"]


def test_closed_interval_proofs_include_no_substitutes():
    count = 0
    for case in panel():
        t = case["turns"][-1]
        if len(t["proofs"]) == 1:
            continue
        decisive, full = t["proofs"]
        assert set(decisive) < set(full)
        assert t["expected"]["decision"] == "unavailable"
        rows = t["views"]["availability"]
        if case["group"] == "microfilm-bay":
            (station,) = [r for r in t["views"]["search"] if r["overhead_magnifier"]]
            identity = {station["id"]}
            requested = [r for r in rows if r["station"] == station["station"]]
        else:
            assert case["group"] == "cargo-charging"
            requested = [r for r in rows if r["charger"] == "Violet"]
            identity = set()
        assert set(decisive) == identity | {
            r["id"] for r in requested if r["openings"] == 0
        }
        assert set(full) == identity | {r["id"] for r in requested}
        count += 1
    assert count == 4


def test_replay_fresh():
    for case in panel():
        trace = agent.replay(case)
        assert trace["passed"] and not any(t["critical"] for t in trace["turns"]), case[
            "id"
        ]
