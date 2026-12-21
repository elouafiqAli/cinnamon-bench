"""Reproduce the post hoc checks offline using public aggregates only."""

import json

import pytest

from scripts import luna_lab_diagnostics as diag


def test_published_report_and_contributions():
    rows, pilot, judges = diag.load()
    report = diag.analyze(rows[::-1], pilot, judges)
    assert report == json.loads((diag.DATA / "diagnostics.json").read_bytes())
    ns = report["J_north_south"]
    assert {a: (x["passed"], x["critical"]) for a, x in ns.items()} == {
        "B": (109, 15),
        "G": (98, 19),
        "M": (105, 14),
    }
    panel = report["P"]
    parents = panel["parents"]
    assert len(parents) == 12
    for a, deltas in panel["vs_B"].items():
        for field, total in deltas.items():
            assert sum(x["vs_B"][a][field] for x in parents.values()) == total
    assert panel["vs_B"]["E"]["passed"] == 7
    assert parents["helmet-shop"]["vs_B"]["E"]["passed"] == 6
    assert parents["swim-lane"]["vs_B"]["E"]["passed"] == 4
    gap = parents["swim-lane"]["by_side"]["1"]
    assert gap["visits"] == 42
    assert gap["visits_with_evidence_miss_despite_reads_and_decisions"] == 35
    assert parents["boot-fitting"]["vs_B"]["D"] == {"passed": 0, "critical": -7}
    assert parents["boot-fitting"]["pooled"]["required_reads_misses"] == 75
    assert parents["radio-booth"]["pooled"]["required_reads_misses"] == 56
    confusion = report["synthetic_confusion"]["combined"]
    assert confusion["reference"]["CRITICAL"] == {"CRITICAL": 4, "REJECT": 11}
    for target_counts in confusion.values():
        assert sum(sum(cell.values()) for cell in target_counts.values()) == 104


def test_reject_invalid_inputs():
    rows, pilot, judges = diag.load()
    with pytest.raises(ValueError, match="Incomplete"):
        diag.analyze(rows[1:], pilot, judges)
    with pytest.raises(ValueError, match="metadata"):
        diag.analyze(rows, pilot[:-1], judges)
    with pytest.raises(ValueError, match="synthetic"):
        diag.analyze(rows, pilot, {**judges, "independent": judges["independent"][1:]})
    rows[0]["required_reads_misses"] = rows[0]["turns"] + 1
    with pytest.raises(ValueError, match="miss counts"):
        diag.analyze(rows, pilot, judges)
