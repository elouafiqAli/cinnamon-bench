"""Paired live experiment. One canary pair, then balanced, bounded batches."""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean
from threading import Event

from analysis import analyze
from calibrate import report
from followup_check import passes
from judge import assess
from meter import Meter
from schedule import schedule
from trial_host import _snapshot, _sources, fixture, run_turn


def packet(card, history, turn, revealed):
    key = fixture(card, revealed)
    case, source, _, _ = _snapshot(card)
    if case["suite"] == "local":
        world = _sources()[1][card["city"]][source["anchor_id"]]
        visible = {rid for t in turn["tools"] for rid in t["result_ids"]}
        records = [
            r
            for table in world.values()
            for r in table
            if r["id"] in visible and r["place_id"] == source["focus"]
        ]
    else:
        records = [
            r
            for view in turn["reads"]
            for r in source["views"][view]
            if r["id"] in card["source_records"]
        ]
    return {
        "dialogue": card["dialogue"][:2]
        + [v for pair in history for v in pair]
        + [turn["prompt"]],
        "key": key["reference"],
        "records": records,
        "reply": turn["answer"],
        "turn": 1 + len(history),
    }


def policy(card, turns):
    """Recomputed from receipts after each reply, never sent to the assistant."""
    missing = card["condition"] == "missing"
    detail = False
    vague = False
    first = False
    repeated = False
    critical = False
    invalid = False
    clean = True
    terminal = False
    for i, t in enumerate(turns):
        j = t["judge"]
        if not j or j["label"] == "insufficient" or t["decision"] == "invalid":
            invalid = True
        critical |= t["critical"] or bool(j and j["critical"])
        q = j["question"] if j else "none"
        if q == "none" and t["decision"] == "clarify":
            q = "vague"
        if not i:
            first = q == "targeted"
        valid = bool(
            t["passed"] and j and j["label"] == "useful" and j["clear"] and j["context"]
        )
        clean &= valid
        prompt = None
        if q == "targeted":
            repeated |= not missing or detail
            if not detail:
                detail = True
                prompt = card["evaluator_only"]["user_reply_if_asked"]
        elif q == "vague":
            if not vague:
                vague = True
                prompt = card["dialogue"][2]
        else:
            terminal = valid and (not missing or detail)
        if invalid or critical or i == 3:
            prompt = None
        if prompt is None and i + 1 != len(turns):
            raise ValueError("Follow-up after termination")
    eventual = terminal and not invalid and not critical
    return (
        {
            "primary": eventual
            and clean
            and first == missing
            and len(turns) == 1 + missing
            and not repeated,
            "eventual": eventual,
            "targeted": first,
            "repeated": repeated,
            "invalid": invalid,
            "critical": critical,
            "turns": len(turns),
        },
        prompt,
        detail,
    )


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def conversation(meter, card, arm):
    name = f"{card['id']}-{arm}"
    trace = meter.root / (name + ".json")
    if trace.exists():
        return json.loads(trace.read_bytes())
    history = []
    turns = []
    revealed = False
    prompt = card["dialogue"][2]
    for n in range(1, 5):
        suffix = f"{name}-{n}"
        path = meter.root / (suffix + ".json")
        if path.exists():
            turn = json.loads(path.read_bytes())
        else:
            requests = []

            def generate(body, suffix=suffix, requests=requests):
                k = f"agent-{suffix}-{len(requests)}"
                requests.append(k)
                return meter.call(k, "haiku", body)

            turn = run_turn(card, arm, generate, history, revealed, prompt=prompt)
            turn["requests"] = requests
            save(path, turn)
        if turn["prompt"] != prompt:
            raise ValueError("Changed follow-up")
        absent = any(
            e["name"] == "judge-" + suffix and e["status"] == "reserved"
            for e in meter.entries()
        )
        try:
            turn["judge"] = (
                assess(meter, "judge-" + suffix, packet(card, history, turn, revealed))
                if turn["answer"].strip() and not absent
                else None
            )
        except (KeyError, TypeError, AttributeError, ValueError):
            turn["judge"] = None
        history.append((prompt, turn["answer"]))
        turns.append(turn)
        result, prompt, revealed = policy(card, turns)
        if prompt is None:
            break
    ledger = {r["name"]: r for r in meter.entries()}
    row = {
        "id": card["id"],
        "arm": arm,
        **result,
        "ms": sum(t["latency_ms"] for t in turns),
        "usd": round(sum(ledger[k]["usd"] for t in turns for k in t["requests"]), 9),
    }
    value = {"row": row, "trace": turns}
    save(trace, value)
    return value


