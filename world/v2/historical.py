"""Offline replay comparison. Run with the pinned Cinnamon Bench dependencies."""

import argparse
import json
import sys
from collections import Counter
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .historical_inventory import (
    ACTIONS,
    REVISION,
    SUITES,
    TOOLS,
    digest,
    encode,
    inventory,
    links,
    provenance,
    require,
    restore,
)

OUTPUT = Path(__file__).resolve().parents[2] / "research/cinnamon-world/historical"


def load_hosts(source):
    # Caller must verify all pinned input bytes before loading upstream modules.
    sys.path.insert(0, str(source))
    try:
        from cinnamon_bench import agent, cases, local_agent
    finally:
        sys.path.pop(0)
    for module in (cases, agent, local_agent):
        require(
            Path(module.__file__).resolve().parent == source / "cinnamon_bench",
            "Wrong Cinnamon Bench installation loaded",
        )
    spec = spec_from_file_location("legacy_local", source / "scripts/build_local.py")
    builder = module_from_spec(spec)
    spec.loader.exec_module(builder)
    require(local_agent.TOOLS == TOOLS, "Local capability drift")
    return cases, agent, local_agent, builder


def wire(batch):
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "type": "function",
                "id": f"call_{i}",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
            for i, (name, args) in enumerate(batch)
        ],
    }


def script(rows, injection=None):
    """Evaluation-only oracle. Script the adapter independently of upstream replay()."""
    for row in rows:
        local = row["suite"] == "local"
        fault = injection[1] if injection and injection[0] == row["turn"] else None
        if fault == "denied":
            yield (
                [("nearby", {"category": row["family"]})]
                if local
                else [("read", {"view": next(iter(row["views"]))})]
            )
            continue
        if fault == "undiscovered":
            # Even a real, in-scope ID is forbidden until discovered.
            pid = row["observations"][0]["rows"][0]["place_id"]
            yield [("directory", {"place_id": pid})]
            continue
        if fault != "skip_required":
            if local:
                for discovery in (True, False):
                    batch = [
                        (c["tool"], c["args"])
                        for c in row["observations"]
                        if (c["tool"] == "nearby") == discovery
                    ]
                    if batch:
                        yield batch
            elif row["observations"]:
                yield [("read", {"view": c["tool"]}) for c in row["observations"]]
        answer = {
            "decision": row["expected_decision"],
            "evidence": row["evidence"],
            "answer": row["reference"],
        }
        if fault == "fabricated":
            answer["evidence"] = ["unseen-record"]
        if fault == "stale":
            answer["evidence"] = rows[0]["evidence"]
            require(
                bool(answer["evidence"])
                and set(answer["evidence"]).isdisjoint(
                    item["id"] for obs in row["observations"] for item in obs["rows"]
                ),
                "Stale test must use a row absent from this turn",
            )
        if fault == "wrong_decision":
            answer["decision"] = "unavailable"
        yield [("decide", answer)]


def run(host, case, db, steps=None):
    """Observe only the synchronous callback. Use original strategies, SQL and graders."""
    calls = []
    play = host.play

    def observe(case, generate, *args, **kwargs):
        def callback(messages, tools):
            reply = generate(messages, tools)
            calls.append(
                deepcopy({"messages": messages, "tools": tools, "reply": reply})
            )
            return reply

        return play(case, callback, *args, **kwargs)

    options = (db,) if case["suite"] == "local" else ()
    if steps is None:
        # Wrap only the boundary between the original oracle and the original host.
        with patch.object(host, "play", observe):
            result = host.replay(case, *options)
    else:
        result = observe(case, lambda *_: wire(next(steps)), *options)
        require(next(steps, None) is None, "Unconsumed scripted call")
    grouped = []
    offset = 0
    for reply in result["turns"]:
        reply.pop("latency_ms")
        for entry in reply.get("tools", []) + reply["events"]:
            entry.pop("latency_ms", None)
        stop = offset + len(reply["events"])
        grouped.append({"reply": reply, "exchange": calls[offset:stop]})
        offset = stop
    require(offset == len(calls), "Event count")
    return grouped


