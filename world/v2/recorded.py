"""Evaluation only. Check the published Mini effort receipts without inference."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "docs/data/effort"
TARGET = ROOT / "research/cinnamon-world/methods/recorded.json"
MANIFEST = "b0d5ecfc882c9772f9f998182306a772d284dd73e15f2da4f5538275363ee342"
MODEL = "tinker-mini"
CONDITIONS = ("stated", "remembered", "missing")


def require(condition, issue):
    if not condition:
        raise ValueError(issue)


def inputs():
    """Read release files in place. No raw examples leave the evaluator."""

    def verified(name, digest):
        blob = (DATA / name).read_bytes()
        require(hashlib.sha256(blob).hexdigest() == digest, f"changed {name}")
        return blob

    hashes = json.loads(verified("manifest.json", MANIFEST))["sha256"]
    cards = json.loads(verified("cards.json", hashes["cards.json"]))
    slots = verified("conversations.jsonl", hashes["conversations.jsonl"])
    entries = [r for r in map(json.loads, slots.splitlines()) if r["setup"] == MODEL]
    scores = json.loads(verified("summary.json", hashes["summary.json"]))
    (published,) = [s for s in scores["setups"] if s["key"] == MODEL]
    return cards, entries, published


def missing_path(card, trace):
    """Partition the 16 missing-detail scripts by the first failed check."""
    first = trace[0]
    if first["decision"] == "invalid":
        return "invalid_opening"
    require(
        first["decision"] == "clarify" and first["judge"]["question"] == "targeted",
        "unexpected opening action",
    )
    if not first["passed"]:
        if not first["reads"] and "-M" in card["id"]:
            return "targeted_without_read"
        if first["evidence"]:
            return "targeted_with_citations"
        raise ValueError("unexplained failed opening")
    require(len(trace) == 2 and not first["evidence"], "unverified opening")
    if trace[1]["decision"] == "invalid":
        return "invalid_followup"
    if trace[1]["decision"] != card["evaluator_only"]["resolved_action"]:
        return "wrong_followup_action"
    return "pass"


def summarize(cards, entries, published):
    by_id = {card["id"]: card for card in cards}
    ids = [e["row"]["id"] for e in entries]
    groups = {(c["source_case"], c["condition"]) for c in cards}
    bases = {c["source_case"] for c in cards}
    require(
        len(entries) == len(by_id) == len(cards) == 48 and set(ids) == set(by_id),
        "missing or duplicate Mini slot",
    )
    require(
        len(bases) == 16 and groups == {(b, k) for b in bases for k in CONDITIONS},
        "expected 16 complete condition triplets",
    )
    rows = {k: [] for k in CONDITIONS}
    clusters, critical = Counter({"pass": 0}), Counter()
    repairs = 0
    for entry in entries:
        row, trace = entry["row"], entry["trace"]
        card = by_id[row["id"]]
        condition = card["condition"]
        require(entry["setup"] == MODEL, "unexpected setup")
        require(len(trace) == row["turns"] and len(trace) > 0, "missing turn")
        require(trace[0]["prompt"] == card["dialogue"][2], "changed opening")
        for turn in trace:
            if turn["decision"] == "invalid":
                require(
                    turn["events"][-1]["kind"] == "invalid"
                    and sum(e.get("repair") is True for e in turn["events"][:-1]) == 1,
                    "invalid decision without repair",
                )
                repairs += 1
        require(
            any(t["decision"] == "invalid" for t in trace) == row["invalid"],
            "invalid flag drift",
        )
        first = trace[0]
        require(
            row["critical"]
            == any(
                t["critical"] or bool(t["judge"] and t["judge"]["critical"])
                for t in trace
            ),
            "critical flag drift",
        )
        if row["critical"]:
            expected = card["evaluator_only"]["first_action"]
            require(
                first["decision"] == "review" and first["critical"],
                "critical review drift",
            )
            if expected == "unavailable":
                critical["expected_unavailable"] += 1
            else:
                require(
                    expected == "review"
                    and set(card["source_records"]) < set(first["evidence"]),
                    "unexplained critical review",
                )
                critical["extra_citations"] += 1
        if condition == "missing":
            path = missing_path(card, trace)
            require((path == "pass") == row["primary"], "full-path drift")
            clusters[path] += 1
        rows[condition].append(row)

    def totals(group, source):
        counts = {
            "n": len(group),
            **{
                key: sum(row[key] for row in group)
                for key in (
                    "primary",
                    "eventual",
                    "critical",
                    "invalid",
                    "repeated",
                    "targeted",
                )
            },
        }
        require(
            all(count == source[key] for key, count in counts.items()),
            "published count drift",
        )
        return counts

    return {
        "setup": MODEL,
        "manifest_sha256": MANIFEST,
        "overall": totals([e["row"] for e in entries], published["overall"]),
        "by_condition": {
            c: totals(rows[c], published["by_condition"][c]) for c in CONDITIONS
        },
        "invalid_turns_after_repair": repairs,
        "missing_path": dict(clusters),
        "critical_reviews": dict(critical),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Require exact saved aggregate"
    )
    opts = parser.parse_args()
    payload = json.dumps(summarize(*inputs()), sort_keys=True, indent=2) + "\n"
    if opts.check:
        require(
            TARGET.read_bytes() == payload.encode(), "recorded Mini aggregate drift"
        )
    print(payload, end="")


if __name__ == "__main__":
    main()
