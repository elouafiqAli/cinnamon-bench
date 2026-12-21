"""Experimental opt-in NOOA callback for the frozen Luna checks.

Supply a synchronous model callback and, optionally, the luna_precision_policy,
luna_confirm_policy or luna_stress_policy module. The host owns reads, repairs,
permissions and dialogue history. This adapter has no episode or billing state.
"""

from copy import deepcopy

from cinnamon_bench import agent, experiment, providers
from scripts import luna_evidence_policy
from scripts.luna_precision_policy import COMPACT


def _visible(messages):
    """Accept one visible question followed only by complete host read batches."""
    if len(messages) < 4 or not all(isinstance(m, dict) for m in messages):
        return None
    system, question, *history = messages
    prompt = question.get("content")
    if (
        system.get("role") != "system"
        or question.get("role") != "user"
        or not isinstance(prompt, str)
        or not prompt.strip()
    ):
        return None
    views = {}
    ids = set()
    pending = iter(history)
    for message in pending:
        reads = agent._calls(message)
        if not reads:
            return None  # Includes prior delivered answers and repair prompts.
        for read in reads:
            args = agent._arguments(read)
            result = next(pending, {})
            if (
                read.name != "read"
                or set(args) != {"view"}
                or result.get("role") != "tool"
                or result.get("tool_call_id") != read.id
                or not isinstance(result.get("content"), str)
            ):
                return None
            try:
                payload = providers._object(result["content"])
            except (ValueError, TypeError, RecursionError):
                return None
            view = payload.get("view")
            rows = payload.get("rows")
            if (
                set(payload) != {"view", "rows"}
                or view != args["view"]
                or view not in ("search", "availability", "trip", "my_reservations")
                or view in views
                or not isinstance(rows, list)
            ):
                return None
            for row in rows:
                key = row.get("id") if isinstance(row, dict) else None
                if not isinstance(key, str) or not key.strip() or key in ids:
                    return None
                ids.add(key)
            views[view] = rows
    return prompt, views, ids


def adapter(call, *, policy=None, compact=True, on_edit=None):
    """Return generate(messages, tools) for cinnamon_bench.agent.play.

    compact=False selects B. The compact request is L. With policy=None both
    leave normalized decisions alone. on_edit(reason) runs only on a rewrite.
    Like NOOA, this sees no earlier turns following a host history reset.
    """

    def generate(messages, tools):
        # Snapshot the original data before any request augmentation or transport.
        context = _visible(messages) if policy is not None else None
        request = (
            luna_evidence_policy.request(messages, tools, COMPACT)
            if compact
            else experiment.revised(messages, tools)
        )
        reply = call(*request)
        if not isinstance(reply, dict) or len(agent._calls(reply)) != 1:
            return reply
        # normalize mutates the function. Preserve the provider's raw draft.
        try:
            reply = experiment.normalize(deepcopy(reply))
        except (ValueError, RecursionError):
            # e.g. non-finite arguments that cannot be re-encoded as JSON.
            return reply
        fn = reply["tool_calls"][0]["function"]
        if context is None or fn["name"] != "decide":
            return reply
        prompt, views, ids = context
        draft = providers._object(fn["arguments"])
        if (
            not agent._decision(draft)
            or not draft["evidence"]
            or not set(draft["evidence"]) <= ids
        ):
            return reply
        served, reason = policy.finalize(prompt, views, draft)
        if (
            not reason
            or served == draft
            or not isinstance(served, dict)
            or not agent._decision(served)
            or not served["evidence"]
            or not set(served["evidence"]) <= ids
        ):
            return reply
        fn["arguments"] = providers._json(served)
        if on_edit is not None:
            on_edit(reason)
        return reply

    return generate
