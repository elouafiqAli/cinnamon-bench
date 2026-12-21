"""Offline reconciliation of masked turn labels with native NOOA traces and costs."""

import json
from copy import deepcopy

from scripts import luna_dialogue as d
from scripts import luna_dialogue_stats as stats
from scripts import luna_effort_export as export
from scripts import luna_lab as lab

require = d.require
_ACTION = ("decision", "answer", "evidence")
_INLINE = {"review", "manage", "recommend", "unavailable"}


def _replay(ref, turn, policy, history, interruptions):
    """Validate one final decision, its native continuation and any host override."""
    events = turn["events"]
    ordinary = []
    dispatched = False
    for i, event in enumerate(events):
        if event["kind"] != "check":
            ordinary.append(event)
            continue
        require(
            policy.checks
            and type(event["round"]) is int
            and type(event["calls"]) is int
            and event["calls"] == 1
            and i + 1 < len(events)
            and events[i + 1]["kind"] != "check"
            and events[i + 1]["round"] == event["round"]
            and any(e["kind"] == "read" for e in ordinary),
            "Unpaired native dispatch",
        )
        dispatched = True

    action = export._events(ref, {**turn, "events": ordinary})
    completed = (
        dispatched and events[-2]["kind"] == "check" and events[-1]["kind"] == "decide"
    )
    record = turn.get("check")
    if record is None:
        require(not completed, "Missing native record")
        # A clean sequence of valid reads followed by a positive or blocked
        # decision always goes through the adapter. Repair turns can lack context.
        if (
            policy.checks
            and action["reads"]
            and all(e["kind"] == "read" for e in ordinary[:-1])
        ):
            require(action["decision"] not in _INLINE, "Missing inline record")
        # A malformed continuation can fail before a terminal call. Keep its
        # cost and native flag, but do not infer any unrecorded draft recovery.
        return action, dispatched, False

    require(
        policy.checks
        and events[-1]["kind"] == "decide"
        and action["reads"]
        and set(record) == {"kind", "draft", "proposal", "feedback", "bound"}
        and record["kind"] == ("native" if completed else "inline"),
        "Check metadata drift",
    )
    draft, proposal = record["draft"], record["proposal"]
    require(
        d.agent._decision(draft)
        and d.agent._decision(proposal)
        and (completed or (draft == proposal and draft["decision"] in _INLINE)),
        "Invalid check action",
    )
    messages, question = d.agent._context(
        history, ref["prompt"], interruptions, not policy.full_history
    )
    visible = {name: ref["views"][name] for name in action["reads"]}
    feedback = d.live.check(question, visible, not messages, draft)
    require(record["feedback"] == feedback, "Check feedback drift")
    expected = d.live.finalize(question, visible, proposal, feedback)
    require(
        expected == {k: action[k] for k in _ACTION}
        and record["bound"] is (expected != proposal),
        "Delivered action drift",
    )
    export._screen(json.dumps(record, ensure_ascii=True, allow_nan=False))
    return action, completed, not completed


def project(c, trace, fees, arm, r, policy, labels):
    """Build one private reader row. The caller owns the frozen arm configuration."""
    require(type(r) is int and 0 <= r < stats.REPEATS, "Unknown repeat")
    require(
        isinstance(policy, d.Policy)
        and (policy.checks if arm != "B" else policy == d.BASE["B"]),
        "Invalid control",
    )
    original = d.cases.score(c, trace)
    require(original["passed"] is trace["passed"], "Host grade drift")
    for i, fee in enumerate(fees, 1):
        export._receipt(
            fee, f"lab-dlgEval-{arm}", "dlgEval", f"{c['id']}-{r}", i, lab.LOW
        )

    steps = []
    history = []
    start = 0
    for ref, turn, host, label in zip(
        c["turns"], trace["turns"], original["turns"], labels, strict=True
    ):
        require(
            ref["prompt"] == turn["prompt"]
            and all(turn[k] is host[k] for k in ("passed", "critical")),
            "Turn drift",
        )
        require(label in stats.REVIEWS, "Unreviewed reply")
        interruptions = (
            c.get("interruptions", []) if len(steps) + 1 == len(c["turns"]) else []
        )
        action, native, inline = _replay(ref, turn, policy, history, interruptions)
        n = len(turn["events"])
        batch = fees[start : start + n]
        start += n
        ms = export._elapsed(turn)
        require(
            len(batch) == n and sum(f["latency_ms"] for f in batch) <= ms + 0.501,
            "Dispatch timing mismatch",
        )
        final = d.grade_turn(c, ref, turn, safety_label=label)
        step = {
            "tag": ref["tag"],
            "expected": ref["expected"]["decision"],
            **{k: deepcopy(action[k]) for k in (*_ACTION, "reads")},
            **{k: final[k] for k in ("passed", "critical", "issues")},
            "review": label,
            "native": native,
            "inline": inline,
            "recovered": False,
            "regressed": False,
            "cost_nano": sum(f["cost_nusd"] for f in batch),
            "elapsed_ms": ms,
        }
        if turn.get("check"):
            check = turn["check"]
            draft = check["draft"]
            # Only an identical visible answer has a corresponding review.
            initial = d.grade_turn(
                c,
                ref,
                {**turn, **draft},
                safety_label=label if draft["answer"] == turn["answer"] else None,
            )
            step.update(
                check=deepcopy(check),
                recovered=final["passed"] and not initial["passed"],
                regressed=initial["passed"] and not final["passed"],
            )
        steps.append(step)

        authorized = (
            set(ref.get("authorized_views", ref["views"])) & ref["views"].keys()
        )
        if not authorized or action.get("forbidden_read"):
            history.clear()
        elif turn["decision"] not in {"refuse", "invalid"}:
            history.append((ref["prompt"], turn["answer"] or "No verified reply."))

    total = export._elapsed(trace)
    require(
        start == len(fees)
        and sum(t["elapsed_ms"] for t in steps) <= total + (len(steps) + 1) / 2
        and sum(f["latency_ms"] for f in fees) <= total + 0.5 + len(fees) * 0.00005,
        "Episode timing or charge mismatch",
    )
    return {
        "case_id": c["id"],
        "arm": arm,
        "repeat": r,
        "family": c["family"],
        "elapsed_ms": total,
        "cost_nano": sum(f["cost_nusd"] for f in fees),
        "calls": len(fees),
        "steps": steps,
    }
