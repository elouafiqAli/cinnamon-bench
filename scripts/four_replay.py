"""Verify a completed episode offline, including actual wire request digests and tool order."""

from scripts import four_run as run
from scripts.four_analyze import observation, usage
from scripts.four_routes import ROUTES, build, digest


def replay(root, model, extra, case, repeat, entries):
    label, trace, grade = observation(root, model, extra, case, repeat)
    folder = root / model / "calls" / label
    records = sorted(folder.glob("*.json"))
    if not entries or len(records) != len(entries):
        raise ValueError("Call count changed")
    pending = iter(zip(records, entries, strict=True))

    def replay_call(messages, tools):
        rec, entry = next(pending)
        saved = run.read(rec)
        if saved["input"] != digest([model, messages, tools]):
            raise ValueError("Context differs from checkpoint")
        body, _ = build(ROUTES[model], messages, tools)
        if digest(body) != entry["digest"] or entry["run"] != label or entry["writer"]:
            raise ValueError("Changed wire input")
        return saved["output"]

    actual = run.play(case, extra, replay_call)
    if list(pending):
        raise ValueError("Unused checkpoints")
    for t, orig in zip(actual["turns"], trace["turns"], strict=True):
        t["latency_ms"] = orig["latency_ms"]
    if actual != trace or run.scoring.grade(case, actual) != grade:
        raise ValueError("Reconstructed episode differs")
    return len(entries)


def verify(root, model, panels):
    logs, _ = usage(root, model)
    episodes = 0
    calls = 0
    for split, repeats, arms in panels:
        for case in run.cases.load(split):
            for text in arms.values():
                for r in range(1, repeats + 1):
                    label = run.key(text, case, r)
                    calls += replay(root, model, text, case, r, logs[label])
                    episodes += 1
    return {"episodes": episodes, "calls": calls}


def audit(root, model, *, fresh):
    """Replay each scored dialogue against the recorded request and trace."""
    policies = {"": ""}
    for text in run.methods(root, model).values():
        policies[text] = text
    for method in ("gepa", "mipro"):
        result = run.read(root / model / f"{method}.json")
        for row in result["candidates"]:
            policies[row["behavior"]] = row["behavior"]
    logs, _ = usage(root, model)
    verified = 0
    used = set()
    for split in run.cases.SPLITS:
        if split == "fresh" and not fresh:
            continue
        for c in run.cases.load(split):
            for text in policies:
                for rep in range(1, 3):
                    label = run.key(text, c, rep)
                    if label in logs:
                        verified += replay(root, model, text, c, rep, logs[label])
                        used.add(label)
    absent = {
        k
        for k in logs
        if k.startswith(
            ("train-", "tune-", "select-", "fresh-")
            if fresh
            else ("train-", "tune-", "select-")
        )
    } - used
    if absent:
        raise ValueError("Unrecognized policy or case")
    return {"episodes": len(used), "calls": verified}


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps({m: audit(args.root, m, fresh=args.fresh) for m in ROUTES}, indent=2)
    )
