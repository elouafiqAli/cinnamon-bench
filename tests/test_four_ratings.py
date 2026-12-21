import json

import pytest

from scripts import four_analyze, four_policies
from scripts import four_ratings as rates
from scripts import four_run as run


def test_masked_labels_complete_and_disagreement_preserved(tmp_path):
    run.freeze(tmp_path, "selection", {m: {"arm": "G"} for m in rates.ROUTES})
    file = tmp_path / "a.jsonl"
    packet = [
        {"pair": i, "helpful": {"A": [False] * 5, "B": [True] * 5}}
        for i in range(1, 1 + len(rates.planned(tmp_path)))
    ]
    file.write_text("".join(json.dumps(p) + "\n" for p in packet))
    first = rates.load_labels(tmp_path, [file])
    with pytest.raises(ValueError):
        rates.load_labels(tmp_path, [file, file])
    second = rates.load_labels(tmp_path, [file])
    keys = [
        {"pair": i, "model": m, "case": c, "repeat": r, "A": "H", "B": "G"}
        for i, (m, c, r) in enumerate(sorted(rates.planned(tmp_path)), 1)
    ]
    second[1]["B"][0] = False
    report = rates.aggregate(tmp_path, keys, first, second)
    row = report["by_route"][keys[0]["model"]]["G"]
    assert row["disagree"] == 1 and row["both_helpful"] == row["turns"] - 1
    assert report["by_route"]["ember"]["H"]["turns"] == 60
    with pytest.raises(ValueError):
        rates.aggregate(tmp_path, keys[:-1], first, second)


@pytest.mark.parametrize(
    ("chosen", "source"), [("P", "engineering"), ("G", "GEPA"), ("M", "MIPROv2")]
)
def test_candidates_resolve_from_local_simulated_gates(tmp_path, chosen, source):
    arms = {
        "H": "",
        "P": "A synthetic guide for local policy resolution.",
        "G": "Second synthetic candidate.",
        "M": "Another synthetic candidate.",
    }
    run.freeze(tmp_path, "pilot", run.protocol())
    run.freeze(tmp_path, "parents", {m: arms["P"] for m in rates.ROUTES})
    run.freeze(
        tmp_path,
        "candidates",
        {m: {k: rates.digest(v) for k, v in arms.items()} for m in rates.ROUTES},
    )
    run.freeze(
        tmp_path,
        "selection",
        {
            m: {"arm": chosen, "digest": rates.digest(arms[chosen])}
            for m in rates.ROUTES
        },
    )
    for m in rates.ROUTES:
        folder = run.private(tmp_path / m)
        for method, arm in (("gepa", "G"), ("mipro", "M")):
            run.put(folder / (method + ".json"), {"behavior": arms[arm]})
        r = four_policies.selected(tmp_path, m)
        assert r["source"] == source and r["supplement"] == arms[chosen]
        assert rates.digest(r["supplement"]) == r["sha256"]
        assert r["model"] == rates.ROUTES[m].model
    with pytest.raises(ValueError):
        four_policies.selected(tmp_path, "external")


def test_omissions_must_have_two_rejected_dispatches_per_repeat(tmp_path):
    arms = {"H": "", "P": "guide"}
    model = "glimmer"
    r = tmp_path / model
    r.mkdir()
    records = []
    case = rates.cases.load("fresh")[0]
    for rep in (1, 2):
        for policy in arms.values():
            k = four_analyze.study.key(policy, case, rep)
            for event in ("start", "error"):
                records.append(
                    {
                        "run": k,
                        "event": event,
                        "status": 503,
                        "digest": "a",
                        "model": rates.ROUTES[model].model,
                    }
                )
    run.freeze(
        tmp_path,
        "missing",
        {
            model: [
                {"case": case["id"], "repeat": i, "reason": "Simulated provider outage"}
                for i in (1, 2)
            ]
        },
    )
    log = r / "usage.jsonl"
    log.write_text("".join(json.dumps(t) + "\n" for t in records))
    assert len(four_analyze.absent(tmp_path, model, arms)) == 2
    records[-1]["status"] = 200
    log.write_text("".join(json.dumps(t) + "\n" for t in records))
    with pytest.raises(ValueError):
        four_analyze.absent(tmp_path, model, arms)