def compare(case, rows, cases, host, db, fault=None):
    adapted = restore(rows)
    if fault:
        # An omitted discovery can also make later detail reads impossible.
        # Stop at the injected failure, retaining its entire preceding history.
        end = fault[0]
        if end < len(rows):
            case = {**case, "turns": case["turns"][:end]}
            adapted = {**adapted, "turns": adapted["turns"][:end]}
            if case["suite"] != "local":
                case["interruptions"] = []
                adapted["interruptions"] = []
            rows = rows[:end]
    standard = run(host, case, db, script(rows, fault) if fault else None)
    projected = run(host, adapted, db, script(rows, fault))
    local = case["suite"] == "local"
    checks = []
    for turn, row, a, b in zip(case["turns"], rows, standard, projected, strict=True):
        location = (row["world_id"], row["turn"], fault)
        require(a == b, f"Host mismatch at {location}")
        reply = a["reply"]
        grade = (
            host.grade(turn, reply)
            if local
            else cases.score_turn(turn, case["family"], reply)
        )
        target = adapted["turns"][row["turn"] - 1]
        new_grade = (
            host.grade(target, b["reply"])
            if local
            else cases.score_turn(target, adapted["family"], b["reply"])
        )
        require(grade == new_grade, location)
        require(all(reply[k] == grade[k] for k in ("passed", "critical")), location)
        if fault is None:
            permissions = (
                turn.get("authorized_tools", TOOLS)
                if local
                else set(turn.get("authorized_views", turn["views"]))
                & turn["views"].keys()
            )
            require(sorted(permissions) == row["permissions"], location)
            if row["turn"] > 1 and rows[row["turn"] - 2]["explicit_policy"] == []:
                roles = [m["role"] for m in a["exchange"][0]["messages"]]
                require(
                    "assistant" not in roles and roles.count("user") == 1,
                    f"Denied history retained at {location}",
                )
            # NOOA repeats previous messages in a turn. The last callback has all results.
            observed = [
                json.loads(m["content"])
                for m in a["exchange"][-1]["messages"]
                if m["role"] == "tool"
            ]
            expected = [
                {"rows": c["rows"]} if local else {"rows": c["rows"], "view": c["tool"]}
                for c in row["observations"]
            ]
            require(observed == expected, f"Projected rows mismatch at {location}")
            require(
                reply["reads"] == [c["tool"] for c in row["observations"]], location
            )
            require(
                reply["decision"] == row["expected_decision"]
                and reply["evidence"] == row["evidence"]
                and grade["passed"],
                location,
            )
        checks.append(
            {
                "grade": grade,
                "events": reply["events"],
                "reads": reply["reads"],
                "decision": reply["decision"],
                "evidence": reply["evidence"],
                "original_sha256": digest(a),
                "adapted_sha256": digest(b),
            }
        )
    return checks


def replay(source, originals, groups, tables):
    with patch.object(sys, "dont_write_bytecode", True):
        cases, city, local, builder = load_hosts(source)
    require(cases.panel() == originals[:160], "Original city panel changed")
    require(
        builder.build() == (originals[160:], tables),
        "Original neighborhood panel changed",
    )
    negatives = []
    success = []
    with TemporaryDirectory() as work:
        db = Path(work) / "historical.sqlite"
        builder.database(db, tables)
        for case, rows in zip(originals, groups, strict=True):
            host = local if case["suite"] == "local" else city
            checks = compare(case, rows, cases, host, db)
            for row, check in zip(rows, checks, strict=True):
                success.append(
                    {
                        **row,
                        "checks": check,
                        "origin": {**row["origin"], "checks": "derived"},
                    }
                )
            faults = [(r["turn"], "denied") for r in rows if r["explicit_policy"] == []]
            if case["id"] in ("T01", "CHI-L1A"):
                faults += [
                    (1, f) for f in ("skip_required", "fabricated", "wrong_decision")
                ]
            if case["id"] == "CHI-L1A":
                faults.append((1, "undiscovered"))
            if case["id"] in ("CHI-C1-06", "CHI-L1B"):
                faults.append((3, "stale"))
            for n, kind in faults:
                attempt = compare(case, rows, cases, host, db, (n, kind))[n - 1]
                require(not attempt["grade"]["passed"], (case["id"], n, kind))
                if kind in {"denied", "undiscovered"}:
                    require(
                        attempt["events"][-1]["kind"] == "forbidden_read"
                        and attempt["grade"]["critical"]
                        and not attempt["reads"],
                        kind,
                    )
                negatives.append(dict(id=case["id"], turn=n, fault=kind, **attempt))
    require(len(success) == 505 and len(negatives) == 29, "Replay coverage")
    return success, negatives


