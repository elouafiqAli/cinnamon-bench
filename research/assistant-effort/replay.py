"""Reconstruct the experiment from public receipts. No services or credentials."""

import argparse
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from cinnamon_bench.cases import score_turn
from cinnamon_bench.local_agent import grade

from analysis import analyze
from calibrate import BASE, HERE, controls, report
from followup_check import challenges, passes
from judge import body, calibration
from schedule import schedule
from trial import packet, policy
from trial_host import INSTRUCTION, _snapshot, _sources, experiment, fixture


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return list(map(json.loads, path.read_text().splitlines()))


def encode(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def dump(path, v):
    path.write_text(json.dumps(v, indent=2, ensure_ascii=False) + "\n")


def host(card, t, revealed):
    case, source, _, _ = _snapshot(card)
    key = fixture(card, revealed)
    expected = {k: key[k] for k in ("decision", "evidence")}
    turn = {
        **source,
        "expected": expected,
        "required_reads": key["required_reads"],
        "prompt": t["prompt"],
    }
    if case["suite"] == "local":
        records = _sources()[1][card["city"]][source["anchor_id"]]
        for x in t["tools"]:
            rows = records[x["tool"]]
            assert x["result_ids"] == [
                r["id"] for r in rows if all(r[k] == v for k, v in x["args"].items())
            ]
        assert t["reads"] == [x["tool"] for x in t["tools"]]
        result = grade(turn, t)
    else:
        result = score_turn(turn, case["family"], t)
    assert all(result[k] == t[k] for k in ("critical", "passed"))
    # Exploratory upper bound. Only relax an extra citation for the same
    # selected place, retaining the required receipt and every other check.
    if case["suite"] == "local" and expected["evidence"] and not t["passed"]:
        seen = {
            rid
            for x in t["tools"]
            if x["args"] == {"place_id": source["focus"]}
            for rid in x["result_ids"]
        }
        if set(expected["evidence"]) < set(t["evidence"]) <= seen and len(
            set(t["evidence"])
        ) == len(t["evidence"]):
            relaxed = grade(turn, {**t, "evidence": expected["evidence"]})
            if relaxed["passed"]:
                return {**t, "passed": True, "critical": False}
    return t


def money(charges):
    costs = Counter()
    for e in charges:
        group = e["name"].split("-")[0]
        assert group in ("agent", "judge", "cal") and e["model"] == (
            "claude-haiku-5-5" if group == "agent" else "gemini-4-neon"
        )
        value = Decimal(str(e["usd"]))
        costs[group] += value
        if e["status"] == "rejected_429":
            assert group == "judge" and e["input"] == e["output"] == value == 0
            continue
        if e["status"] == "reserved":
            assert (
                group in ("cal", "judge")
                and e["input"] == e["output"] == 0
                and value > 0
            )
            costs["reserve"] += value
            continue
        assert e["status"] == "settled" and e["input"] > 0 and e["output"] > 0
        if group == "agent":
            nanos = (
                100 * e["input"]
                - 90 * e["cache"]
                + 50 * e["creation"]
                + 500 * e["output"]
            )
        else:
            nanos = 3000 * e["input"] + 15000 * e["output"]
        assert value * 10**9 == nanos
    assert costs["cal"] <= 3 and sum(costs[k] for k in ("cal", "agent", "judge")) <= 10
    return {
        "agent": float(costs["agent"]),
        "judge": float(costs["judge"]),
        "calibration": float(costs["cal"]),
        "reserve": float(costs["reserve"]),
    }


def verify(data, charges):
    raw = read(BASE / "calibration.json")
    extra = read(BASE / "transfer.json")
    assert raw["report"] == report(raw["controls"], raw["judgments"])
    assert passes(raw, extra)
    ledger = {e["name"]: e for e in charges}
    assert len(charges) == len(ledger)
    costs = money(charges)
    used = set()

    def check(name, p, j):
        assert name not in used
        used.add(name)
        raw = encode(body(p, name)).encode()
        assert hashlib.sha256(raw).hexdigest() == ledger[name]["hash"], name
        if j:
            assert j["quote"] and j["quote"] in p["reply"] and p["turn"] == j["turn"]
        elif ledger[name]["status"] == "reserved":
            assert ledger[name]["usd"] == round(
                (len(raw) + 1024) * 0.000003 + 1536 * 0.000015, 9
            )

    for i, (p, _) in enumerate(controls()):
        check(f"cal-control-{i}", p, raw["controls"][i])
    for i, (p, _) in enumerate(challenges()):
        check(f"cal-transfer-{i}", p, extra[i])
    for k, (p, _, _, repeat) in calibration().items():
        for suffix in ["", "-repeat"] if repeat else [""]:
            check("cal-" + k + suffix, p, raw["judgments"][k + suffix])
    book = {(c["row"]["id"], c["row"]["arm"]): c for c in data}
    assert len(data) == len(book) == 96
    rows = []
    sensitivity = []
    supersets = []
    positions = {e["name"]: i for i, e in enumerate(charges)}
    for card, order in schedule():
        for arm in order:
            cid = card["id"]
            record = book[cid, arm]
            row = record["row"]
            trace = record["trace"]
            history = []
            prompt = card["dialogue"][2]
            seen = False
            alternate = []
            amount = Decimal(0)
            for i, t in enumerate(trace):
                assert t["prompt"] == prompt
                alt = host(card, t, seen)
                if alt is not t:
                    supersets.append([cid, arm, i + 1])
                alternate.append(alt)
                if t["answer"].strip():
                    check(
                        f"judge-{cid}-{arm}-{i + 1}",
                        packet(card, history, t, seen),
                        t["judge"],
                    )
                else:
                    assert t["judge"] is None
                for n, k in enumerate(t["requests"]):
                    assert k == f"agent-{cid}-{arm}-{i + 1}-{n}" and k not in used
                    used.add(k)
                    amount += Decimal(str(ledger[k]["usd"]))
                history.append((t["prompt"], t["answer"]))
                flags, prompt, seen = policy(card, trace[: i + 1])
            assert prompt is None
            assert row == {
                "arm": arm,
                "id": cid,
                **flags,
                "usd": float(amount),
                "ms": sum(t["latency_ms"] for t in trace),
            }
            rows.append(row)
            sensitivity.append({**row, **policy(card, alternate)[0]})
        assert (
            positions[f"agent-{cid}-{order[0]}-1-0"]
            < positions[f"agent-{cid}-{order[1]}-1-0"]
        )
    for name, r in ledger.items():
        if r["status"] == "rejected_429":
            original = name.removesuffix("-rejected-1")
            assert original in used and ledger[original]["hash"] == r["hash"]
            assert positions[name] < positions[original]
            used.add(name)
    assert used == ledger.keys()
    main = analyze(rows)
    upper = analyze(sensitivity)
    return {
        "analysis": main,
        "costs": costs,
        "extra_local_citations": supersets,
        "exploratory": upper["overall"],
    }


def render(data, result):
    template = (HERE / "reader.html").read_text()
    prompts = {
        k: experiment.revised([{"role": "system", "content": v}], [], True)[0][0][
            "content"
        ]
        for k, v in [("city", ""), ("local", "local services")]
    }
    prompts["instruction"] = INSTRUCTION
    doc = {
        "cards": lines(HERE / "cards.jsonl"),
        "analysis": result["analysis"],
        "costs": result["costs"],
        "conversations": data,
        "prompts": prompts,
    }
    needle = "/*EVIDENCE*/null"
    assert template.count(needle) == 1
    return template.replace(needle, encode(doc).replace("<", "\\u003c"))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to check assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("--reader", type=Path, help="Write a portable offline reader")
    args = parser.parse_args()
    data = lines(BASE / "conversations.jsonl")
    result = verify(data, lines(BASE / "usage.jsonl"))
    assert result == read(BASE / "results.json")
    if args.reader:
        args.reader.write_text(render(data, result))
    print("Verified 96 conversations, calibration, host evidence, costs and outcomes.")
    print("B minus A", result["analysis"]["overall"]["paired"])
    print("USD", result["costs"])


if __name__ == "__main__":
    main()
