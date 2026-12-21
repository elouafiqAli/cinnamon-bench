import json

import pytest

from scripts import four_analyze, four_blind, four_policies, four_reader
from scripts import four_ratings as rates
from scripts import four_run as run


@pytest.fixture
def masked(tmp_path, monkeypatch):
    """Synthetic traces, independently saved passes and the real masked export."""
    root = run.private(tmp_path / "study")
    folder = root / "mask"
    run.freeze(root, "pilot", run.protocol())
    monkeypatch.setattr(run, "request", lambda *_: pytest.fail("No inference"))
    monkeypatch.setattr(run, "finalists", lambda *_: {"H": "", "G": "candidate"})
    for m in run.ROUTES:
        traces = run.private(root / m / "episodes")
        for case in run.cases.load("fresh"):
            for repeat in (1, 2):
                for extra in run.finalists(root, m).values():
                    turns = [
                        {
                            "prompt": t["prompt"],
                            "answer": "same" if repeat == 1 else extra or "base",
                        }
                        for t in case["turns"]
                    ]
                    run.put(
                        traces / (run.key(extra, case, repeat) + ".json"),
                        {
                            "spec": run.digest([run.H, m, extra, case, repeat]),
                            "trace": {"turns": turns},
                        },
                    )
    four_blind.export(root, folder)
    key = run.read(folder / "key.json")
    labels = [
        json.dumps({"pair": k["pair"], "helpful": {s: [k[s] == "G"] * 5 for s in "AB"}})
        + "\n"
        for k in key
    ]
    for prefix in "ab":
        for n in (1, 2):
            (folder / f"{prefix}{n}.jsonl").write_text("".join(labels[n - 1 :: 2]))
    return root, key, folder


def _passes(root, folder):
    return [
        rates.load_labels(root, [folder / f"{p}{i}.jsonl" for i in (1, 2)])
        for p in "ab"
    ]


def test_masked_labels_complete_and_disagreement_preserved(masked):
    root, key, folder = masked
    path = folder / "b1.jsonl"
    labels = list(map(json.loads, path.read_text().splitlines()))
    side = "A" if key[0]["A"] == "G" else "B"
    labels[0]["helpful"][side][0] = False
    path.write_text("".join(json.dumps(x) + "\n" for x in labels))
    first, second = _passes(root, folder)
    report = rates.aggregate(root, key, first, second)
    row = report["by_route"][key[0]["model"]]["G"]
    assert row["disagree"] == 1 and row["both_helpful"] == row["turns"] - 1
    assert report["by_route"]["ember"]["H"]["turns"] == 60
    assert report["binding_sha256"] == run.read(folder / "binding.json")
    run.freeze(root, "helpfulness", report)
    assert len(four_reader._reviews(root)) == 480
    with pytest.raises(ValueError):
        rates.aggregate(root, key[:-1], first, second)


@pytest.mark.parametrize("alias", ["same", "symlink", "hardlink"])
def test_reject_shared_shard_even_under_alias(masked, alias):
    root, key, folder = masked
    original = folder / "a1.jsonl"
    path = folder / "other.jsonl"
    if alias == "symlink":
        path.symlink_to(original)
    elif alias == "hardlink":
        path.hardlink_to(original)
    else:
        path = original
    with pytest.raises(ValueError, match="Duplicate reviewer shard"):
        rates.load_labels(root, [original, path])
    first, second = _passes(root, folder)
    assert first == second
    rates.aggregate(root, key, first, second)  # Independent reviewers may agree.
    shared = rates.load_labels(root, [path, folder / "b2.jsonl"])
    with pytest.raises(ValueError, match="Overlapping reviewer shards"):
        rates.aggregate(root, key, first, shared)


@pytest.mark.parametrize("repeat", [1, 2])
def test_reject_swapped_key_even_for_identical_replies(masked, repeat):
    root, key, folder = masked
    row = next(k for k in key if k["repeat"] == repeat)
    row["A"], row["B"] = row["B"], row["A"]
    with pytest.raises(ValueError, match="binding"):
        rates.aggregate(root, key, *_passes(root, folder))


def test_reject_missing_binding(masked):
    root, key, folder = masked
    (folder / "binding.json").unlink()
    with pytest.raises(ValueError, match="binding"):
        rates.aggregate(root, key, *_passes(root, folder))


@pytest.mark.parametrize("field", ["prompt", "reference", "A", "B"])
def test_reject_edited_packets_even_with_recomputed_binding(masked, field):
    root, key, folder = masked
    path = folder / "packets.jsonl"
    packets = list(map(json.loads, path.read_text().splitlines()))
    packets[0]["turns"][4][field] = "edited"
    raw = "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in packets)
    path.write_text(raw)
    passes = _passes(root, folder)
    with pytest.raises(ValueError, match="binding"):
        rates.aggregate(root, key, *passes)
    (folder / "binding.json").write_text(json.dumps(run.digest([key, raw])))
    with pytest.raises(ValueError, match="keyed trace"):
        rates.aggregate(root, key, *passes)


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
