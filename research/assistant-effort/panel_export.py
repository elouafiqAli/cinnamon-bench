"""Build a screened, reproducible release from a closed private ledger, offline."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from analysis import FLAGS
from calibrate import controls
from followup_check import challenges
from judge import assess
from panel_analysis import summarize
from panel_audit import historical, repeats, shortlist
from panel_meter import Ledger, serialized
from panel_public import USAGE, project
from panel_queue import walk
from panel_run import CARDS, interrupted, schedule
from panel_verify import _ledger, agreement, verify
from trial import packet, policy, save


def conversations(m, entries):
    totals = defaultdict(int)
    for row in entries:
        if row["name"].startswith("agent."):
            _, s, c, *_ = row["name"].split(".")
            totals[s, c] += round(row["usd"] * 1e9)
    held = interrupted(m)
    yield from historical()
    for s, c in schedule():
        kind, item = walk(m.root, s, c)
        record = {"setup": s}
        if kind == "done":
            turns, flags = item
        elif kind in ("waiting", "next") and (s, c, len(item[2]) + 1) in held:
            turns = item[2]
            flags = (
                policy(CARDS[c], turns)[0]
                if turns
                else dict.fromkeys(FLAGS, False) | {"turns": 0}
            )
            flags["invalid"] = True
            record["reason"] = "service interruption"
        else:
            raise ValueError(f"Unfinished {s} {c} {kind}")
        row = {
            "id": c,
            **flags,
            "ms": sum(t["latency_ms"] for t in turns),
            "usd": totals[s, c] / 1e9,
        }
        yield {**record, "trace": turns, "row": row}


class Recorded:
    """Only return cached Neon responses. Missing inputs must never make a call."""

    def __init__(self, m):
        with m.lock() as db:
            self.cache = {
                r["name"].split(".attempt")[0]: json.loads(r["verdict"])
                for r in db.execute(
                    "SELECT name,verdict FROM usage WHERE status='settled' AND setup='neon'"
                )
            }

    def call(self, name, key, body):
        return self.cache[name]


def check_label(cache, name, p, expected):
    # The public data can reproduce the *request*, not Neon’s response.
    # Compare it with the private transport receipt before publishing.
    try:
        actual = assess(cache, name, p)
    except (KeyError, TypeError, AttributeError, ValueError):
        actual = None
    if actual != expected:
        raise ValueError("Neon label differs from receipt")


def audit(m, rows, review):
    cache = Recorded(m)
    checks = {}
    for i, (p, _) in enumerate(controls() + list(challenges())):
        name = f"control-{i:02}"
        if name not in cache.cache:
            name += ".check"
        checks[name] = assess(cache, name, p)
    for entry in rows:
        card = CARDS[entry["row"]["id"]]
        history = []
        shown = False
        trace = entry["trace"]
        for i, t in enumerate(trace, 1):
            if entry["setup"] != "haiku-v3" and t["answer"].strip():
                data = packet(card, history, t, shown)
                check_label(cache, t["judge_id"], data, t["judge"])
            history.append((t["prompt"], t["answer"]))
            _, _, shown = policy(card, trace[:i])
    choices = shortlist(rows)
    again = {}
    for code in dict(repeats(choices)):
        again["repeat." + code] = json.loads(
            (m.root / "repeats" / (code + ".json")).read_bytes()
        )
    for code, p in repeats(choices):
        name = "repeat." + code
        check_label(cache, name, p, again[name])
    return {
        "controls": checks,
        "repeats": again,
        "blind": review,
        "agreement": agreement(choices, review),
    }


def export(m, target, review):
    entries = m.entries()
    if any(r["status"] == "pending" for r in entries):
        raise ValueError("Still in flight")
    rows = list(conversations(m, entries))
    if any(set(r) != USAGE for r in entries):
        raise ValueError("Unexpected usage field")
    checks = audit(m, rows, review)
    for entry in rows:
        card = CARDS[entry["row"]["id"]]
        entry["trace"] = [project(card, t, redact=True) for t in entry["trace"]]
    report = summarize(rows)
    report["costs"] = _ledger(entries)[1]
    target.mkdir(parents=True, exist_ok=False)
    save(target / "cards.json", list(CARDS.values()))
    save(target / "audit.json", checks)
    save(target / "summary.json", report)
    for name, records in [("conversations", rows), ("usage", entries)]:
        (target / f"{name}.jsonl").write_bytes(
            b"".join(serialized(r) + b"\n" for r in records)
        )
    save(
        target / "manifest.json",
        {
            "study": "assistant-effort",
            "version": "0.11.0",
            "sha256": {
                f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                for f in sorted(target.iterdir())
            },
        },
    )
    return verify(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("reviews", nargs="+", type=Path)
    args = parser.parse_args()
    review = {}
    for file in args.reviews:
        part = json.loads(file.read_bytes())
        if set(part) & review.keys():
            raise ValueError("Duplicate review code")
        review.update(part)
    print(export(Ledger(args.root), args.target, review))
