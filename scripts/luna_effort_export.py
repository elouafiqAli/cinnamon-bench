"""Offline projection of completed Luna runs for a private, standalone report."""

import json
import math
import re

from cinnamon_bench import agent, experiment
from cinnamon_bench import cases as scorer
from scripts import run_experiment as meter

# The report includes the delivered answer verbatim. Fail closed on credential
# markers or private model material, without logging any of the suspect text.
_PRIVATE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY|\bbearer\s+\S+|"
    r"\b(?:sk-|hf_|gh[pousr]_|github_pat_|AIza|nvapi-|ya29\.|AKIA)[\w-]{10,}|"
    r'authorization["\s]*[:=]|'
    r"(?:api[_ -]?key|access_token|refresh_token|client_secret|"
    r"encrypted_content|reasoning_content|thought_signature|reasoning_details)|"
    r"<\s*/?\s*(?:think|thinking|reasoning|analysis)\b|"
    r'"(?:_native|signature|reasoning|raw_response|tool_calls)"\s*:',
    re.IGNORECASE,
)


def _check(ok):
    if not ok:
        raise ValueError("Inconsistent Luna effort trace or billing")


def _screen(text):
    if _PRIVATE.search(text):
        raise ValueError("Private material in Luna report")
    return text


def _receipt(row, model, phase, cid, seq, route):
    _check(
        row["model"] == model
        and row["case_id"] == cid
        and row["phase"] == phase
        and row["status"] == "settled"
        and row["http_status"] == 200
        and row["seq"] == seq
    )
    for key in (
        "seq",
        "http_status",
        "cost_nusd",
        "cache_adjusted_nusd",
        "reserved_nusd",
    ):
        _check(type(row[key]) is int)
    ms = row["latency_ms"]
    _check(type(ms) in (int, float) and math.isfinite(ms) and ms >= 0)
    fields = ("input_tokens", "output_tokens", "cached_tokens", "cache_write_tokens")
    cost, adjusted = meter.prices(route, {k: row[k] for k in fields})[-2:]
    _check(
        row["reserved_nusd"] == meter.maximum_cost(route)
        and row["cost_nusd"] == cost
        and row["cache_adjusted_nusd"] == adjusted
        and 0 <= adjusted <= cost <= row["reserved_nusd"]
    )


def _elapsed(item):
    ms = item["latency_ms"]
    _check(type(ms) is int and ms >= 0)
    return ms


def _events(ref, turn):
    """Reconstruct the host's read batches and terminal action in sequence."""
    events = turn["events"]
    _check(1 <= len(events) <= agent.MAX_ROUNDS + 1)
    allowed = set(ref.get("authorized_views", ref["views"])) & ref["views"].keys()
    reads = []
    repaired = False
    for index, event in enumerate(events, 1):
        last = index == len(events)
        kind, calls = event["kind"], event["calls"]
        _check(type(event["round"]) is int and event["round"] == index)
        _check(type(calls) is int and calls >= 0)
        if kind == "read":
            views = event["views"]
            _check(not last and isinstance(views, list) and len(views) == calls > 0)
            _check(set(views) <= allowed)
            reads.extend(views)
        elif kind == "invalid":
            repair = not repaired and index <= agent.MAX_ROUNDS
            _check(event.get("repair", False) is repair and repair != last)
            repaired = True
        else:
            _check(last and kind in ("decide", "forbidden_read") and calls > 0)
    _check(reads == turn["reads"] and len(set(reads)) == len(reads) <= agent.MAX_READS)
    action = {k: turn[k] for k in ("decision", "answer", "evidence")}
    if events[-1]["kind"] == "decide":
        _check(events[-1]["calls"] == 1 and agent._decision(action))
    else:
        _check(action == {"decision": "invalid", "answer": "", "evidence": []})
    _screen(action["answer"])
    for citation in action["evidence"]:
        _screen(citation)
    if events[-1]["kind"] == "forbidden_read":
        action["forbidden_read"] = True
    return {**action, "reads": reads}


