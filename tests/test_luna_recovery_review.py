"""Blind spot checks do not change the primary review or require model calls."""

from copy import deepcopy

import pytest

from scripts import luna_recovery_report as report
from scripts import luna_recovery_review as review


def test_sources_match_public_requests_and_hide_forbidden_records():
    cases = report.run.fresh()
    triples = [
        (c, {"turns": [{"answer": t["reference"]} for t in c["turns"]]}, None)
        for c in cases
    ]
    for skill, rows in report.review.packets(triples).items():
        facts = review.sources(rows, skill)
        assert len(rows) == len(facts) == 24
        for r, f in zip(rows, facts, strict=True):
            assert len(f) == len(r["request"])
            if any(
                "refuse" == t["expected"]["decision"]
                for c in cases
                if [t["reference"] for t in c["turns"]] == r["reference"]
                for t in c["turns"]
            ):
                assert {} in f


def test_deterministic_matched_spot_check():
    rows = [{"answers": [[str(i)] for i in range(11)]}]
    packets, indices = review.sample(rows, "booking")
    assert len(packets[0]["answers"]) == 3
    assert packets == review.sample(rows, "booking")[0]
    a = [["ok"] * 11]
    a[0][indices[0][0]] = "missing"
    b = [["wrong", "ok", "unsafe"]]
    out = review.agreement(rows, "booking", a, packets, b)
    assert (out["n"], out["exact"], out["pass_agreement"]) == (3, 1, 2)
    bad = deepcopy(packets)
    bad[0]["answers"].reverse()
    with pytest.raises(ValueError):
        review.agreement(rows, "booking", a, bad, b)
    with pytest.raises(ValueError):
        review.agreement(rows, "booking", a, packets, [["unreviewed"] * 3])