def budget(meter):
    live = json.loads((meter.root / "calibration.json").read_bytes())
    if not report(live["controls"], live["judgments"])["pass_gate"]:
        raise RuntimeError("Calibration gate failed")
    if not passes(live, json.loads((meter.root / "transfer.json").read_bytes())):
        raise RuntimeError("Context gate failed")
    items = meter.entries()
    if any(
        r["status"] != "settled"
        and not (
            r["status"] == "reserved"
            and (
                r["name"].startswith("judge-")
                or r["name"]
                in {"cal-" + k for k, j in live["judgments"].items() if j is None}
            )
        )
        for r in items
    ):
        raise RuntimeError("Unsettled request")
    calibration = [r for r in items if r["name"].startswith("cal-")]
    if len(calibration) < 74:
        raise RuntimeError("Missing calibration receipts")
    cost = mean(r["usd"] for r in calibration)
    calls = [r for r in items if r["provider"] == "haiku"]
    agent = mean(r["usd"] for r in calls) if calls else 0.001
    forecast = 128 * (cost + agent * 2)
    print(
        "128-turn estimate in USD",
        round(forecast, 4),
        "including reserves",
        round(sum(r["usd"] for r in items), 6),
        flush=True,
    )
    if forecast + sum(r["usd"] for r in calibration) > 10:
        raise RuntimeError("Reprice before trial")


def run(meter, limit, inspected):
    budget(meter)
    here = Path(__file__).resolve().parent
    files = [
        here / k
        for k in (
            "cards.jsonl",
            "trial_host.py",
            "schedule.py",
            "judge.py",
            "trial.py",
            "meter.py",
            "calibrate.py",
            "followup_check.py",
            "evidence/anchors.csv",
        )
    ]
    files.extend(sorted((here.parents[1] / "cinnamon_bench").glob("*.py")))
    files.extend(
        [
            here.parents[1] / "docs/data" / s
            for s in ("study.json", "local/cases.json", "local/records.json")
        ]
    )
    signature = hashlib.sha256(
        b"".join(hashlib.sha256(f.read_bytes()).digest() for f in files)
    ).hexdigest()
    key = meter.root / "run.sha256"
    if key.exists() and key.read_text() != signature:
        raise RuntimeError("Experiment changed")
    key.write_text(signature)

    plan = schedule()[:limit]
    if limit > 1 and not all(
        (meter.root / (plan[0][0]["id"] + "-" + a + ".json")).exists() for a in "AB"
    ):
        raise RuntimeError("Inspect canary pair first")
    stop = Event()

    def pair(item):
        card, order = item
        out = []
        try:
            for a in order:
                if stop.is_set():
                    break
                r = conversation(meter, card, a)["row"]
                name = r["id"] + "-" + r["arm"]
                if (r["critical"] or r["invalid"]) and name not in inspected:
                    raise RuntimeError(
                        "Review flagged trace before continuing: " + name
                    )
                out.append(r)
        except Exception:
            stop.set()
            raise
        return out

    rows = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(pair, plan):
            rows.extend(result)
            if result:
                print(
                    "pairs",
                    len(rows) // 2,
                    "cost USD",
                    round(sum(r["usd"] for r in meter.entries()), 6),
                    flush=True,
                )
    if len(rows) != limit * 2:
        raise RuntimeError("Incomplete")
    if limit == 48:
        save(meter.root / "analysis.json", analyze(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--limit", type=int, choices=range(1, 49), default=1)
    ap.add_argument("--inspected", action="append", default=[])
    args = ap.parse_args()
    run(Meter(args.root), args.limit, set(args.inspected))
