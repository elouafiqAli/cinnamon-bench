"""Offline reconstruction of the agent interface from the dialogue reader projection.

Calls only local renderers. The actual tool names and schemas come from the
same adapters that served Luna. With optional event metadata we can also
show the menu at every dispatch. No raw provider envelopes are exported.
"""

import json

from scripts import luna_dialogue as d

# The repair text lives inside _ReadOnly.execute. Exercise it against the live
# offline harness in tests to catch changes to the wording.
_REPAIR = "Invalid call. Use only listed unread views, or decide alone with decision, evidence and answer."
_VIEWS = ("availability", "my_reservations", "search", "trip")


def _names(tools):
    return [tool["function"]["name"] for tool in tools]


def catalog():
    """Return the union of the exposed Luna function schemas, grouped by name."""
    # 'decide' is NOOA's internal action. The model sees seven distinct verbs.
    _, first = d.experiment.revised([], d.agent._tools(_VIEWS))
    body = d.lab.wire.payload("low", [], [*first, d.live.CHECK])
    return {
        "tools": {tool["name"]: tool for tool in body["tools"]},
        "decisions": dict(d.live.ALLOWED),
        "terminals": _names(d.experiment.TERMINALS),
        "views": list(_VIEWS),
        "hint": d.evidence._HINT,
        "protocol": d.live.PROTOCOL,
        "contract": d.CONTRACT,
        "astra_rules": d.experiment.RULES,
        "astra_city": d.experiment.CITY,
        "risk_pattern": d.live.RISK.pattern,
        "history_pairs": d.agent.WINDOW // 2,
        "max_reads": d.agent.MAX_READS,
        "max_rounds": d.agent.MAX_ROUNDS,
        "model": body["model"],
        "effort": body["reasoning"]["effort"],
        "limit": body["max_output_tokens"],
        "repair": _REPAIR,
        "tool_choice": body["tool_choice"],
        "caveats": [
            "The catalog combines functions from different stages. Each read removes that view from the menu. Permissions are enforced separately.",
            "User text and retained messages are reconstructed from the recorded dialogue. Menus follow recorded event order when supplied. Without events only normal stage menus are available. Provider envelopes and retry timing are excluded.",
            "The risk pattern also scans the memory wrapper. Its word “order” matches even when the current and folded requests have no risk keywords.",
            "A risk match only restricts the menu on checked setups after a read. An inline check adds no model call. A native check leads to a final menu of seven actions.",
            "On repair, the host sends an extra user message for an empty batch or a tool error for a malformed call. Either can reopen the terminal menu.",
            "Candidate pairs are computed from current records. When present they accompany the last read and add a hint to the system instructions.",
        ],
    }


def _menu(messages, available, checks, repair=None):
    """Capture what the actual adapter would offer without requesting a model."""
    observed = []

    def inspect(inputs, tools):
        pairs = []
        if inputs[0]["content"].endswith(d.evidence._HINT):
            for m in reversed(inputs):
                if m["role"] == "user":
                    break
                if m["role"] == "tool":
                    pairs = json.loads(m["content"]).get("candidate_pairs", [])
                    if pairs:
                        break
            d.require(pairs, "Unexpected evidence hint")
        observed.append(
            {
                "tools": _names(tools),
                "views": sorted(available),
                "candidate_pairs": pairs,
                "hint": bool(pairs),
                "repair": repair,
            }
        )
        # No action. We need only the arguments delivered to this callback.
        return {"role": "assistant", "content": ""}

    tools = d.agent._tools(available)
    if checks:
        d.live.adapter(inspect, "", [])(messages, tools)
    else:
        inspect(*d.experiment.revised(messages, tools))
    return observed[0]


def _read(turn, view):
    return {
        "role": "tool",
        "content": json.dumps(
            {"view": view, "rows": turn["views"][view]},
            ensure_ascii=False,
            sort_keys=True,
        ),
    }


