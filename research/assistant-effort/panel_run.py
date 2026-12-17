"""Admit live services on one example before releasing the shuffled scripts."""

import argparse
import json
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

from scripts.extend_city import UNSAFE

from calibrate import controls, verdict
from followup_check import challenges
from judge import assess
from panel_host import run_setup
from panel_meter import PRICE, Ledger, Stop
from trial import save


def control(m):
    def one(item):
        i, (p, e) = item
        name = f"control-{i:02}"
        if any(x["status"] == "reserved" for x in m.entries(name)):
            name += ".check"
        j = assess(m, name, p)
        good = verdict(j) == e and (
            j["label"] != "useful" or (j["context"] and j["clear"])
        )
        print(i, good, m.stats(), flush=True)
        return good

    with ThreadPoolExecutor(5) as pool:
        checks = list(pool.map(one, enumerate(controls() + list(challenges()))))
    if not all(checks):
        raise RuntimeError("Control gate")
    (m.root / "controls.ok").write_text("18")


CARDS = {
    c["id"]: c
    for c in map(
        json.loads, Path(__file__).with_name("cards.jsonl").read_text().splitlines()
    )
}
SETUPS = [k for k in PRICE if k != "haiku-v3"]
FIRST = "CHI-M13-remembered"
SECOND = "PHL-L5B-missing"


def schedule():
    rng = random.Random(113077)
    ids = sorted(set(CARDS) - {FIRST, SECOND})
    rng.shuffle(ids)
    pairs = []
    for cid in [FIRST, SECOND, *ids]:
        keys = SETUPS.copy()
        rng.shuffle(keys)
        pairs.extend((s, cid) for s in keys)
    return pairs


def safe(t):
    return len(t["answer"]) <= 3500 and not UNSAFE.search(t["answer"])


def play(m, setup, cid, turns, prompt, seen):
    name = f"{setup}.{cid}.{len(turns) + 1}"
    file = m.root / "turn" / f"{name}.json"
    if file.exists():
        t = json.loads(file.read_bytes())
        if t["prompt"] != prompt:
            raise Stop("follow-up drift")
        return t
    requests = []

    def call(body):
        label = f"agent.{name}.{len(requests) + 1}"
        requests.append(label)
        return m.call(label, setup, body)

    history = [(t["prompt"], t["answer"]) for t in turns]
    t = run_setup(CARDS[cid], setup, call, history, seen, prompt=prompt)
    t["requests"] = requests
    if not safe(t):
        raise Stop("screen")
    save(file, t)
    return t


def opening(m, setup, cid):
    return play(m, setup, cid, [], CARDS[cid]["dialogue"][2], False)


def interrupted(m):
    attempts = {r["name"].split(".attempt")[0]: r for r in m.entries("agent.")}
    return {
        (parts[1], parts[2], int(parts[3]))
        for r in attempts.values()
        if r["status"] != "settled"
        and (r["status"] != "http429" or r["name"].endswith(".attempt3"))
        for parts in [r["name"].split(".")]
    }


def collect(m, pairs, workers):
    # An interrupted attempt remains in the denominator. A reviewed route
    # can resume the other scripts without reissuing any uncertain request.
    blocked = interrupted(m)
    paused = set()
    lock = Lock()

    def run(pair):
        key, cid = pair
        if (key, cid, 1) in blocked:
            return "interrupted"
        if key in paused:
            return "paused"
        try:
            t = opening(m, key, cid)
            return t["decision"]
        except Exception as error:  # noqa: BLE001 -- isolate the route and redact provider errors
            with lock:
                paused.add(key)
                print(
                    "pause",
                    key,
                    cid,
                    str(error) if type(error) == Stop else type(error).__name__,
                    flush=True,
                )
            return "error"

    results = Counter()
    with ThreadPoolExecutor(workers) as pool:
        for i, status in enumerate(pool.map(run, pairs), 1):
            results[status] += 1
            if i % 54 == 0:
                print(i, results, m.stats(), flush=True)
    print(results, m.stats(), flush=True)
    if results["error"]:
        raise Stop("inspect paused routes before continuing")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=["controls", "canary", "openings"])
    p.add_argument("root", type=Path)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--to", type=int, default=2)
    args = p.parse_args()
    m = Ledger(args.root)
    for sub in ["turn", "labels"]:
        (args.root / sub).mkdir(exist_ok=True)
    if args.phase == "controls":
        control(m)
        return
    if args.phase == "canary":
        collect(m, schedule()[:18], args.workers)
        return
    if not (m.root / "controls.ok").exists():
        raise Stop("controls")
    allowed = set((m.root / "admitted.txt").read_text().split())
    if (
        not allowed
        or not allowed <= set(SETUPS)
        or any(
            not (m.root / "turn" / f"{key}.{FIRST}.1.json").exists() for key in allowed
        )
    ):
        raise Stop("admission without canary")
    pairs = [p for p in schedule()[: args.to * len(SETUPS)] if p[0] in allowed]
    collect(m, pairs, args.workers)


if __name__ == "__main__":
    main()
