"""Paired Luna-off and Luna-low trials on frozen GEPA and MIPROv2 variants."""

import argparse
import json
import os
import random
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Event
from typing import ClassVar

from cinnamon_bench import agent, cases, experiment, providers
from scripts import beyond_port as port
from scripts import beyond_trial as previous
from scripts import gepa_luna as g
from scripts import luna_effort_transport as wire
from scripts import run_experiment as meter

DATA = g.DATA.parent / "luna-effort"
SEED = 83177
REPEATS = 3
ARMS = "GMVH"
EFFORTS = ("off", "low")
PHASE = "effort"
CAP = 5_000_000_000
VARIANTS = [(arm, effort) for arm in ARMS for effort in EFFORTS]


def name(arm, effort):
    return f"luna-round-{arm}-{effort}"


def panel():
    extra = [
        json.loads(line, object_pairs_hook=cases.unique_fields)
        for line in (DATA / "fresh.jsonl").read_bytes().splitlines()
    ]
    return previous.panel() + extra


def schedule():
    data = panel()
    for repeat in range(REPEATS):
        rng = random.Random(SEED + repeat)
        rng.shuffle(data)
        for case in data:
            for arm, effort in rng.sample(VARIANTS, len(VARIANTS)):
                yield case, arm, effort, repeat


def check():
    tasks = panel()
    if len(tasks) != 72 or sum(len(c["turns"]) for c in tasks) != 92:
        raise ValueError("Expected 72 scenarios and 92 turns")
    all_cases = tasks + [c for split in previous.search.panels() for c in split]
    if any(len({c[k] for c in all_cases}) != len(all_cases) for k in ("id", "group")):
        raise ValueError("Repeated group")
    for case in tasks:
        if not g.grade(case, agent.replay(case))["passed"]:
            raise ValueError("Invalid reference " + case["id"])


def contract():
    return {
        "seed": SEED,
        "repeats": REPEATS,
        "cases": g.digest(json.dumps(panel(), sort_keys=True).encode()),
        "policies": {a: g.digest(port.instruction(a).encode()) for a in ARMS},
        "host": {
            Path(p).name: g.digest(Path(p).read_bytes())
            for p in [
                __file__,
                wire.__file__,
                meter.__file__,
                port.__file__,
                g.__file__,
                agent.__file__,
                cases.__file__,
                experiment.__file__,
                providers.__file__,
                port.verifier.__file__,
            ]
        },
    }


class Provider:
    cap_nusd = CAP
    retry_clean_400 = True
    ROUTES: ClassVar = {name(a, e): experiment.ROUTES["luna-" + e] for a, e in VARIANTS}

    @staticmethod
    def generate(model, messages, tools):
        return wire.generate(model.rsplit("-", 1)[1], messages, tools)


def run_one(path, item, stop):
    case, arm, effort, repeat = item
    model = name(arm, effort)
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
            seq = 0
            empty_checks = 0

            def call(messages, tools):
                nonlocal seq, empty_checks
                seq += 1
                msg = meter.dispatch(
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
                if (
                    not tools
                    and not msg.get("content", "").strip()
                    and not msg.get("tool_calls")
                ):
                    # Preserve the measured cost and allow the agent to rely on the actual records.
                    empty_checks += 1
                    msg["content"] = (
                        "No checklist available. Use only the original records."
                    )
                return msg

            start = time.monotonic()
            trace = port.play(case, arm, call)
            trace["latency_ms"] = round(1000 * (time.monotonic() - start))
            trace["empty_checks"] = empty_checks
            rows = meter.meter.receipts(db, model, cid)
            if (
                len(rows) != seq
                or any(r["status"] != "settled" for r in rows)
                or seq
                != sum(len(t["events"]) for t in trace["turns"])
                + trace.get("audit_count", 0)
            ):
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
        lock = root / "luna-effort-contract.json"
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
        print("72 tasks, 3 repeats, 8 configurations. No API calls.")
        return
    if not args.root:
        parser.error("Private --root required")
    execute(args.root, args.jobs, args.probe)


if __name__ == "__main__":
    os.umask(0o077)
    main()
