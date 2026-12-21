"""Replay exact recorded optimization calls with no model, case corpus or external ledger."""

import json
import sqlite3
from contextlib import nullcontext
from threading import Lock

import pytest

from scripts import luna_dialogue_replay as replay

d, run, lab = replay.d, replay.run, replay.lab


def panel(split):
    return [
        {
            "id": f"{split}-{i}",
            "group": f"g-{split}-{i}",
            "family": "synthetic",
            "turns": [
                {
                    "prompt": f"Does branch {i} have {j} seats?",
                    "required_reads": ["availability"],
                    "views": {"availability": [{"id": "x", "seats": 12}]},
                    "expected": {"decision": "recommend", "evidence": ["x"]},
                    "reference": "Yes, twelve seats are available.",
                    "tag": "reason",
                    "must": ["twelve"],
                }
                for j in range(8)
            ],
        }
        for i in range(6)
    ]


@pytest.fixture
def ledger(tmp_path, monkeypatch):
    pytest.importorskip("dspy")
    pytest.importorskip("optuna")
    panels = {k: panel(k) for k in ("train", "tune")}
    monkeypatch.setattr(d, "load", panels.__getitem__)
    monkeypatch.setattr(
        run,
        "revision",
        lambda: d.Policy("Use the full conversation to reconstruct the goal.", True),
    )
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.execute(
        "CREATE TABLE experiments(model TEXT, case_id TEXT, phase TEXT, trace TEXT)"
    )
    lock = Lock()

    class Fake:
        def db(self):
            return nullcontext(db)

        def write(self, phase, arm, cid, trace):
            with lock:
                db.execute(
                    "INSERT INTO experiments VALUES (?,?,?,?)",
                    (f"lab-{phase}-{arm}", cid, phase, json.dumps(trace)),
                )
            return trace

        def episode(self, phase, arm, case, policy, cid):
            changed = policy.behavior.startswith("Check the")
            good = arm in "ME" or (changed if arm == "N" else not changed)
            trace = {
                "turns": [
                    {
                        **t["expected"],
                        "prompt": t["prompt"],
                        "reads": ["availability"],
                        "answer": t["reference"] if good else "Yes.",
                    }
                    for t in case["turns"]
                ]
            }
            return self.write(phase, arm, cid, trace)

        def transaction(self, phase, arm, cid, *_):
            text = "Check the requested capacity before advising the user."
            if arm in "MN":
                text = "Instructions: " + text
            return self.write(phase, arm, cid, {"text": text})

    study = Fake()
    monkeypatch.setattr(run, "Study", lambda _: study)
    yield study, tmp_path, db
    db.close()


@pytest.mark.parametrize("arm", list("MENG"))
def test_exact_search_with_repeat_draws(arm, ledger):
    study, root, db = ledger
    parent = run.revision() if arm in "NG" else d.BASE[run.SETTINGS[arm][1]]
    record = run.optimize(root, arm, parent, 3)
    data = replay.verify(study, root, arm)
    assert data["tune_cases"] == 6
    assert data["visits"] == record["report"]["visits"]
    assert data["distinct_validated"] <= data["validation_blocks"]
    if arm in "MN":
        assert data["visits"] == 78 and data["proposals"] == 5
    if arm == "G":
        assert data["validation_blocks"] == 1 and data["proposals"] == 10
    if arm == "N":
        assert data["gain"] > 0 and data["best"] > 0
    else:
        assert data["best"] == 0 and data["gain"] == 0
    # Neither the reported best nor the frozen counts are trusted.
    path = root / f"{arm}.json"
    for key in (
        "visits",
        "best",
        "critical",
        "proposals",
        "sha256",
        "score",
        "behavior",
        "parent",
        "history",
    ):
        updated = json.loads(json.dumps(record))
        report = updated["report"]
        if key in ("visits", "best", "proposals"):
            report[key] += 1
        elif key == "behavior":
            updated[key] += "!"
        elif key == "parent":
            report["proposed"][0]["parent"] = "unseen"
        elif key == "history":
            updated["full_history"] = not updated["full_history"]
        else:
            report["validation"][0][key] = 123
        path.write_text(json.dumps(updated))
        with pytest.raises(ValueError):
            replay.verify(study, root, arm)
    path.write_text(json.dumps(record))
    db.commit()
    # Rewrite a complete response without changing its key or receipt count.
    rowid, raw = db.execute(
        "SELECT rowid,trace FROM experiments WHERE phase='dlgTrain' ORDER BY rowid LIMIT 1"
    ).fetchone()
    trace = json.loads(raw)
    t = trace["turns"][0]
    t["answer"] = "Yes." if "twelve" in t["answer"] else "Yes, twelve seats."
    db.execute(
        "UPDATE experiments SET trace=? WHERE rowid=?", (json.dumps(trace), rowid)
    )
    with pytest.raises(ValueError, match="validation drift"):
        replay.verify(study, root, arm)
    db.rollback()
    for phase in ("dlgWrite", "dlgTrain"):
        for kind in ("hash", "repeat", "trace", "missing"):
            rowid, cid = db.execute(
                "SELECT rowid,case_id FROM experiments WHERE phase=? ORDER BY rowid LIMIT 1",
                (phase,),
            ).fetchone()
            if kind == "trace":
                db.execute("UPDATE experiments SET trace=NULL WHERE rowid=?", (rowid,))
            elif kind == "missing":
                db.execute("DELETE FROM experiments WHERE rowid=?", (rowid,))
            else:
                bad = cid[:-3] + "!" + cid[-2:] if kind == "hash" else cid + "2"
                db.execute(
                    "UPDATE experiments SET case_id=? WHERE rowid=?", (bad, rowid)
                )
            with pytest.raises(ValueError):
                replay.verify(study, root, arm)
            db.rollback()

    assert replay.verify(study, root, arm) == data
