"""Verify a completed episode offline, including actual wire request digests and tool order."""

from scripts import four_run as run
from scripts.four_analyze import absent, observation, usage
from scripts.four_routes import ROUTES, build, digest


def verified(root, model, extra, case, repeat, entries):
    """Rebuild a scored episode from saved calls before reporting its grade."""
    if not entries:
        raise ValueError("Missing dispatch receipts")
    label, trace, grade = observation(root, model, extra, case, repeat)
    folder = root / model / "calls" / label
    records = sorted(folder.glob("*.json"))
    if [p.name for p in records] != [f"{i + 1:02}.json" for i in range(len(entries))]:
        raise ValueError("Call sequence changed")
    elapsed = 0
    pending = iter(zip(records, entries, strict=True))

    def replay_call(messages, tools):
        nonlocal elapsed
        try:
            rec, entry = next(pending)
        except StopIteration:
            raise ValueError("Missing checkpoint") from None
        saved = run.read(rec)
        elapsed += saved["ms"]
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
    return actual, grade, elapsed


def replay(root, model, extra, case, repeat, entries):
    verified(root, model, extra, case, repeat, entries)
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
    run.gate(root, "pilot")
    logs, _ = usage(root, model)
    train = {"", run.gate(root, "parents")[model]}
    tune = train - {""}
    for method in ("gepa", "mipro"):
        result = run.read(root / model / f"{method}.json")
        tune.update(row["behavior"] for row in result["candidates"])
    # Build the required grid from the protocol, never from successful receipts.
    plan = {}

    def include(split, policies, repeats, skip=()):
        for case in run.cases.load(split):
            for text in policies:
                for rep in range(1, repeats + 1):
                    if (case["id"], rep) not in skip:
                        plan[run.key(text, case, rep)] = text, case, rep

    include("train", train, 1)
    include("tune", tune, 1)
    include("select", run.eligible(root, model).values(), 2)
    if fresh:
        arms = run.finalists(root, model)
        missing = absent(root, model, arms)
        skip = {(row["case"], row["repeat"]) for row in missing}
        include("fresh", arms.values(), 2, skip)

    # Optimizers may additionally visit a subset of training cases on a child.
    # Match any such episode to a complete log, and reject orphan receipts.
    for case in run.cases.load("train"):
        for text in tune - train:
            label = run.key(text, case, 1)
            if (root / model / "episodes" / (label + ".json")).is_file():
                plan[label] = text, case, 1
    prefixes = ("train-", "tune-", "select-") + (("fresh-",) if fresh else ())
    observed = {label for label in logs if label.startswith(prefixes)}
    if set(plan) != observed:
        raise ValueError("Missing or unexpected episode receipts")
    calls = sum(
        replay(root, model, text, case, rep, logs[label])
        for label, (text, case, rep) in plan.items()
    )
    return {"episodes": len(plan), "calls": calls}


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