def _dispatches(turn, step, user, checks):
    messages = [{"role": "user", "content": user}]
    remaining = set(turn["views"])
    reads = step["reads"]
    terminals = _names(d.experiment.TERMINALS)
    menus = []
    events = step.get("events")
    if events:
        after_index = None
        seen = []
        repair = None
        next_is_terminal = False
        for event in events:
            if next_is_terminal:
                # A check and its continuation share a NOOA host round.
                menu = {**menus[-1], "tools": terminals, "views": []}
            else:
                eligible = (
                    remaining
                    if event["round"] <= d.agent.MAX_ROUNDS
                    and len(seen) < d.agent.MAX_READS
                    else set()
                )
                menu = _menu(messages, eligible, checks, repair)
            menus.append(menu)
            kind = event["kind"]
            next_is_terminal = kind == "check"
            if next_is_terminal:
                d.require(
                    checks and seen and "check" in menu["tools"],
                    "Inconsistent check dispatch",
                )
            elif kind == "read":
                for view in event["views"]:
                    d.require(
                        view in menu["views"] and view in remaining, "Ineligible read"
                    )
                    remaining.remove(view)
                    seen.append(view)
                    messages.append(_read(turn, view))
                # The next menu was offered after this read batch, before
                # any further check, failed request or repair.
                after_index = len(menus)
            elif kind == "invalid" and event.get("repair"):
                if event["calls"]:
                    repair = "tool"
                    messages.append(
                        {"role": repair, "content": json.dumps({"error": _REPAIR})}
                    )
                else:
                    repair = "user"
                    messages.append({"role": repair, "content": _REPAIR})
        d.require(
            seen == reads
            and not next_is_terminal
            and (after_index is None or after_index < len(menus))
            and any(e["kind"] == "check" for e in events) == step["native"],
            "Inconsistent recorded events",
        )
        first = menus[0]
        after = menus[after_index] if after_index is not None else None
    else:
        first = _menu(messages, remaining, checks)
        for view in reads:
            messages.append(_read(turn, view))
            remaining.remove(view)
        after = _menu(messages, remaining, checks) if reads else None
    return {
        "first": first["tools"],
        "after_reads": after["tools"] if after else [],
        "after_check": terminals if step["native"] else [],
        "hint": bool(after and after["hint"]),
        "candidate_pairs": after["candidate_pairs"] if after else [],
        "remaining": sorted(remaining),
        "menus": menus,
    }


def reconstruct(case, run, policy):
    """Rebuild per-turn context. Indices refer to the original zero-based turns."""
    d.require(
        run["case_id"] == case["id"] and not case.get("interruptions"),
        "Mismatched or interrupted dialogue",
    )
    d.require(
        isinstance(policy, d.Policy)
        and (policy.checks if run["arm"] != "B" else policy == d.BASE["B"]),
        "Unexpected control",
    )
    history = []
    indices = []
    result = []
    for i, (turn, step) in enumerate(zip(case["turns"], run["steps"], strict=True)):
        retained, user = d.agent._context(
            history, turn["prompt"], [], bounded=not policy.full_history
        )
        cutoff = len(indices) - len(retained)
        views = set(turn["views"])
        reads = step["reads"]
        d.require(
            views <= set(_VIEWS)
            and set(reads) <= views
            and len(reads) == len(set(reads)) <= d.agent.MAX_READS,
            "Unknown or repeated view",
        )
        match = d.live.RISK.search(user)
        current = d.live.RISK.search(turn["prompt"])
        source = None
        if match:
            source = (
                "current"
                if match.start() >= len(user) - len(turn["prompt"])
                else ("wrapper" if match.start() < user.index("[") else "folded")
            )
        forbidden = (
            step["decision"] == "invalid" and "critical_structure" in step["issues"]
        )
        reset = forbidden or not (set(turn.get("authorized_views", views)) & views)
        result.append(
            {
                "history": indices[cutoff:],
                "folded": indices[:cutoff],
                "user": user,
                "risk": bool(match),
                "trigger": match[0] if match else None,
                "trigger_source": source,
                "current_risk": bool(current),
                "folded_risk": any(
                    d.live.RISK.search(prompt) for prompt, _ in history[:cutoff]
                ),
                **_dispatches(turn, step, user, policy.checks),
                "reset": reset,
            }
        )
        if reset:
            history.clear()
            indices.clear()
        elif step["decision"] not in {"refuse", "invalid"}:
            history.append((turn["prompt"], step["answer"] or "No verified reply."))
            indices.append(i)
    return result
