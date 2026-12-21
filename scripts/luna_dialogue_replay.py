"""Replay dialogue optimizer receipts offline without importing or running DSPy."""

import inspect
import json
import re
from collections import Counter, deque
from itertools import permutations

from scripts import luna_dialogue as d
from scripts import luna_dialogue_run as run
from scripts import luna_dialogue_search as opt
from scripts import luna_lab as lab

require = d.require


def _writer_key(previous, context):
    read = d.agent._tools({"search", "availability", "trip", "my_reservations"})[0]
    user = opt._json(
        {
            "contract": d.CONTRACT,
            "tools": [read, d.live.CHECK, *d.experiment.TERMINALS],
            "previous": previous,
            **context,
        }
    )
    return lab.digest(
        [{"role": "system", "content": opt.SYSTEM}, {"role": "user", "content": user}]
    )


def _reflection(cases, outcomes, demo):
    # SQLite records worker admission order. GEPA restores sampler order
    # before sorting by severity. Only a tie can leave two valid orderings.
    batch = [
        {
            "turns": [
                {"request": t["prompt"], "sources": opt._visible(t)}
                for t in cases[k]["turns"]
            ],
            "outcome": {
                field: g[field] for field in ("units", "passed", "critical", "feedback")
            },
        }
        for k, g in outcomes
    ]
    for order in permutations(batch):
        yield {
            "fixed_example": demo,
            "training_feedback": sorted(
                order,
                key=lambda x: (not x["outcome"]["critical"], x["outcome"]["units"]),
            ),
        }


def _mipro_instruction(text):
    # GroundedProposer in DSPy 3.5.1 applies strip_prefix twice before
    # installing the proposed instruction in a Signature.
    for _ in range(2):
        text = re.sub(r"^[*\s]*(([\w'\-]+\s+){0,4}[\w'\-]+):\s*", "", text).strip('"')
    return inspect.cleandoc(text)


