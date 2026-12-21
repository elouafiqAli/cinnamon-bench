"""Offline writer prompts, proposal provenance and full validation curves.

Pass the private study directory for GEPA's training feedback. Its writer prompts
contain synthetic training replies and must stay in the private reader. The public
mode explicitly omits these messages. Neither mode sends requests to a provider.
"""

import json
import sqlite3
from contextlib import closing, nullcontext
from pathlib import Path

from scripts import luna_dialogue as d
from scripts import luna_dialogue_replay as replay
from scripts import luna_dialogue_run as run
from scripts import luna_dialogue_search as opt
from scripts import luna_effort_export as screen
from scripts import luna_lab as lab

require = d.require


class _Snapshot:
    """Use a single read-only transaction for verification and prompt reconstruction."""

    def __init__(self, db):
        self._db = db

    def db(self):
        return nullcontext(self._db)


def _prompt(previous, contexts, key):
    # Serialize the original argument order. The request digest hashes the two
    # messages, including the exact user string. GEPA ties can give two orders.
    read = d.agent._tools({"search", "availability", "trip", "my_reservations"})[0]
    for context in contexts:
        user = opt._json(
            {
                "contract": d.CONTRACT,
                "tools": [read, d.live.CHECK, *d.experiment.TERMINALS],
                "previous": previous,
                **context,
            }
        )
        chat = [
            {"role": "system", "content": opt.SYSTEM},
            {"role": "user", "content": user},
        ]
        if key is None or lab.digest(chat) == key:
            return user
    raise ValueError("Writer dialogue does not match the recorded request")


def _feedback(db, arm, rowid, train, demo):
    """Only the training minibatch immediately preceding a GEPA rewrite is visible."""
    batch = db.execute(
        """SELECT case_id,trace FROM experiments
           WHERE model=? AND rowid < ? ORDER BY rowid DESC LIMIT ?""",
        (f"lab-dlgTrain-{arm}", rowid, opt.BATCH),
    ).fetchall()
    require(len(batch) == opt.BATCH, "Missing GEPA feedback")
    outcomes = []
    for cid, raw in batch:
        name = cid.rsplit("-", 2)[0]
        require(name in train, "Non-training record in reflection")
        trace = json.loads(raw, object_pairs_hook=d.cases.unique_fields)
        outcomes.append((name, d.grade(train[name], trace)))
    return replay._reflection(train, outcomes, demo)


def _settings(mipro):
    if mipro:
        return {
            "trials": opt.TRIALS,
            "candidate_slots": len(opt.TIPS) + 1,
            "sampler": "Multivariate TPE",
            "max_labeled_demos": 1,
            "max_bootstrapped_demos": 0,
            "minibatch": False,
        }
    return {
        "max_metric_calls": opt.TARGET,
        "reflection_minibatch_size": opt.BATCH,
        "candidate_selection_strategy": "pareto",
        "acceptance_criterion": "improvement_or_equal",
        "use_merge": False,
        "skip_perfect_score": False,
    }


