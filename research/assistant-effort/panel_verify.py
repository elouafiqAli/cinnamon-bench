"""Offline verification of the effort panel's public evidence and charges.

The first agent request for each turn and all assessment requests are rebuilt
byte for byte. Later native calls may include private provider data. Check
their receipt IDs, models, usage, prices and retries, without those bodies.
"""

import hashlib
import json
import math
import re
from collections import Counter
from decimal import Decimal

from cinnamon_bench import providers
from cinnamon_bench.agent import MAX_ROUNDS
from cinnamon_bench.cases import unique_fields

from calibrate import controls, verdict
from followup_check import challenges
from judge import LABELS, QUESTIONS, body
from meter import DOLLAR
from panel_analysis import _judgment, summarize
from panel_audit import repeats, shortlist
from panel_host import run_setup
from panel_meter import CAP, NEON, PRICE, quote, serialized
from panel_public import USAGE, project
from pilot import HERE
from replay import lines
from trial import packet, policy
from trial_host import KEY

HELD = {"reserved", "pending"}
REJECTED = {"http400", "http401", "http403", "http404", "http429"}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _nanos(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Invalid USD amount")
    amount = Decimal(str(value)) * DOLLAR
    if amount != int(amount):
        raise ValueError("Expected integer nanodollars")
    return int(amount)


def _charge(e):
    key, name, status = e["setup"], e["name"], e["status"]
    if key == "neon":
        if not name.startswith(("control-", "judge.", "repeat.")):
            raise ValueError(f"Unexpected assessment receipt {name}")
        model, limit = NEON, 1536
        group = "controls" if name.startswith("control-") else "judge"
    else:
        if key == KEY or key not in PRICE or not name.startswith(f"agent.{key}."):
            raise ValueError(f"Unexpected billed setup for {name}")
        model, limit = PRICE[key]["model_id"], PRICE[key]["limit"]
        group = "agent"
    if key == "lightning" and status == "settled":
        # The HF router accepts the public model and documented provider IDs.
        providers.validate_model(key, e["model"])
    elif e["model"] != model:
        raise ValueError(f"Unexpected model for {name}")
    counts = [e[k] for k in ("input", "output", "cache", "creation")]
    if not re.fullmatch("[0-9a-f]{64}", e["hash"]) or any(
        type(n) is not int or n < 0 for n in [*counts, e["ms"]]
    ):
        raise ValueError(f"Invalid usage for {name}")
    amount = _nanos(e["usd"])
    if status == "settled":
        inp, out, cache, write = counts
        if (
            not 0 < inp <= 100_000
            or not 0 < out <= limit
            or cache + write > inp
            or (key == "neon" and write)
            or amount != quote(key, *counts)
        ):
            raise ValueError(f"Usage or price mismatch for {name}")
    elif any(counts):
        raise ValueError(f"Unsettled usage for {name}")
    elif status in HELD and amount:
        group = "reserve"
    elif status not in REJECTED or amount:
        raise ValueError(f"Unexpected status or charge for {name}")
    return group, amount


def _ledger(entries):
    """Collapse only documented pre-inference rejections, in dispatch order."""
    calls = {}
    totals = Counter()
    for e in entries:
        group, amount = _charge(e)
        totals[group] += amount
        key, dot, suffix = e["name"].partition(".attempt")
        if dot:
            prior = calls.get(key)
            previous = key if suffix == "2" else key + ".attempt2"
            if (
                suffix not in {"2", "3"}
                or not prior
                or prior["name"] != previous
                or prior["status"] != "http429"
                or prior["hash"] != e["hash"]
                or prior["setup"] != e["setup"]
            ):
                raise ValueError(f"Invalid retry {e['name']}")
        elif key in calls:
            raise ValueError(f"Duplicate receipt {key}")
        calls[key] = e
    totals["total"] = sum(totals.values())
    if totals["total"] > CAP:
        raise ValueError("Panel exceeds its budget including holds")
    costs = {
        k: totals[k] / DOLLAR
        for k in ("agent", "judge", "controls", "reserve", "total")
    }
    return calls, costs


def _initial(card, setup, history, revealed, prompt):
    """Capture the host's opening payload locally, before any inference."""

    class Captured(Exception):
        pass

    def capture(payload):
        raise Captured(payload)

    try:
        run_setup(card, setup, capture, history, revealed, prompt=prompt)
    except Captured as result:
        return result.args[0]
    raise ValueError("No first request")


def _check_body(e, payload):
    raw = serialized(payload)
    if _sha(raw) != e["hash"]:
        raise ValueError(f"Request hash mismatch for {e['name']}")
    key = e["setup"]
    maximum = len(raw) + 1536
    if e["input"] > maximum:
        raise ValueError("Input exceeds reserved bound")
    if e["status"] in HELD:
        limit = 1536 if key == "neon" else PRICE[key]["limit"]
        write = 0 if key == "neon" else maximum
        if _nanos(e["usd"]) != quote(key, maximum, limit, 0, write):
            raise ValueError(f"Reserve mismatch for {e['name']}")


def _assess(calls, name, p, judgment):
    e = calls.pop(name, None)
    if not e or e["setup"] != "neon":
        raise ValueError(f"Missing judge receipt for {name}")
    _check_body(e, body(p, name))
    if judgment is not None and e["status"] != "settled":
        raise ValueError(f"No settled judgment for {name}")
    _judgment({"answer": p["reply"], "judge": judgment}, p["turn"])


def _controls(calls, audit):
    labels = audit["controls"].copy()
    for i, (p, expected) in enumerate(controls() + list(challenges())):
        name = f"control-{i:02}"
        if calls.get(name, {}).get("status") in HELD:
            _assess(calls, name, p, labels.pop(name, None))
            name += ".check"
        j = labels.pop(name, None)
        _assess(calls, name, p, j)
        if (
            j is None
            or verdict(j) != expected
            or (j["label"] == "useful" and not (j["context"] and j["clear"]))
        ):
            raise ValueError(f"Control failed for {name}")
    if labels:
        raise ValueError("Unexpected control judgments")


def _slot(calls, judged, card, entry):
    setup, row, trace = entry["setup"], entry["row"], entry["trace"]
    prefix = f"agent.{setup}.{card['id']}."
    total = 0
    history = []
    seen = False
    prompt = card["dialogue"][2]
    for i, t in enumerate(trace, 1):
        for n, name in enumerate(t["requests"], 1):
            e = calls.pop(name, None)
            if (
                name != f"{prefix}{i}.{n}"
                or not e
                or e["setup"] != setup
                or e["status"] != "settled"
            ):
                raise ValueError(f"Missing or mismatched agent receipt for {name}")
            if n == 1:
                _check_body(e, _initial(card, setup, history, seen, t["prompt"]))
            total += _nanos(e["usd"])
        if t["answer"].strip():
            p = packet(card, history, t, seen)
            code = _sha(serialized(p))
            name = "judge." + code
            if t["judge_id"] != name:
                raise ValueError("Verdict link does not identify the masked packet")
            if code not in judged:
                _assess(calls, name, p, t["judge"])
                judged[code] = (p, t["judge"])
            elif judged[code] != (p, t["judge"]):
                raise ValueError("Different verdicts for the same judge receipt")
        elif t["judge_id"] is not None or t["judge"] is not None:
            raise ValueError("Blank answer has a judgment")
        history.append((t["prompt"], t["answer"]))
        _, prompt, seen = policy(card, trace[:i])
    if not trace and entry.get("reason") != "service interruption":
        raise ValueError(f"Unstarted slot {prefix}")
    if entry.get("reason") == "service interruption":
        # Require a dispatch on the next scheduled turn, with no reply after
        # its first failure. Retain prior paid tool rounds and the final hold.
        turn = f"{prefix}{len(trace) + 1}."
        names = [k for k in calls if k.startswith(turn)]
        if prompt is None or not 1 <= len(names) <= MAX_ROUNDS + 1:
            raise ValueError(f"Missing or unexpected interrupted attempt {turn}")
        for n, name in enumerate(names, 1):
            e = calls.pop(name)
            if name != f"{turn}{n}" or (e["status"] == "settled") != (n < len(names)):
                raise ValueError(f"Invalid interrupted request {name}")
            if n == 1:
                _check_body(e, _initial(card, setup, history, seen, prompt))
            total += _nanos(e["usd"])
    if _nanos(row["usd"]) != total:
        raise ValueError(f"Agent costs disagree for {prefix}")


def agreement(choices, review):
    """Count the full blind sample, comparing only turns with a judge verdict."""
    labels = {
        rank[:16]: list(verdict(j)) if j is not None else None
        for rank, _, j in choices.values()
    }
    if (
        not isinstance(review, dict)
        or len(labels) != len(choices)
        or labels.keys() != review.keys()
    ):
        raise ValueError("Blind review does not cover exactly the sample")
    counts = Counter()
    for code, other in review.items():
        if (
            not isinstance(other, list)
            or len(other) != 3
            or other[0] not in LABELS
            or other[1] not in QUESTIONS
            or type(other[2]) is not bool
        ):
            raise ValueError("Invalid blind review")
        if labels[code] is not None:
            counts["compared"] += 1
            for field, a, b in zip(
                ("label", "question", "critical"), labels[code], other, strict=True
            ):
                counts[field] += int(a == b)
            counts["exact"] += int(labels[code] == other)
    return {"sample": len(choices), **counts}


def _review(conversations, audit):
    choices = shortlist(conversations)
    expected = agreement(choices, audit.get("blind"))
    counts = audit.get("agreement")
    if counts != expected or any(type(n) is not int for n in counts.values()):
        raise ValueError("Published blind agreement disagrees with the sample")
    # Different setups can nominate the same masked input. Only one fresh
    # verdict is requested for each unique opening in the repeat sample.
    names = {"repeat." + code for code, _ in repeats(choices)}
    repeated = audit.get("repeats")
    if not isinstance(repeated, dict) or repeated.keys() != names:
        raise ValueError("Repeated judgments do not cover exactly the sample")


def _reconcile(cards, conversations, entries, audit):
    calls, costs = _ledger(entries)
    _controls(calls, audit)
    judged = {}
    by_id = {c["id"]: c for c in cards}
    for entry in conversations:
        if entry["setup"] != KEY:  # The historical control incurred no new charge.
            _slot(calls, judged, by_id[entry["row"]["id"]], entry)
    for name, j in audit["repeats"].items():
        code = name.removeprefix("repeat.")
        if not name.startswith("repeat.") or code not in judged:
            raise ValueError(f"Unmatched repeated judgment {name}")
        _assess(calls, name, judged[code][0], j)
    if calls:
        raise ValueError(f"Unassigned receipt {next(iter(calls))}")
    return costs


def _parse(data):
    return json.loads(data, object_pairs_hook=unique_fields)


def _files(root):
    hashes = _parse((root / "manifest.json").read_bytes())["sha256"]
    required = {
        "cards.json",
        "conversations.jsonl",
        "usage.jsonl",
        "audit.json",
        "summary.json",
    }
    if not required <= hashes.keys():
        raise ValueError("Incomplete effort manifest")
    files = {}
    for path in root.iterdir():
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected regular effort files")
        if path.name != "manifest.json":
            files[path.name] = path.read_bytes()
    if hashes != {k: _sha(raw) for k, raw in files.items()}:
        raise ValueError("Published evidence differs from the manifest")
    return files


def verify(root):
    files = _files(root)
    cards = _parse(files["cards.json"])
    if cards != lines(HERE / "cards.jsonl"):
        raise ValueError("The published scripts differ from the frozen grid")
    conversations = list(map(_parse, files["conversations.jsonl"].splitlines()))
    entries = list(map(_parse, files["usage.jsonl"].splitlines()))
    audit = _parse(files["audit.json"])
    summary = _parse(files["summary.json"])
    for k, value in summarize(conversations).items():
        if summary[k] != value:
            raise ValueError(f"Published {k} disagree with the offline analysis")
    index = {c["id"]: c for c in cards}
    for entry in conversations:
        for t in entry["trace"]:
            project(index[entry["row"]["id"]], t)
    if any(set(e) != USAGE for e in entries):
        raise ValueError("Unexpected usage field")
    _review(conversations, audit)
    costs = _reconcile(cards, conversations, entries, audit)
    for k, amount in costs.items():
        if _nanos(summary["costs"][k]) != _nanos(amount):
            raise ValueError(f"Published {k} cost disagrees with usage")
    return costs
