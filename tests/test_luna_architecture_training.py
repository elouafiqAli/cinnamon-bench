"""Offline tests cover committed search artifacts and a synthetic GEPA minibatch."""

import json
import sqlite3
from contextlib import closing

import pytest

from scripts import luna_architecture_training as training

d, lab, opt = training.d, training.lab, training.opt


def test_public_training_lineage_and_omissions():
    material = training.export()
    assert not material["verified"]
    assert "private ledger" in material["notice"]
    assert material["system"] == opt.SYSTEM
    policies = lab.read(d.DATA / "policies.json")
    for arm, record in material["arms"].items():
        parent = record["parent"]
        seed = record["validation"][0]
        winner = record["validation"][record["best"]]
        assert seed["text"] == policies[parent]["behavior"]
        assert winner["text"] == policies[arm]["behavior"]
        assert winner["instruction_changed"]
        for i, block in enumerate(record["validation"]):
            assert block["sha256"] == opt._hash(block["text"])
            instruction, _, demo = block["text"].partition(material["demo_marker"])
            if block["proposal"] is None:
                assert instruction == seed["text"]
            else:
                proposal = record["proposals"][block["proposal"]]
                assert i in proposal["blocks"]
                assert instruction == proposal["instruction"]
            if demo:
                writer = record["proposals"][block["example_source"]]
                assert (
                    json.loads(demo) == json.loads(writer["user"])["training_excerpt"]
                )
            else:
                assert block["example_source"] is None
        for proposal in record["proposals"]:
            assert not proposal["verified"] and proposal["sha256"] is None
            if arm in "MN":
                user = json.loads(proposal["user"])
                assert user["previous"] == seed["text"]
                assert user["strategy"] == proposal["strategy"]
                assert user["contract"] == d.CONTRACT
                assert user["tools"][0]["function"]["name"] == "read"
                assert user["training_excerpt"]
                assert "training_feedback" not in user
                assert winner["example_source"] != winner["proposal"]
            else:
                assert proposal["user"] is None
                assert proposal["previous"] in [v["text"] for v in record["validation"]]
    assert json.loads(json.dumps(material)) == material


def test_gepa_uses_only_the_matching_hashed_context():
    rows = d.load("train")[:2]
    cases = {row["id"]: row for row in rows}
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE experiments(model,case_id,trace)")
        for case in rows:
            trace = d.agent.replay(case)
            trace["unexpected"] = "private-field-sentinel"
            db.execute(
                "INSERT INTO experiments VALUES (?,?,?)",
                ("lab-dlgTrain-G", case["id"] + "-digest-1", json.dumps(trace)),
            )
        db.execute("INSERT INTO experiments VALUES ('lab-dlgTrain-N','unrelated',NULL)")
        contexts = list(training._feedback(db, "G", 4, cases, ""))
        # Both examples have perfect performance, either order is possible.
        assert len(contexts) == 2 and contexts[0] != contexts[1]
        key = training.replay._writer_key("previous", contexts[1])
        prompt = training._prompt("previous", contexts, key)
        assert "private-field-sentinel" not in prompt
        assert (
            json.loads(prompt)["training_feedback"] == contexts[1]["training_feedback"]
        )
        with pytest.raises(ValueError, match="recorded request"):
            training._prompt("changed", contexts, key)
        with pytest.raises(ValueError, match="Missing GEPA"):
            training._feedback(db, "G", 2, cases, "")
        db.execute("UPDATE experiments SET case_id='tune-key-1' WHERE rowid=2")
        with pytest.raises(ValueError, match="Non-training"):
            training._feedback(db, "G", 4, cases, "")


def test_missing_private_source_does_not_fall_back(tmp_path):
    with pytest.raises(FileNotFoundError):
        training.export(tmp_path)
    assert not (tmp_path / "ledger.sqlite").exists()


@pytest.mark.parametrize(
    "field",
    ["sha256", "text", "example_changed", "instruction_changed", "unexpected_metadata"],
)
def test_reject_changed_public_search(monkeypatch, field):
    original = lab.read

    def corrupted(path):
        item = original(path)
        if path.name == "search-M.json":
            block = item["report"]["validation"][1]
            block[field] = None
        return item

    monkeypatch.setattr(lab, "read", corrupted)
    with pytest.raises(ValueError):
        training.export()