def _arm(arm, train, policies, db, root):
    method, parent, seed = run.SETTINGS[arm]
    mipro = method == "M"
    saved = lab.read(d.DATA / f"search-{arm}.json")
    report = saved["report"]
    start = run.revision() if parent == "R" else d.BASE[parent]
    require(
        saved["arm"] == arm
        and report["method"] == method
        and report["seed"] == seed
        and saved["start"] == policies[parent] == start.config()
        and saved["full_history"] is start.full_history
        and d.Policy(saved["behavior"], start.full_history).config() == policies[arm],
        "Training lineage changed",
    )

    initial, _, demo = start.behavior.partition(opt.DEMO)
    snippets = (
        opt._snippets(train, seed, min(1300, opt.LIMIT - len(opt.DEMO) - len(initial)))
        if mipro
        else []
    )
    by_id = {case["id"]: case for case in train}
    receipts = [(None, None)] * report["proposals"]
    if db is not None:
        require(
            lab.read(root / f"{arm}.json") == saved, "Private and public search differ"
        )
        audit = replay.verify(_Snapshot(db), root, arm)
        require(audit == lab.read(d.DATA / "audit.json")[arm], "Replay audit changed")
        receipts = [
            (rowid, cid.rsplit("-", 1)[0])
            for rowid, cid in db.execute(
                "SELECT rowid,case_id FROM experiments WHERE model=? ORDER BY rowid",
                (f"lab-dlgWrite-{arm}",),
            )
        ]
    previous_by_hash = {opt._hash(initial): initial}
    sources = {initial: None}
    proposals = []
    for i, (spec, (rowid, key)) in enumerate(
        zip(report["proposed"], receipts, strict=True)
    ):
        require(spec["parent"] in previous_by_hash, "Unknown writer parent")
        previous = previous_by_hash[spec["parent"]]
        user = None
        if mipro:
            require(
                spec["strategy"] == opt.TIPS[i] and previous == initial,
                "Wrong search direction",
            )
            contexts = [
                {
                    "strategy": opt.TIPS[i],
                    "training_excerpt": json.loads(snippets[i % len(snippets)]),
                }
            ]
            user = _prompt(previous, contexts, key)
        elif db is not None:
            user = _prompt(previous, _feedback(db, arm, rowid, by_id, demo), key)
        instruction = spec["instruction"]
        previous_by_hash[opt._hash(instruction)] = instruction
        normalized = replay._mipro_instruction(instruction) if mipro else instruction
        require(normalized not in sources, "Ambiguous instruction provenance")
        sources[normalized] = i
        proposals.append(
            {
                "previous": previous,
                "strategy": spec["strategy"],
                "instruction": instruction,
                "valid": spec["valid"],
                "user": user,
                "sha256": key,
                "verified": key is not None,
                "blocks": [],
            }
        )

    validation = []
    for i, v in enumerate(report["validation"]):
        require(
            set(v)
            == {
                "text",
                "sha256",
                "instruction_changed",
                "example_changed",
                "examples",
                "score",
                "passed",
                "critical",
            }
            and isinstance(v["text"], str)
            and 0 <= v["score"] <= 1
            and min(v["passed"], v["critical"]) >= 0
            and v["passed"] + v["critical"] <= d.SPLITS["tune"],
            "Invalid validation record",
        )
        text = v["text"]
        instruction, _, example = text.partition(opt.DEMO)
        require(
            v["sha256"] == opt._hash(text)
            and instruction in sources
            and example in [demo, *snippets]
            and v["example_changed"] is (example != demo)
            and v["instruction_changed"] is (instruction != initial)
            and v["examples"] == int(bool(example)),
            "Validation text or provenance changed",
        )
        source = sources[instruction]
        if source is not None:
            proposals[source]["blocks"].append(i)
        validation.append(
            {
                **v,
                "proposal": source,
                "example_source": snippets.index(example)
                if example in snippets
                else None,
            }
        )
    best = report["best"]
    require(
        validation[0]["text"] == start.behavior
        and best == max(range(len(validation)), key=lambda i: validation[i]["score"])
        and validation[best]["text"] == saved["behavior"]
        and report["tune_visits"] == len(validation) * d.SPLITS["tune"]
        and report["visits"] == report["tune_visits"] + report["train_visits"],
        "Wrong selected validation block",
    )
    return {
        "parent": parent,
        "method": "MIPROv2" if mipro else "GEPA",
        "config": _settings(mipro),
        **{
            k: report[k]
            for k in (
                "seed",
                "visits",
                "train_visits",
                "tune_visits",
                "best",
                "instruction_changed",
                "example_changed",
                "distinct_validated",
            )
        },
        "validation": validation,
        "proposals": proposals,
    }


def export(root=None):
    """Build a JSON-safe private or public view. Never downgrade a failed replay."""
    if root is None:
        connection = nullcontext(None)
    else:
        root = Path(root)
        uri = (root / "ledger.sqlite").resolve(strict=True).as_uri() + "?mode=ro"
        connection = closing(sqlite3.connect(uri, uri=True))
    policies = lab.read(d.DATA / "policies.json")
    train = d.load("train")
    require(
        lab.digest(train) == lab.read(d.DATA / "contract.json")["data"]["train"],
        "Training data changed",
    )
    with connection as db:
        if db is not None:
            db.execute("BEGIN")
        result = {
            "system": opt.SYSTEM,
            "demo_marker": opt.DEMO,
            "verified": db is not None,
            "notice": (
                "Reconstructed writer messages match their recorded request hashes."
                if db is not None
                else "MIPROv2 writer inputs are reconstructed from the public training examples. GEPA feedback requires the private ledger. Request hashes were not checked."
            ),
            "arms": {arm: _arm(arm, train, policies, db, root) for arm in run.SETTINGS},
        }
        screen._screen(opt._json(result))
        return result
