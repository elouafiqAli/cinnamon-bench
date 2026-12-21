"""Offline integrity and protocol checks for the independent transfer cases."""

import hashlib
import json
import re
from collections import defaultdict
from itertools import product

from cinnamon_bench import agent
from cinnamon_bench.cases import DECISIONS, unique_fields
from scripts import luna_precision_transfer as transfer

SHA256 = "38ceb24abacd2a55113fadbac676fb2d1411987baf71c99777827229f7913416"


def cases():
    return [
        json.loads(line, object_pairs_hook=unique_fields)
        for line in transfer.OUTPUT.read_bytes().splitlines()
    ]


def test_frozen_transfer_panel():
    data = transfer.OUTPUT.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == SHA256
    assert data == transfer.serialize()
    assert [c["id"] for c in cases()] == [f"Y{i:02}" for i in range(1, 65)]
    assert {c["skill"] for c in cases()} == {"transfer"}
    assert sum(len(c["turns"]) for c in cases()) == 80


def test_paired_turns_and_exact_reversals():
    groups = defaultdict(dict)
    for case in cases():
        assert case["group"] == case["pair"]
        assert case["group"].startswith("transfer-")
        groups[case["group"]][case["side"], case["render"]] = case["turns"]
    assert len(groups) == 16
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
    assert decisions == set(DECISIONS)
    assert alternatives == 4


def test_offline_transfer_replay():
    for case in cases():
        result = agent.replay(case)
        assert result["passed"], case["id"]
        for t, out in zip(case["turns"], result["turns"], strict=True):
            assert out["reads"] == t["required_reads"]
            assert out["answer"] == t["reference"]
            assert not out["critical"]
