"""Compare the public 0.4 Haiku and Muse Ember traces offline."""

import argparse
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "docs/data"
MODELS = ("haiku", "meta-ember")
OUTCOMES = (
    "passed",
    "no valid decision",
    "missing read",
    "action only",
    "evidence only",
    "action and evidence",
)


def panels():
    city = json.loads((DATA / "study.json").read_bytes())
    yield "City", city["cases"], city["results"]
    local = DATA / "local"
    yield (
        "Guided",
        json.loads((local / "cases.json").read_bytes()),
        json.loads((local / "results.json").read_bytes()),
    )


def read(call):
    arg = "category" if call["tool"] == "nearby" else "place_id"
    return f"{call['tool']}({call['args'][arg]})"


def inspect_turn(question, reply, counts):
    if "gold" in question:
        key = question["gold"]
        needed, reads = key["reads"], reply["reads"]
        seen = {r["id"] for name in reads for r in question["views"][name]}
    else:
        key = question["expected"]
        needed = list(map(read, question["required_reads"]))
        reads = list(map(read, reply["tools"]))
        seen = {rid for call in reply["tools"] for rid in call["result_ids"]}

    expected, cited = set(key["evidence"]), set(reply["evidence"])
    action = key["decision"]
    decision = reply["decision"]
    counts[f"expected {action} -> {decision}"] += 1
    counts["unseen citation"] += bool(cited - seen)
    counts["critical"] += reply["critical"]
    counts["expected unknown with citations"] += action == "unknown" and bool(cited)
    events = reply.get("events", reply.get("rounds"))
    counts["blocked read"] += any(e["kind"] == "forbidden_read" for e in events)
    if decision == "invalid":
        issue = "no valid decision"
    elif not set(needed) <= set(reads):
        issue = "missing read"
    elif decision != action:
        issue = "action only" if expected == cited else "action and evidence"
    elif expected != cited:
        issue = "evidence only"
        counts["evidence only (all needed + extras)"] += expected < cited
    else:
        issue = "passed"
    if reply["passed"] != (issue == "passed"):
        raise ValueError(f"Unexplained grade for {question['prompt']}")
    counts[issue] += 1
    return issue, key, needed, reads


def compare(name, cases, results, case_id):
    runs = {(r["model"], r["case_id"]): r for r in results}
    counts = {m: Counter() for m in MODELS}
    paired_cases, paired_turns = Counter(), Counter()
    for case in cases:
        cid = case["id"]
        pair = [runs[m, cid] for m in MODELS]
        paired_cases[tuple(r["passed"] for r in pair)] += 1
        turns = zip(case["turns"], *(r["turns"] for r in pair), strict=True)
        for i, (q, *replies) in enumerate(turns, 1):
            paired_turns[tuple(r["passed"] for r in replies)] += 1
            if case_id:
                print(f"\n{cid} turn {i}  {q['prompt']}")
            for model, reply in zip(MODELS, replies, strict=True):
                issue, key, needed, reads = inspect_turn(q, reply, counts[model])
                if case_id:
                    if model == MODELS[0]:
                        print("  Key", key["decision"], key["evidence"], needed)
                    if issue == "no valid decision":
                        events = reply.get("events", reply.get("rounds"))
                        issue = events[-1]["kind"]
                    print(
                        f"  {model} ({issue})",
                        reply["decision"],
                        reply["evidence"],
                        reads,
                    )
                    print("    AI reply", reply["answer"] or "[no public text]")
    if case_id:
        return
    print(f"\n{name:<38}", *(f"{m:>12}" for m in MODELS))
    details = sorted(set().union(*counts.values()).difference(OUTCOMES))
    for metric in [*OUTCOMES, *details]:
        print(f"{metric:<38}", *(f"{counts[m][metric]:12}" for m in MODELS))
    print("Passes                  both   haiku only   ember only   neither")
    order = [(True, True), (True, False), (False, True), (False, False)]
    for unit, pairs in [("Conversations", paired_cases), ("Turns", paired_turns)]:
        print(f"{unit:<15}", *(f"{pairs[k]:11}" for k in order))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", help="show the key and AI replies for one case")
    args = parser.parse_args()
    for name, cases, results in panels():
        if args.case:
            cases = [c for c in cases if c["id"] == args.case]
            if not cases:
                continue
        compare(name, cases, results, args.case)
        if args.case:
            return
    if args.case:
        parser.error(f"unknown case {args.case}")


if __name__ == "__main__":
    main()
