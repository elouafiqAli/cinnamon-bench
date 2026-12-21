"""Cross Luna actor and verifier effort independently on the 24 Bellwater cases."""

import argparse
import json
import os
import random
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from itertools import product
from pathlib import Path
from threading import Event
from typing import ClassVar

from cinnamon_bench import agent, cases, experiment
from scripts import beyond_port as port
from scripts import gepa_luna as g
from scripts import luna_effort as runner
from scripts import luna_effort_transport as wire
from scripts import run_experiment as meter

SEED = 87109
REPEATS = 3
ARMS = "VH"
EFFORTS = ("off", "low")
PHASE = "stages"
CAP = 5_000_000_000
VARIANTS = tuple(product(ARMS, EFFORTS, EFFORTS))


def name(arm, actor, checker):
    return f"luna-stages-{arm}-{actor}-{checker}"


def panel():
    return [
        json.loads(line, object_pairs_hook=cases.unique_fields)
        for line in (runner.DATA / "fresh.jsonl").read_bytes().splitlines()
    ]


def schedule():
    data = panel()
    for repeat in range(REPEATS):
        rng = random.Random(SEED + repeat)
        rng.shuffle(data)
        for case in data:
            for arm, actor, checker in rng.sample(VARIANTS, len(VARIANTS)):
                yield case, arm, actor, checker, repeat


def check():
    tasks = panel()
    if (
        [c["id"] for c in tasks] != [f"F{i:02}" for i in range(1, 25)]
        or len({c["group"] for c in tasks}) != 24
        or sum(len(c["turns"]) for c in tasks) != 32
    ):
        raise ValueError("Expected F01–F24 with 24 groups and 32 turns")
    for case in tasks:
        if not g.grade(case, agent.replay(case))["passed"]:
            raise ValueError("Invalid reference " + case["id"])
    # One shared receipt stream per visit uses the actor's price schedule.
    prices = set()
    for effort in EFFORTS:
        route = experiment.ROUTES["luna-" + effort]
        rate = route.rate
        prices.add(
            (
                route.limit,
                rate.model_id,
                rate.input_rate,
                rate.output_rate,
                rate.cached_rate,
            )
        )
    if len(prices) != 1:
        raise ValueError("Actor and verifier need the same Luna prices and limit")


def contract():
    return {
        "phase": PHASE,
        "seed": SEED,
        "repeats": REPEATS,
        "cap_nusd": CAP,
        "models": [name(*v) for v in VARIANTS],
        "cases": g.digest(json.dumps(panel(), sort_keys=True).encode()),
        "runner": g.digest(json.dumps(runner.contract(), sort_keys=True).encode()),
        "host": {
            Path(p).name: g.digest(Path(p).read_bytes())
            for p in (__file__, runner.__file__, meter.meter.__file__)
        },
    }


class Provider:
    cap_nusd = CAP
    retry_clean_400 = True
    ROUTES: ClassVar = {
        name(a, actor, checker): experiment.ROUTES["luna-" + actor]
        for a, actor, checker in VARIANTS
    }

    @staticmethod
    def effort(model, tools):
        # Only a tool-free fact check lacks terminal action schemas.
        _, actor, checker = model.rsplit("-", 2)
        return actor if tools else checker

    @staticmethod
    def generate(model, messages, tools):
        return wire.generate(Provider.effort(model, tools), messages, tools)


def play(case, arm, dispatch):
    seq = 0
    empty_checks = 0

    def call(messages, tools):
        nonlocal seq, empty_checks
        seq += 1
        msg = dispatch(seq, messages, tools)
        if (
            not tools
            and not msg.get("content", "").strip()
            and not msg.get("tool_calls")
        ):
            empty_checks += 1
            msg["content"] = "No checklist available. Use only the original records."
        return msg

    start = time.monotonic()
    trace = port.play(case, arm, call)
    trace["latency_ms"] = round(1000 * (time.monotonic() - start))
    trace["empty_checks"] = empty_checks
    if seq != sum(len(t["events"]) for t in trace["turns"]) + trace["audit_count"]:
        raise meter.StopRun("dispatch mismatch")
    return trace, seq


def run_one(path, item, stop):
    case, arm, actor, checker, repeat = item
    model = name(arm, actor, checker)
    cid = f"{case['id']}-{repeat}"
    try:
        with closing(sqlite3.connect(path, timeout=90)) as db:
            db.row_factory = sqlite3.Row
            with db:
                db.execute("BEGIN IMMEDIATE")
                row = db.execute(
                    "SELECT trace IS NOT NULL FROM experiments WHERE model=? and case_id=?",
                    (model, cid),
                ).fetchone()
                if row:
                    if not row[0]:
                        raise meter.StopRun("unresolved trial")
                    return
                if stop.is_set():
                    raise meter.StopRun("stopped")
                db.execute(
                    "INSERT INTO experiments VALUES(?,?,?,NULL)", (model, cid, PHASE)
                )

            def dispatch(seq, messages, tools):
                return meter.dispatch(
                    db,
                    Provider,
                    model,
                    cid,
                    PHASE,
                    seq,
                    stop,
                    messages,
                    tools,
                    retries=3,
                    delay=1,
                )

            trace, seq = play(case, arm, dispatch)
            rows = meter.meter.receipts(db, model, cid)
            if len(rows) != seq or any(r["status"] != "settled" for r in rows):
                raise meter.StopRun("dispatch mismatch")
            # Only the delivered answer and the NOOA action events survive here.
            with db:
                db.execute(
                    "UPDATE experiments SET trace=? WHERE model=? AND case_id=? AND trace IS NULL",
                    (
                        json.dumps(trace, ensure_ascii=False, allow_nan=False),
                        model,
                        cid,
                    ),
                )
    except BaseException:
        stop.set()
        raise


def execute(root, jobs, probe=False):
    if not os.getenv("OPENAI_API_KEY", "").strip():
        raise meter.StopRun("Missing OpenAI credential")
    path = meter.ledger_path(root, create=True)
    path.touch(mode=0o600, exist_ok=True)
    with meter.ledger_lock(root, exclusive=True):
        lock = root / "luna-stages-contract.json"
        if not lock.exists():
            g.write_once(lock, contract())
        if json.loads(lock.read_bytes()) != contract():
            raise meter.StopRun("Study changed")
        with closing(sqlite3.connect(path)) as db:
            db.executescript(meter.SCHEMA)
            if db.execute(
                "SELECT 1 FROM experiments WHERE phase=? AND trace IS NULL", (PHASE,)
            ).fetchone():
                raise meter.StopRun("Reconcile incomplete trials first")
        stop = Event()
        todo = list(schedule())
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            for i, _ in enumerate(
                pool.map(
                    lambda item: run_one(path, item, stop), todo[:16] if probe else todo
                ),
                1,
            ):
                if i % 96 == 0 or i == 16:
                    print(f"{i} conversations complete", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 41), default=32)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    check()
    if not args.execute:
        print("24 tasks, 3 repeats, 8 configurations, 576 visits. No API calls.")
        return
    if not args.root:
        parser.error("Private --root required")
    execute(args.root, args.jobs, args.probe)


if __name__ == "__main__":
    os.umask(0o077)
    main()
