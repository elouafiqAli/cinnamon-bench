"""Replay public assistant-effort traces and compare setups on the same scripts.

No inference. This verifies the host, dialogue, supplied judgments and outcomes.
The ledger replay separately binds calls and amounts to the reported costs.
"""

import math

from cinnamon_bench.agent import MAX_READS, MAX_ROUNDS, _decision

from analysis import CITIES, CONDITIONS, FLAGS, _arm, _paired, _time
from judge import FIELDS, LABELS, QUESTIONS
from pilot import DATA, HERE, read
from replay import host, lines
from trial import policy
from trial_host import KEY, _snapshot, _sources


def _judgment(turn, number):
    j = turn["judge"]
    if j is None:
        return  # Missing verdicts are invalid attempts under trial.policy.
    if (
        set(j) != set(FIELDS)
        or j["label"] not in LABELS
        or j["question"] not in QUESTIONS
        or any(type(j[k]) is not bool for k in ("clear", "context", "critical"))
        or type(j["turn"]) is not int
        or j["turn"] != number
        or not isinstance(j["quote"], str)
        or not 0 < len(j["quote"].strip()) <= 140
        or j["quote"] not in turn["answer"]
    ):
        raise ValueError("Invalid verdict or ungrounded quote")


def _events(card, turn):
    """Cross-check executed reads and the terminal decision against host rounds."""
    case, source, _, _ = _snapshot(card)
    local = case["suite"] == "local"
    events = turn["events"]
    requests = turn["requests"]
    if (
        not isinstance(events, list)
        or not isinstance(requests, list)
        or not all(isinstance(k, str) and k.strip() for k in requests)
        or not (
            1 <= len(events) == len(requests) == len(set(requests)) <= MAX_ROUNDS + 1
        )
    ):
        raise ValueError("Expected one agent request per host round")
    reads = []
    repaired = False
    if local:
        known = {source["focus"]}
        tools = turn["tools"]
        world = _sources()[1][card["city"]][source["anchor_id"]]
    for i, e in enumerate(events, 1):
        last = i == len(events)
        kind = e["kind"]
        if e["round"] != i or type(e["calls"]) is not int or e["calls"] < 0:
            raise ValueError("Malformed host round")
        if kind == "read" and not last and e["calls"]:
            if local:
                batch = tools[len(reads) : len(reads) + e["calls"]]
                if len(batch) != e["calls"] or any(t["round"] != i for t in batch):
                    raise ValueError("Missing tool results")
                # A discovery can grant access only on the next round.
                for t in batch:
                    if t["tool"] != "nearby" and t["args"]["place_id"] not in known:
                        raise ValueError("Out-of-scope place")
                for t in batch:
                    if t["tool"] == "nearby":
                        known.update(
                            r["place_id"]
                            for r in world["nearby"]
                            if r["id"] in t["result_ids"]
                        )
                    reads.append((t["tool"], tuple(t["args"].items())))
            else:
                if (
                    e["calls"] != len(e["views"])
                    or set(e["views"]) - source["views"].keys()
                ):
                    raise ValueError("Unverified view")
                reads.extend(e["views"])
        elif (
            kind == "invalid" and not last and not repaired and e.get("repair") is True
        ):
            repaired = True
        elif last and kind == "decide" and e["calls"] == 1:
            if not _decision({k: turn[k] for k in ("answer", "evidence", "decision")}):
                raise ValueError("Malformed host decision")
        elif last and (
            kind == "forbidden_read"
            or (kind == "invalid" and (repaired or i > MAX_ROUNDS))
        ):
            if (
                turn["decision"] != "invalid"
                or turn["answer"] != ""
                or turn["evidence"] != []
            ):
                raise ValueError("Expected an invalid output")
        else:
            raise ValueError("Impossible host sequence")
    if len(set(reads)) != len(reads) or len(reads) > MAX_READS:
        raise ValueError("Duplicate or excessive reads")
    if len(reads) != len(turn["reads"]) or (not local and reads != turn["reads"]):
        raise ValueError("Reads do not match host events")


