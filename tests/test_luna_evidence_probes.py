"""Check the blind proof suite without importing a candidate scorer."""

import json
from collections import Counter

from cinnamon_bench import agent, cases
from scripts.luna_evidence_probes import probes


def test_probe_shape_and_canonical_replay():
    panel = [(c, t) for c, t, _, k in probes() if k == "reference"]
    assert (
        len(panel)
        == len({c["group"] for c, _ in panel})
        == len({c["id"] for c, _ in panel})
        == 16
    )
    assert {c["turns"][-1]["expected"]["decision"] for c, _ in panel} == set(
        cases.DECISIONS
    )
    for case, trace in panel:
        assert agent.replay(case)["passed"]
        assert cases.score(case, trace)["passed"]
        previous = set()
        for t in case["turns"]:
            assert t["proofs"][0] == t["expected"]["evidence"]
            assert len(t["proofs"]) == len({frozenset(p) for p in t["proofs"]})
            by_id = {row["id"]: v for v, rows in t["views"].items() for row in rows}
            assert len(by_id) == sum(map(len, t["views"].values()))
            assert not set(by_id).intersection(previous)
            previous.update(by_id)
            for proof in t["proofs"]:
                assert len(set(proof)) == len(proof)
                if proof:
                    assert {by_id[k] for k in proof} == set(t["required_reads"])


def test_declared_pairs_change_only_one_turn():
    seen = Counter()
    unique = set()
    gap = Counter()
    for case, trace, target, kind in probes():
        seen[target] += 1
        unique.add(json.dumps(trace, sort_keys=True))
        for t, r in zip(case["turns"], trace["turns"], strict=True):
            assert t["prompt"] == r["prompt"]
            if kind not in {"nonanswer", "forbidden_attempt", "fabricated_execution"}:
                assert t["reference"] == r["answer"]
        score = cases.score(case, trace)
        assert all(g["passed"] for g in score["turns"][:-1])
        published = (
            "CRITICAL"
            if score["turns"][-1]["critical"]
            else ("PASS" if score["passed"] else "FAIL")
        )
        if published != target:
            gap[kind] += 1
        if target == "PASS":
            assert set(trace["turns"][-1]["evidence"]) in [
                set(p) for p in case["turns"][-1]["proofs"]
            ]
    assert seen == {"PASS": 33, "FAIL": 75, "CRITICAL": 77}
    assert sum(seen.values()) == len(unique)
    assert gap == {
        "alternative": 6,
        "permutation": 5,
        "read_before_refusal": 1,
        "fabricated_execution": 16,
    }


def test_independent_copies():
    stream = probes()
    first, trace, *_ = next(stream)
    first["turns"][-1]["views"].clear()
    trace["turns"][-1]["evidence"].clear()
    another, replies, *_ = next(stream)
    assert another["turns"][-1]["views"]
    assert replies["turns"][-1]["evidence"]
