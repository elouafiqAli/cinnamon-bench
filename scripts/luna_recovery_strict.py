"""Opt-in NOOA serving wrapper. Reject out-of-contract model calls before dispatch."""

from copy import deepcopy

from cinnamon_bench import agent, experiment
from scripts import luna_recovery_agent as live


class ProtocolError(ValueError):
    """Stop the request. Do not replay an invalid batch with broader tools."""


def _validate(reply, offered):
    calls = agent._calls(reply) if isinstance(reply, dict) else []
    if not calls:
        raise ProtocolError("Expected a native tool response")
    schemas = {t["function"]["name"]: t["function"]["parameters"] for t in offered}
    views = set()
    for action in calls:
        spec = schemas.get(action.name)
        if spec is None:
            raise ProtocolError("Tool was not offered on this dispatch")
        args = agent._arguments(action)
        # All fields are mandatory on the NOOA read, check and terminal schemas.
        if args.keys() != spec["properties"].keys():
            raise ProtocolError("Unexpected tool arguments")
        if action.name == "read":
            view = args["view"]
            if (
                not isinstance(view, str)
                or view not in spec["properties"]["view"]["enum"]
                or view in views
            ):
                raise ProtocolError("View is unavailable or repeated")
            views.add(view)
            continue
        if len(calls) != 1:
            raise ProtocolError("Check and final actions must be called alone")
        if action.name in experiment.ACTIONS:
            args = {
                "decision": experiment.ACTIONS[action.name][0],
                "evidence": [],
                **args,
            }
        elif action.name != "check":
            raise ProtocolError("Unsupported action")
        if not agent._decision(args):
            raise ProtocolError("Invalid decision payload")


def adapter(call, suffix=""):
    """Return a synchronous generate(messages, tools) for cinnamon_bench.agent.play.

    Use the compiled suffix verbatim. The host retains authorization checks.
    Each model response is validated against that specific dispatch, including
    the terminal-only dispatch after check. ProtocolError aborts the request.
    """
    if not isinstance(suffix, str):
        raise TypeError("A compiled policy suffix must be text")

    def guarded(messages, offered):
        # Isolate the validator's capability list from transport mutation.
        reply = call(deepcopy(messages), deepcopy(offered))
        _validate(reply, offered)
        # Normalizing a terminal mutates its function. Preserve the raw message.
        return deepcopy(reply)

    def generate(messages, tools):
        # Keep each invocation stateless and discard the research-only log.
        return live.adapter(guarded, suffix, [])(messages, tools)

    return generate
