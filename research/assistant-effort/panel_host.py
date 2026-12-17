"""Run one frozen card through a released agent setup. No network or metering."""

from pathlib import Path
from tempfile import TemporaryDirectory

from cinnamon_bench import agent, experiment, local_agent, providers
from scripts.build_local import database

from trial_host import _snapshot, _sources, fixture


def run_setup(card, setup, generate, previous=(), revealed=False, *, prompt=None):
    """Run one scored turn. generate(body) returns validated raw provider JSON.

    previous holds only completed (user, delivered answer) pairs. A fresh NOOA
    session owns each turn, including any repairs and native tool-call state.
    """
    route = experiment.ROUTES.get(setup)
    if route is None and setup not in providers.MODELS:
        raise ValueError("Unknown setup")
    if setup == "haiku" and providers._HAIKU_PROVIDER != "anthropic":
        raise ValueError("Start with CINNAMON_HAIKU_PROVIDER=anthropic")
    if previous and prompt is None:
        raise ValueError("A follow-up needs a user message")
    prior, acknowledgment, request = card["dialogue"]
    history = [
        {"role": role, "content": text}
        for user, answer in [(prior, acknowledgment), *previous]
        for role, text in (("user", user), ("assistant", answer))
    ]

    def invoke(messages, tools):
        # Keep NOOA's system message first, including on the Chat and Responses
        # transports. Retain native assistant objects within this tool loop.
        system, *current = messages
        if system["role"] != "system":
            raise ValueError("Missing system prompt")
        inputs = [system, *history, *current]
        if route is None:
            raw = generate(providers.payload(setup, inputs, tools))
            return providers._assistant(setup, raw, len(inputs))

        raw = generate(experiment.payload(setup, inputs, tools))
        reply = providers._assistant(route.adapter, raw, len(inputs))
        if reply.get("tool_calls"):
            if route.adapter == "haiku":
                reply._native = raw["content"]
            elif route.adapter == "luna" and route.effort != "none":
                reply._native = raw["output"]
        return experiment.normalize(reply)

    case, source, _, _ = _snapshot(card)
    key = fixture(card, revealed)
    turn = {
        **source,
        "prompt": request if prompt is None else prompt,
        "expected": {k: key[k] for k in ("decision", "evidence")},
        "required_reads": key["required_reads"],
        "reference": key["reference"],
    }
    one = {**case, "turns": [turn], "interruptions": []}
    if case["suite"] == "local":
        # Load the whole pin. Only the read-only host can select visible rows.
        city, pin = case["city"], source["anchor_id"]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "case.sqlite"
            database(path, {city: {pin: _sources()[1][city][pin]}})
            result = local_agent.play(one, invoke, path)
    else:
        result = agent.play(one, invoke)
    return result["turns"][0]