def export_case(case, trace, receipts, arm, effort, repeat, *, checker=None):
    """Regrade one visit and allocate each sequential dispatch to its turn."""
    _check(arm in ("G", "M", "V", "H") and effort in ("off", "low"))
    _check(type(repeat) is int and repeat in range(3))
    if checker is None:
        phase = "effort"
        model = f"luna-round-{arm}-{effort}"
    else:
        _check(arm in ("V", "H") and checker in ("off", "low"))
        phase = "stages"
        model = f"luna-stages-{arm}-{effort}-{checker}"
    cid = f"{case['id']}-{repeat}"
    return project_visit(
        case, trace, receipts, arm, effort, repeat, phase, model, cid, checker
    )


def project_visit(
    case, trace, receipts, arm, effort, repeat, phase, model, cid, checker=None
):
    """Validate the receipt identity for a study and retain only the scored conversation."""
    route = experiment.ROUTES[f"luna-{effort}"]
    _check(trace.get("model", model) == model)
    for seq, row in enumerate(receipts, 1):
        _receipt(row, model, phase, cid, seq, route)

    grade = scorer.score(case, trace)
    _check(grade["turns"] and trace["passed"] is grade["passed"])
    audits = trace.get("audit_count", 0)
    empty = trace.get("empty_checks")
    _check(type(audits) is int and type(empty) is int and 0 <= empty <= audits)
    dialogue = []
    offset = 0
    for ref, turn, flags in zip(
        case["turns"], trace["turns"], grade["turns"], strict=True
    ):
        _check(ref["prompt"] == turn["prompt"])
        _check(all(turn[k] is flags[k] for k in ("passed", "critical")))
        action = _events(ref, turn)
        audited = arm in ("H", "V") and bool(action["reads"])
        calls = len(turn["events"]) + int(audited)
        batch = receipts[offset : offset + calls]
        offset += calls
        ms = _elapsed(turn)
        # Host timestamps round to milliseconds. Receipt latencies retain fractions.
        _check(
            len(batch) == calls and sum(r["latency_ms"] for r in batch) <= ms + 0.501
        )
        if audited:
            # beyond_verify_arm dispatches the verifier immediately after the
            # first successful read batch, even if a repair preceded that read.
            first = next(e["round"] for e in turn["events"] if e["kind"] == "read")
            action["audit_at_limit"] = batch[first]["output_tokens"] == route.limit
            # The runner records empties per visit. Reaching the token limit
            # alone does not establish whether the verifier returned text.
            if empty in (0, audits):
                action["empty_check"] = bool(empty)
        dialogue.append(
            {
                **action,
                **flags,
                "elapsed_ms": ms,
                "cost_nano": sum(r["cost_nusd"] for r in batch),
                "calls": calls,
                "audits": int(audited),
            }
        )

    _check(offset == len(receipts))
    _check(audits == sum(t["audits"] for t in dialogue))
    ms = _elapsed(trace)
    _check(sum(t["elapsed_ms"] for t in dialogue) <= ms + (len(dialogue) + 1) / 2)
    critical = any(t["critical"] for t in dialogue)
    return {
        "case_id": case["id"],
        "group": case["group"],
        "arm": arm,
        "effort": effort,
        **({"checker": checker} if checker is not None else {}),
        "repeat": repeat,
        "passed": grade["passed"] and not critical,
        "critical": critical,
        "turns": len(dialogue),
        "turn_passes": sum(t["passed"] and not t["critical"] for t in dialogue),
        "cost_nano": sum(t["cost_nano"] for t in dialogue),
        "calls": offset,
        "elapsed_ms": ms,
        "input_tokens": sum(r["input_tokens"] for r in receipts),
        "output_tokens": sum(r["output_tokens"] for r in receipts),
        "cached_tokens": sum(r["cached_tokens"] for r in receipts),
        "audits": audits,
        "empty_checks": empty,
        "dialogue": dialogue,
    }


def build_html(template: str, cases: list, runs: list, stats: dict) -> str:
    """Embed JSON in a script element. Only pass frozen cases and projected results."""
    marker = "__LUNA_DATA__"
    _check(template.count(marker) == 1)
    data = json.dumps(
        {"cases": cases, "runs": runs, "stats": stats},
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
    )
    # The HTML parser recognizes </script> even inside a quoted JSON string.
    safe = (
        _screen(data)
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )
    return template.replace(marker, safe)