def verify(study, root, arm):
    """Validate an isolated search, including repeats, writer inputs and winner."""
    method, parent, seed = run.SETTINGS[arm]
    start = run.revision() if parent == "R" else d.BASE[parent]
    saved = lab.read(root / f"{arm}.json")
    report = saved["report"]
    require(
        saved["arm"] == arm
        and saved["start"] == start.config()
        and saved["full_history"] is start.full_history
        and report["method"] == method
        and report["seed"] == seed
        and report["start"] == 0,
        "Wrong optimizer parent or seed",
    )
    train, tune = d.load("train"), d.load("tune")
    training, validation = ({c["id"]: c for c in split} for split in (train, tune))
    require(
        len(training) == len(validation) == 6
        and training.keys().isdisjoint(validation)
        and {c["group"] for c in train}.isdisjoint(c["group"] for c in tune),
        "Split overlap",
    )
    with study.db() as db:
        rows = deque(
            db.execute(
                "SELECT model,phase,case_id,trace FROM experiments WHERE model IN (?,?) ORDER BY rowid",
                (f"lab-dlgTrain-{arm}", f"lab-dlgWrite-{arm}"),
            )
        )
    repeats = Counter()
    reflected = set()

    def take(phase):
        require(rows, "Incomplete search")
        m, p, cid, raw = rows.popleft()
        require(
            p == phase and m == f"lab-{phase}-{arm}" and raw is not None,
            "Unexpected search record",
        )
        prefix, n = cid.rsplit("-", 1)
        repeats[prefix] += 1
        require(n == str(repeats[prefix]), "Wrong visit ordinal")
        return prefix, json.loads(raw, object_pairs_hook=lab.cases.unique_fields)

    def batch(cases, n, text):
        require(0 < len(text) <= opt.LIMIT, "Invalid candidate size")
        config = d.Policy(text, start.full_history).config()
        results = []
        for _ in range(n):
            cid, trace = take("dlgTrain")
            key, digest = cid.rsplit("-", 1)
            require(
                key in cases and lab.digest([cases[key], config]) == digest,
                "Wrong case or behavior",
            )
            results.append((key, d.grade(cases[key], trace)))
        return results

    initial, marker, demo = start.behavior.partition(opt.DEMO)
    suffix = marker + demo
    snippets = (
        opt._snippets(train, seed, min(1300, opt.LIMIT - len(opt.DEMO) - len(initial)))
        if method == "M"
        else []
    )
    reserve = max((len(opt.DEMO + x) for x in [*snippets, demo] if x), default=0)

    def rewrite(previous, contexts, spec):
        key, trace = take("dlgWrite")
        require(
            any(key == _writer_key(previous, c) for c in contexts),
            "Wrong proposal input",
        )
        text = inspect.cleandoc(trace["text"].strip())
        valid = bool(text) and opt.DEMO not in text and len(text) + reserve <= opt.LIMIT
        result = text if valid else previous
        require(
            spec
            == {
                "parent": opt._hash(previous),
                "instruction": result,
                "valid": valid,
                "strategy": contexts[0].get("strategy", "reflection"),
            },
            "Proposal drift",
        )
        return result

    blocks = []

    def validate(text):
        outcomes = batch(validation, len(validation), text)
        require(
            {key for key, _ in outcomes} == set(validation), "Repeated validation case"
        )
        instruction, _, example = text.partition(opt.DEMO)
        block = {
            "text": text,
            "sha256": opt._hash(text),
            "instruction_changed": instruction != initial,
            "example_changed": example != demo,
            "examples": int(bool(example)),
            "score": sum(g["units"] for _, g in outcomes) / (100 * len(outcomes)),
            "passed": sum(g["passed"] for _, g in outcomes),
            "critical": sum(g["critical"] for _, g in outcomes),
        }
        blocks.append(block)

    proposals = report["proposed"]
    if method == "M":
        instructions = {initial}
        for i, (tip, spec) in enumerate(zip(opt.TIPS, proposals, strict=True)):
            context = {
                "strategy": tip,
                "training_excerpt": json.loads(snippets[i % len(snippets)]),
            }
            instructions.add(_mipro_instruction(rewrite(initial, [context], spec)))
        require(len(report["validation"]) == opt.TRIALS + 1, "Wrong MIPROv2 budget")
        for trial in report["validation"]:
            instruction, _, example = trial["text"].partition(opt.DEMO)
            require(
                instruction in instructions and example in [*snippets, demo, ""],
                "Unproposed candidate",
            )
            validate(trial["text"])
        train_visits = 0
    else:
        accepted = {opt._hash(initial): initial}
        validate(start.behavior)
        train_visits = 0

        def energy(pairs):
            return sum(g["units"] for _, g in pairs)

        for spec in proposals:
            require(
                train_visits + len(blocks) * len(validation) < opt.TARGET,
                "GEPA over budget",
            )
            require(spec["parent"] in accepted, "Unvalidated GEPA parent")
            previous = accepted[spec["parent"]]
            left = batch(training, opt.BATCH, previous + suffix)
            reflected.update(k for k, _ in left)
            candidate = rewrite(previous, list(_reflection(training, left, demo)), spec)
            rendered = candidate + suffix
            right = batch(training, opt.BATCH, rendered)
            require(
                Counter(k for k, _ in left) == Counter(k for k, _ in right),
                "Different reflection cases",
            )
            train_visits += 2 * opt.BATCH
            if energy(right) >= energy(left):
                validate(rendered)
                accepted[opt._hash(candidate)] = candidate
        require(
            train_visits + len(blocks) * len(validation) >= opt.TARGET,
            "GEPA stopped early",
        )
    require(
        not rows
        and report["validation"] == blocks
        and blocks[0]["text"] == start.behavior,
        "Unmatched records or validation drift",
    )
    best = max(range(len(blocks)), key=lambda i: blocks[i]["score"])
    winner = blocks[best]
    summary = {
        "best": best,
        "proposals": len(proposals),
        "train_visits": train_visits,
        "tune_visits": len(validation) * len(blocks),
        "reflection_cases": len(reflected),
        "distinct_validated": len({x["sha256"] for x in blocks}),
        **{
            k: winner[k] for k in ("examples", "instruction_changed", "example_changed")
        },
    }
    summary["visits"] = train_visits + summary["tune_visits"]
    require(
        saved["behavior"] == winner["text"]
        and all(report[k] == v for k, v in summary.items()),
        "Wrong winner or search totals",
    )
    return {
        **summary,
        "tune_cases": len(validation),
        "validation_blocks": len(blocks),
        "gain": winner["score"] - blocks[0]["score"],
    }
