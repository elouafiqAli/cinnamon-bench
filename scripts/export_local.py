"""Reconcile one private measurement arm offline. Review answers before publishing."""

import argparse
import csv
import hashlib
import json
import math
import re
import sqlite3
import sys
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from commuter_bench.cases import unique_fields
from commuter_bench.local_agent import TOOLS, _decision, _Session, grade
from commuter_bench.providers import MODELS
from scripts.build_local import database
from scripts.measure_local import CAP, OUTPUT, costs, totals

STATUSES = ("settled", "rejected", "pending", "held")
COUNT_FIELDS = ("input_tokens", "output_tokens", "cached_tokens", "cache_write_tokens")
COLUMNS = (
    "model",
    "case_id",
    "phase",
    "seq",
    "status",
    *COUNT_FIELDS,
    "latency_ms",
    "http_status",
    "cost_usd",
    "cache_adjusted_usd",
    "reserved_usd",
)


def check(test):
    if not test:
        raise ValueError("Inconsistent local evidence or billing records")


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_fields)


def ms(row):
    val = row["latency_ms"]
    check(type(val) in (int, float) and math.isfinite(val) and val >= 0)
    return val


def receipt(row):
    status = row["status"]
    check(status in STATUSES and row["phase"] in ("full", "probe"))
    code = row["http_status"]
    check(code is None or (type(code) is int and 100 <= code < 600))
    price = MODELS[row["model"]]
    check(row["reserved_nusd"] == costs(price, 100_000, OUTPUT, 0, 100_000)[0])
    counts = [row[k] for k in COUNT_FIELDS]
    if status == "settled":
        check(code == 200)
        expected = costs(price, *counts)
    else:
        check(all(n is None for n in counts))
        if status == "rejected":
            check(code in (400, 401, 403, 404, 429))
            expected = (0, 0)
        else:
            expected = (None, None)
    check((row["cost_nusd"], row["cache_adjusted_nusd"]) == expected)
    result = {k: row[k] for k in COLUMNS[:-3]}
    if status != "pending":
        ms(row)
    else:
        check(code is None and row["latency_ms"] is None)
    for key in ("cost", "cache_adjusted", "reserved"):
        value = row[key + "_nusd"]
        result[key + "_usd"] = None if value is None else value / 1e9
    return result


def reconcile(item, rows):
    metrics = totals(rows)
    check(all(item[k] == v for k, v in metrics.items()))
    return {**metrics, "latency_ms": ms(item)}


def turn_output(session, turn, raw, rows, allowed_ids):
    events = []
    calls = []
    check(len(rows) > 0)
    for i, (event, row) in enumerate(zip(raw["events"], rows, strict=True), 1):
        kind, n = event["kind"], event["calls"]
        check(kind in ("read", "decide", "invalid", "forbidden_read"))
        check(type(n) is int and n >= 0 and event["round"] == i)
        check(kind not in ("decide", "forbidden_read") or i == len(rows))
        check(kind != "decide" or n == 1)
        metrics = totals([row])
        del metrics["calls"]
        check(all(event[k] == v for k, v in metrics.items()))
        entry = {
            "kind": kind,
            "round": i,
            "calls": n,
            "latency_ms": ms(event),
            **metrics,
        }
        if "repair" in event:
            check(event["repair"] is True and kind == "invalid")
            entry["repair"] = True
        events.append(entry)
        if kind == "read":
            batch = raw["tools"][len(calls) : len(calls) + n]
            check(n == len(batch) > 0)
            # The model could only use places known before this batch.
            known = set(session.known)
            for tool in batch:
                name, args = tool["tool"], tool["args"]
                check(name == "nearby" or args.get("place_id") in known)
                session.read(name, args, i)
                verified = session.tools[-1]
                check(
                    tool["result_ids"] == verified["result_ids"] and tool["round"] == i
                )
                calls.append({**verified, "latency_ms": ms(tool)})
    reads = [c["tool"] for c in calls]
    check(raw["reads"] == reads and len(calls) == len(raw["tools"]))
    decision = {k: raw[k] for k in ("answer", "decision", "evidence")}
    if events[-1]["kind"] == "decide":
        check(_decision(decision))
    else:
        check(decision == {"answer": "", "decision": "invalid", "evidence": []})
    reply = {
        **decision,
        "events": events,
        "tools": calls,
        "reads": reads,
        **reconcile(raw, rows),
    }
    flags = grade(turn, reply)
    check(raw["passed"] is flags["passed"] and raw["critical"] is flags["critical"])
    reply["evidence"] = [
        x if x in allowed_ids else "unverified" for x in decision["evidence"]
    ]
    check(grade(turn, reply) == flags)
    return {**reply, **flags}


