"""Opt-in paired Mini proposal. Offline plan by default. Only --execute can dispatch."""

import argparse
import json
import os
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from cinnamon_bench import agent, experiment, local_agent, providers
from scripts import run_experiment as runner
from scripts.compare_policies import compare_pair

BASE = "tinker-mini"
V2 = "tinker-mini-v2"
STAGES = ("probe", "pilot", "full")
HINTS = {
    "Invalid call. Use only listed unread views, or decide alone with decision, evidence and answer.",
    "Use fresh valid reads without duplicates, or decide alone with decision, evidence and answer.",
}
REPAIR = (
    "Invalid call. Use only the listed tools. Make fresh reads without duplicates "
    "or call one listed final function alone with its exact arguments."
)


@dataclass(frozen=True)
class Variant(experiment.Route):
    # Bind the prompt and schema to the private ledger in addition to sampler settings.
    instructions: tuple = ()
    menu: str = ""


def route(revised):
    prompts = (
        (experiment.RULES, experiment.CITY, experiment.LOCAL, REPAIR)
        if revised
        else (agent._RULES, agent.INSTRUCTIONS, local_agent._RULES, local_agent._GUIDE)
    )
    return Variant(
        rate=providers.MODELS[BASE],
        adapter=BASE,
        effort="minimal",
        choice="auto",
        temperature=0,
        instructions=prompts,
        menu=providers._json(experiment.TERMINALS if revised else [agent._DECIDE]),
    )


ROUTES = {BASE: route(False), V2: route(True)}


def prepare(key, messages, tools):
    if key == BASE:
        return messages, tools
    if key != V2:
        raise ValueError("Unknown Mini variant")
    inputs, offered = experiment.revised(messages, tools)
    # The hosts pair prior users with delivered assistant text. Synthetic feedback
    # follows the current user or a tool, never the system or a completed exchange.
    for i, message in enumerate(inputs):
        if message["role"] == "tool":
            if providers._object(message["content"]) in ({"error": h} for h in HINTS):
                inputs[i] = {**message, "content": providers._json({"error": REPAIR})}
        elif (
            message["role"] == "user"
            and message["content"] in HINTS
            and inputs[i - 1]["role"] in ("tool", "user")
        ):
            inputs[i] = {**message, "content": REPAIR}
    return inputs, offered


def generate(key, messages, tools):
    inputs, offered = prepare(key, messages, tools)
    reply, usage = providers.generate(
        BASE, inputs, offered, max_tokens=ROUTES[key].limit
    )
    if key == BASE:
        return reply, usage
    # A prose-only response is not an action. Keep its receipt, but leave it
    # out of history so the host's synthetic repair is adjacent to this turn.
    if not agent._calls(reply):
        return {"role": "assistant", "content": ""}, usage
    return experiment.normalize(reply), usage


def diagnostics(cases, runs):
    metrics = {}
    pairs = [
        (ref, delivered)
        for case in cases
        for ref, delivered in zip(case["turns"], runs[case["id"]]["turns"], strict=True)
    ]
    metrics["surplus_only"] = sum(
        t["decision_correct"]
        and t["required_reads"]
        and set(ref["expected"]["evidence"]) < set(t["evidence"])
        for ref, t in pairs
    )
    metrics["invalid_turns"] = sum(t["decision"] == "invalid" for _, t in pairs)
    metrics["turns_with_repair"] = sum(
        any(e["kind"] == "invalid" for e in t.get("rounds", t.get("events"))[:-1])
        for _, t in pairs
    )
    return metrics


def compare(root, stage):
    target = runner.stages()[STAGES.index(stage)]
    return compare_pair(
        root, stage, target, ROUTES, (BASE, V2), "proposal", diagnostics=diagnostics
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=STAGES, default="probe")
    parser.add_argument("--root", type=Path, help="Private run folder outside Git")
    parser.add_argument(
        "--cap-cents", type=int, help="Shared list-price ceiling in US cents"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--execute", action="store_true", help="Run both arms with billable requests"
    )
    group.add_argument(
        "--compare", action="store_true", help="Regrade a completed pair offline"
    )
    args = parser.parse_args()
    if (args.execute or args.compare) and not args.root:
        parser.error("A private --root is required")
    if args.compare:
        print(json.dumps(compare(args.root, args.stage), indent=2))
        return
    if not args.execute:
        tasks = runner.stages()[STAGES.index(args.stage)]
        print(f"Offline plan · {args.stage} · {len(tasks)} matched tasks per arm")
        for key, variant in ROUTES.items():
            print(key, variant.rate.model_id, runner.fingerprint(variant))
            print([t["function"]["name"] for t in json.loads(variant.menu)])
        return
    if not args.cap_cents or not 0 < args.cap_cents <= runner.CAP // 10_000_000:
        parser.error("--execute requires --cap-cents between 1 and 4500")
    providers._route(BASE)  # Validate credentials before claiming the first task.
    provider = SimpleNamespace(
        ROUTES=ROUTES, generate=generate, cap_nusd=args.cap_cents * 10_000_000
    )
    for key in ROUTES:
        job = SimpleNamespace(root=args.root, model=key, stage=args.stage, jobs=1)
        runner.run(job, provider, agent.play, local_agent.play)
    print(json.dumps(compare(args.root, args.stage), indent=2))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (runner.StopRun, providers.APIError) as exc:
        raise SystemExit(str(exc)) from None
