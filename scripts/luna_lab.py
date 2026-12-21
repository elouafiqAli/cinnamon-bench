"""Luna Low only, native NOOA. Offline by default. Separate selection and evaluation."""

import argparse
import json
import os
import random
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path
from threading import Event

from cinnamon_bench import agent, cases, experiment
from scripts import beyond_port as port
from scripts import gepa_luna as g
from scripts import luna_effort as previous
from scripts import luna_effort_transport as wire
from scripts import run_experiment as meter

DATA = previous.DATA.parent / "luna-low"
LOW = experiment.ROUTES["luna-low"]
SEEDS = (141, 271, 577)
BASE = {a: port.instruction(a) for a in "BGM"}


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=cases.unique_fields)


def digest(obj):
    return g.digest(json.dumps(obj, sort_keys=True, allow_nan=False).encode())


def freeze(path, value):
    if not path.exists():
        g.write_once(path, value)
    if read(path) != value:
        raise ValueError("Study inputs changed")


def host():
    return {
        "previous": previous.contract(),
        "route": [LOW.rate.model_id, LOW.effort, LOW.limit],
        "runner": g.digest(Path(__file__).read_bytes()),
    }


def data(panel):
    if panel == "J":
        return previous.panel()
    if panel == "P":
        return [
            json.loads(s, object_pairs_hook=cases.unique_fields)
            for s in (DATA / "pilot.jsonl").read_bytes().splitlines()
        ]
    raise ValueError("Unknown panel")


def schedule(items, arms, repeats):
    for r in range(repeats):
        rng = random.Random(21017 + r)
        for c in rng.sample(items, len(items)):
            for a in rng.sample(list(arms), len(arms)):
                yield c, a, r


def actor(case, arm, text, call):
    if arm == "B":
        if text:
            raise ValueError("Handwritten control must be unchanged")
        return port.play(case, "B", call)

    def generate(msg, tools):
        return experiment.normalize(call(*g.request("C", text, msg, tools)))

    return agent.play(case, generate)


class Transport:
    cap_nusd = 5_000_000_000
    retry_clean_400 = True

    def __init__(self, model, route, generate):
        if route.rate.model_id != "gpt-6-luna" or route.effort != "low":
            raise ValueError("Unexpected route")
        self.ROUTES = {model: route}
        self.generate = generate


class Lab:
    def __init__(self, path):
        self.path = path
        self.stop = Event()

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path, timeout=90)) as db:
            db.row_factory = sqlite3.Row
            yield db

    def transaction(self, phase, key, cid, perform, route=LOW, send=None):
        model = f"lab-{phase}-{key}"

        def low(model, messages, tools):
            return wire.generate("low", messages, tools)

        provider = Transport(model, route, send or low)
        try:
            with self.db() as db:
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    row = db.execute(
                        "SELECT trace FROM experiments WHERE model=? AND case_id=? AND phase=?",
                        (model, cid, phase),
                    ).fetchone()
                    if row:
                        if row[0] is None:
                            raise meter.StopRun("Reconcile incomplete visit")
                        return json.loads(row[0], object_pairs_hook=cases.unique_fields)
                    if self.stop.is_set():
                        raise meter.StopRun("Stopped")
                    db.execute(
                        "INSERT INTO experiments VALUES(?,?,?,NULL)",
                        (model, cid, phase),
                    )
                seq = 0

                def call(messages, tools):
                    nonlocal seq
                    seq += 1
                    return meter.dispatch(
                        db,
                        provider,
                        model,
                        cid,
                        phase,
                        seq,
                        self.stop,
                        messages,
                        tools,
                        retries=3,
                        delay=2,
                    )

                start = time.monotonic()
                trace = perform(call)
                trace["latency_ms"] = round(1000 * (time.monotonic() - start))
                receipts = meter.meter.receipts(db, model, cid)
                expected = (
                    sum(len(t["events"]) for t in trace["turns"])
                    if "turns" in trace
                    else 1
                )
                if (
                    not seq
                    or seq != len(receipts)
                    or seq != expected
                    or any(r["status"] != "settled" for r in receipts)
                ):
                    raise meter.StopRun("Dispatch mismatch")
                with db:
                    db.execute(
                        "UPDATE experiments SET trace=? WHERE model=? AND case_id=? AND phase=? AND trace IS NULL",
                        (json.dumps(trace, allow_nan=False), model, cid, phase),
                    )
                return trace
        except BaseException:
            self.stop.set()
            raise

    def visit(self, phase, key, case, text, cid):
        def play(call):
            trace = actor(case, key, text, call)
            trace["empty_checks"] = 0
            return trace

        return self.transaction(phase, key, cid, play)

    def race(self, phase, items, policies, repeats, jobs):
        def work(task):
            case, a, r = task
            return self.visit(phase, a, case, policies[a], f"{case['id']}-{r}")

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            try:
                for i, _ in enumerate(
                    pool.map(work, schedule(items, policies, repeats)), 1
                ):
                    if i % 48 == 0:
                        print(phase, i, flush=True)
            except BaseException:
                self.stop.set()
                raise


@contextmanager
def opened(root):
    if not os.environ.get("OPENAI_API_KEY", "").strip():
        raise meter.StopRun("Missing OpenAI credential")
    path = meter.ledger_path(root, create=True)
    path.touch(mode=0o600, exist_ok=True)
    with meter.ledger_lock(root, exclusive=True):
        lab = Lab(path)
        with lab.db() as db:
            db.executescript(meter.SCHEMA)
            if db.execute(
                "SELECT 1 FROM experiments WHERE model LIKE 'lab-%' AND trace IS NULL"
            ).fetchone():
                raise meter.StopRun("Reconcile incomplete visit before proceeding")
        yield lab


def contract(panel, items, policies):
    return {
        "panel": panel,
        "cases": digest(items),
        "policies": {k: digest(v) for k, v in policies.items()},
        "order": list(policies),
        "repeats": 3,
        "host": host(),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("panel", choices=["J", "P"])
    p.add_argument("--root", type=Path)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--jobs", type=int, choices=range(1, 25), default=16)
    args = p.parse_args()
    previous.check()
    items = data(args.panel)
    policies = dict(BASE)
    if args.panel == "P":
        from scripts import luna_lab_validate

        luna_lab_validate.validate(items)
        policies.update(read(DATA / "selected.json")["policies"])
        if any(not policies[a] for a in policies if a != "B"):
            raise ValueError("Empty policy")
    lock = contract(args.panel, items, policies)
    print(
        args.panel,
        len(items) * 3 * len(policies),
        "conversations",
        lock["cases"],
        flush=True,
    )
    if args.execute:
        if not args.root:
            p.error("Provide private --root")
        with opened(args.root) as lab:
            freeze(args.root / f"lab-{args.panel}.json", lock)
            lab.race("eval" + args.panel, items, policies, 3, args.jobs)


if __name__ == "__main__":
    os.umask(0o077)
    main()
