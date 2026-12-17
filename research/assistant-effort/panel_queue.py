"""Grade each masked reply once. The customer follows the pilot's rules."""

import argparse
import hashlib
import json
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from judge import assess
from panel_meter import Ledger, Stop, serialized
from panel_run import CARDS, interrupted, play, safe, schedule
from trial import packet, policy, save


def digest(p):
    return hashlib.sha256(serialized(p)).hexdigest()


def walk(root, setup, cid):
    """Rebuild a slot from durable turn and verdict receipts. Never pay to replay."""
    card = CARDS[cid]
    turns = []
    history = []
    revealed = False
    prompt = card["dialogue"][2]
    for n in range(1, 5):
        slot = f"{setup}.{cid}.{n}"
        path = root / "turn" / (slot + ".json")
        if not path.exists():
            return "next" if turns else "waiting", (setup, cid, turns, prompt, revealed)
        t = json.loads(path.read_bytes())
        if t["prompt"] != prompt or not safe(t):
            raise Stop("turn drift")
        t["judge"] = t["judge_id"] = None
        if t["answer"].strip():
            p = packet(card, history, t, revealed)
            code = digest(p)
            label = root / "labels" / (code + ".json")
            if not label.exists():
                return "grade", (code, p)
            t["judge"] = json.loads(label.read_bytes())
            t["judge_id"] = "judge." + code
        turns.append(t)
        history.append((prompt, t["answer"]))
        flags, prompt, revealed = policy(card, turns)
        if prompt is None:
            return "done", (turns, flags)
    raise Stop("turn cap")


def queue(m, pairs):
    counts = {}
    jobs = {}
    next_turns = []
    held = interrupted(m)
    for pair in pairs:
        kind, item = walk(m.root, *pair)
        if kind in ("waiting", "next") and (*pair, len(item[2]) + 1) in held:
            kind = "interrupted"
        counts[kind] = counts.get(kind, 0) + 1
        if kind == "grade":
            jobs[item[0]] = item[1]
        if kind == "next":
            next_turns.append(item)
    return jobs, next_turns, counts


def grade(m, code, p, repeat=False):
    name = ("repeat." if repeat else "judge.") + code
    target = m.root / ("repeats" if repeat else "labels") / (code + ".json")
    if target.exists():
        return "existing"
    try:
        j = assess(m, name, p)
    except (KeyError, TypeError, AttributeError, ValueError):
        j = None
    except Stop as e:
        if not str(e).startswith("reserved-"):
            raise
        j = None
    save(target, j)
    if j and j["critical"]:
        print("critical", name, flush=True)
    return "graded" if j else "missing"


def run(m, phase, workers, limit):
    if (m.root / "controls.ok").read_text() != "18":
        raise Stop("controls")
    jobs, follow, counts = queue(m, schedule())
    print(counts, "unique", len(jobs), m.stats(), flush=True)
    if phase == "status":
        return
    with ThreadPoolExecutor(workers) as pool:
        if phase == "grade":
            pending = {
                e["name"].split(".")[1]
                for e in m.entries("judge.")
                if e["status"] == "pending"
            }
            deck = [key for key in jobs if key not in pending]
            random.Random(1906).shuffle(deck)
            tasks = [pool.submit(grade, m, key, jobs[key]) for key in deck[:limit]]
        else:
            tasks = [pool.submit(play, m, *args) for args in follow[:limit]]
        errors = 0
        for i, f in enumerate(as_completed(tasks), 1):
            try:
                status = f.result()
                if status == "missing":
                    errors += 1
                    print("missing", i, flush=True)
            except Exception as exc:  # noqa: BLE001 -- stop the batch without exposing response data
                errors += 1
                print(
                    "paused",
                    i,
                    str(exc) if isinstance(exc, Stop) else type(exc).__name__,
                    flush=True,
                )
                if errors >= 3 or str(exc) == "budget":
                    for t in tasks:
                        t.cancel()
                    raise Stop("review batch") from None
            if i % 25 == 0:
                print("completed", i, m.stats(), flush=True)
    print("finished", len(tasks), errors, m.stats(), flush=True)
    if errors:
        raise Stop("review unsuccessful calls before continuing")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("phase", choices=("status", "grade", "follow"))
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--limit", type=int, default=36)
    args = parser.parse_args()
    run(Ledger(args.root), args.phase, args.workers, args.limit)