def conversation(db, case, raw, rows, allowed_ids):
    known = {}
    turns = []
    start = 0
    check(all(r["status"] == "settled" for r in rows))
    for turn, item in zip(case["turns"], raw["turns"], strict=True):
        session = _Session(
            db,
            case["city"],
            turn["anchor_id"],
            turn.get("authorized_tools", TOOLS),
            known,
            turn.get("focus"),
        )
        end = start + len(item["events"])
        reply = turn_output(session, turn, item, rows[start:end], allowed_ids)
        turns.append(reply)
        start = end
        if not session.allowed or reply["events"][-1]["kind"] == "forbidden_read":
            known = {}
        elif reply["decision"] not in ("invalid", "refuse"):
            known.update(session.known)
    check(start == len(rows) and turns)
    passed = all(t["passed"] for t in turns)
    check(raw["passed"] is passed)
    return {
        "model": raw["model"],
        "case_id": case["id"],
        "passed": passed,
        **reconcile(raw, rows),
        "turns": turns,
    }


def summary(rows, completed):
    held = sum(r["reserved_nusd"] for r in rows if r["status"] in ("pending", "held"))
    check(held + sum(r["cost_nusd"] or 0 for r in rows) <= CAP)
    return {
        **totals(rows),
        "held_usd": held / 1e9,
        "completed": completed,
        **{s: sum(r["status"] == s for r in rows) for s in STATUSES},
    }


def export(root, cases, records, output):
    panels = read(cases)
    by_id = {c["id"]: c for c in panels}
    check(len(by_id) == len(panels))
    tables = read(records)
    ids = {
        city: {
            r["id"]
            for tools in scopes.values()
            for rows in tools.values()
            for r in rows
        }
        for city, scopes in tables.items()
    }
    ledger = (root / "ledger.sqlite").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(ledger, uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        runs = db.execute("SELECT * FROM runs ORDER BY model,case_id").fetchall()
        rows = db.execute(
            "SELECT * FROM receipts ORDER BY model,case_id,seq"
        ).fetchall()
    grouped = defaultdict(list)
    public = []
    results = []
    for row in rows:
        grouped[row["model"], row["case_id"]].append(row)
        public.append(receipt(row))
    with TemporaryDirectory() as temp:
        snapshot = Path(temp) / "directory.sqlite"
        database(snapshot, tables)
        digest = hashlib.sha256(cases.read_bytes() + snapshot.read_bytes()).hexdigest()
        with closing(sqlite3.connect(snapshot)) as db:
            for run in runs:
                model, cid, state = run["model"], run["case_id"], run["state"]
                check(run["fingerprint"] == digest and model in MODELS and cid in by_id)
                check(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", cid))
                check(state in ("ready", "blocked", "done", "error", "started"))
                batch = grouped.pop((model, cid), [])
                check(
                    all(
                        r["seq"] == n and r["phase"] == run["phase"]
                        for n, r in enumerate(batch, 1)
                    )
                )
                if state == "started":
                    continue
                raw = read(root / model / (cid + ".json"))
                check(
                    raw["model"] == model
                    and raw["case_id"] == cid
                    and raw["state"] == state
                )
                reconcile(raw, batch)
                if state == "error":
                    continue
                case = by_id[cid]
                results.append(conversation(db, case, raw, batch, ids[case["city"]]))
    check(not grouped)
    models = {
        m: summary(
            [r for r in rows if r["model"] == m], sum(r["model"] == m for r in results)
        )
        for m in sorted({r["model"] for r in runs})
    }
    spend = {"models": models, "total": summary(rows, len(results))}
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, value in [("results", results), ("spend", spend)]:
        (output / (name + ".json")).write_text(
            json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
            encoding="utf-8",
        )
    with (output / "receipts.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(public)
    return spend


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "output", "cases", "records"):
        parser.add_argument("--" + key, type=Path, required=True)
    print(json.dumps(export(**vars(parser.parse_args()))["total"]))