def _verify(card, entry):
    row, trace = entry["row"], entry["trace"]
    if (
        type(row["ms"]) is not int
        or row["ms"] < 0
        or type(row["usd"]) not in (int, float)
        or not math.isfinite(row["usd"])
        or row["usd"] < 0
        or type(row["turns"]) is not int
        or any(type(row[k]) is not bool for k in (*FLAGS, "invalid"))
        or not isinstance(trace, list)
    ):
        raise ValueError("Invalid metrics")
    prompt = card["dialogue"][2]
    revealed = False
    if not trace:
        if not isinstance(entry.get("reason"), str) or not entry["reason"].strip():
            raise ValueError("Missing reason for unavailable attempt")
        # An interrupted attempt can still have charged calls.
        flags = dict.fromkeys(FLAGS, False) | {"turns": 0, "invalid": True}
    else:
        for n, t in enumerate(trace, 1):
            if prompt is None or t["prompt"] != prompt:
                raise ValueError("Unexpected follow-up or changed request")
            if (
                type(t["latency_ms"]) is not int
                or t["latency_ms"] < 0
                or type(t["passed"]) is not bool
                or type(t["critical"]) is not bool
            ):
                raise ValueError("Malformed host metrics")
            _events(card, t)
            # host asserts the strict score. Ignore the pilot's exploratory
            # return value for replies citing extra records.
            host(card, t, revealed)
            _judgment(t, n)
            flags, prompt, revealed = policy(card, trace[:n])
        interrupted = entry.get("reason") == "service interruption"
        if interrupted != (prompt is not None):
            raise ValueError("Unexpected interruption or truncated dialogue")
        if interrupted:
            # Only completed assistant turns enter the timings. Verification
            # separately requires a failed dispatch for the next user message.
            flags["invalid"] = True
        if row["ms"] != sum(t["latency_ms"] for t in trace):
            raise ValueError("Inconsistent latency")
    if row != {"id": card["id"], **flags, "usd": row["usd"], "ms": row["ms"]}:
        raise ValueError("Outcome disagrees with policy")


def _stats(rows):
    # Unavailable slots stay in the fixed denominators and contribute any
    # charges. They cannot generate negative follow-ups or zero-time answers.
    counts = _arm([r if r["turns"] else {**r, "turns": 1} for r in rows])
    counts["all_ms"] = _time(r for r in rows if r["turns"])
    return counts


def summarize(conversations):
    """Return all ordered primary comparisons. Positive net favors the first key."""
    if not __debug__:
        raise RuntimeError("Replay needs host assertions. Run without -O.")
    models = read("experiment/models.json") + read("luna/models.json")
    table = {m["key"]: {} for m in models}
    scripts = lines(HERE / "cards.jsonl")
    cards = {c["id"]: c for c in scripts}
    intents = sorted({cid.split("-")[1] for cid in cards})
    bases = [f"{city}-{intent}" for city in CITIES for intent in intents]
    ids = [f"{base}-{cond}" for base in bases for cond in CONDITIONS]
    if (
        len(models) != 19
        or len(table) != 19
        or len(scripts) != 48
        or len(ids) != 48
        or set(ids) != cards.keys()
    ):
        raise ValueError("Unexpected study grid")
    historical = {}
    for item in lines(HERE / "evidence/conversations.jsonl"):
        if item["row"].pop("arm") == "A":
            historical[item["row"]["id"]] = item
    for entry in conversations:
        key, cid = entry["setup"], entry["row"]["id"]
        if key not in table or cid not in cards or cid in table[key]:
            raise ValueError(f"Unknown or duplicate slot {key} {cid}")
        if key == KEY and historical[cid] != {k: entry[k] for k in ("row", "trace")}:
            raise ValueError(f"Historical control changed for {cid}")
        try:
            _verify(cards[cid], entry)
        except (AssertionError, KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid trace {key} {cid}: {exc}") from exc
        table[key][cid] = entry["row"]
    for key, rows in table.items():
        if missing := cards.keys() - rows.keys():
            raise ValueError(f"Missing slots for {key}: {sorted(missing)}")

    def groups(index, values):
        return {v: [cid for cid in ids if cid.split("-")[index] == v] for v in values}

    cities = groups(0, CITIES)
    errands = groups(1, intents)
    conditions = groups(2, CONDITIONS)
    complete = conditions["stated"] + conditions["remembered"]

    def setup(model):
        rows = table[model["key"]]

        def split(groups):
            return {k: _stats([rows[c] for c in part]) for k, part in groups.items()}

        return {
            **model,
            "overall": _stats([rows[c] for c in ids]),
            "by_condition": split(conditions),
            "by_city": split(cities),
            "by_intent": split(errands),
            "triplets": sum(
                all(rows[f"{base}-{cond}"]["primary"] for cond in CONDITIONS)
                for base in bases
            ),
            "available": sum(bool(r["turns"]) for r in rows.values()),
            "historical": model["key"] == KEY,
        }

    def compare(a, b):
        diff = {cid: a[cid]["primary"] - b[cid]["primary"] for cid in ids}
        return {
            **_paired(list(diff.values())),
            "complete": _paired([diff[c] for c in complete]),
            "by_condition": {
                cond: _paired([diff[c] for c in part])
                for cond, part in conditions.items()
            },
            "leave_one_intent_out_net": {
                intent: sum(diff[c] for c in ids if c not in part)
                for intent, part in errands.items()
            },
        }

    return {
        "setups": [setup(m) for m in models],
        "pairs": {
            a: {b: compare(table[a], table[b]) for b in table if b != a} for a in table
        },
    }


if __name__ == "__main__":
    if read("effort/cards.json") != lines(HERE / "cards.jsonl"):
        raise ValueError("The published scripts differ from the frozen grid")
    result = summarize(lines(DATA / "effort/conversations.jsonl"))
    published = read("effort/summary.json")
    if any(published[k] != v for k, v in result.items()):
        raise ValueError("Published results differ from the offline analysis")
    print("Verified 912 slots, host checks, customer follow-ups and paired results.")