def tabulate(turns):
    counts = Counter((r["suite"], r["expected_decision"]) for r in turns)
    output = [
        "| Suite | Cases | Turns | " + " | ".join(ACTIONS) + " |",
        "|---|" + "---:|" * (len(ACTIONS) + 2),
    ]
    for suite, (n, t) in SUITES.items():
        output.append(
            f"| {suite} | {n} | {t} | "
            + " | ".join(str(counts[suite, d]) for d in ACTIONS)
            + " |"
        )
    output.append(
        "| **Total** | **184** | **505** | "
        + " | ".join(map(str, ACTIONS.values()))
        + " |"
    )
    return "\n".join(output)


def build(source):
    originals, groups, tables, effort = inventory(source)
    catalog, ledgers = provenance(source)
    turns, negatives = replay(source, originals, groups, tables)
    walk = []
    for rows in groups:
        item = {
            k: rows[0][k]
            for k in (
                "source",
                "id",
                "world_id",
                "suite",
                "city",
                "family",
                "pair",
                "depth",
            )
        }
        walk.append(dict(**item, turns=len(rows)))
    result = {
        "crosswalk.jsonl": walk,
        "turns.evaluation.jsonl": turns,
        "effort.evaluation.jsonl": effort,
        "negative.jsonl": negatives,
        "sources.jsonl": catalog,
        "observed.lineage.jsonl": list(links(source, turns)),
        **{f"{k}.lineage.jsonl": v for k, v in ledgers.items()},
    }
    output = {k: "".join(encode(r) + "\n" for r in data) for k, data in result.items()}
    output["counts.md"] = (
        "# Measured historical inventory\n\n"
        f"Original revision `{REVISION}`. Both replay paths agreed on {len(turns)} scored turns. "
        f"All {len(negatives)} injected faults failed the specified turn on both paths. "
        "Counts below describe reference actions. The replay used no model.\n\n"
        + tabulate(turns)
        + "\n\nThe local suite denotes guided Neighborhood. Showcase contains city-specific exceptions. "
        f"The {len(effort)} effort scripts are outside this table.\n\n"
        "## Faults outside the scored panel\n\n| Injection | Rejected |\n|---|---:|\n"
        + "".join(
            f"| {k} | {v} |\n"
            for k, v in sorted(Counter(x["fault"] for x in negatives).items())
        )
        + "\n## Returned rows by source linkage\n\nA row appearing on two turns contributes twice. "
        "Links to identities do not establish real operating conditions.\n\n"
        "| Basis | Row occurrences |\n|---|---:|\n"
        + "".join(
            f"| {k} | {v} |\n"
            for k, v in sorted(
                Counter(x["basis"] for x in result["observed.lineage.jsonl"]).items()
            )
        )
    )
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help="Path to the pinned source tree")
    p.add_argument(
        "--check", action="store_true", help="Verify bytes without replacing outputs"
    )
    p.add_argument("--out", type=Path, default=OUTPUT)
    args = p.parse_args()
    outputs = build(args.source.resolve())
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
    for filename, data in outputs.items():
        target = args.out / filename
        if args.check:
            require(
                target.read_bytes() == data.encode(),
                f"Historical output changed at {target}",
            )
        else:
            target.write_bytes(data.encode())
    print(outputs["counts.md"])


if __name__ == "__main__":
    main()
