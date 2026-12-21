"""Run an opt-in, metered NOOA comparison using the reviewed DSPy export."""

import argparse
import hashlib
import json
import os
from dataclasses import dataclass, replace
from pathlib import Path
from types import SimpleNamespace

from cinnamon_bench import agent, experiment, local_agent
from cinnamon_bench.cases import unique_fields
from scripts import run_experiment as runner

BASES = ("ember-v2", "luna-off")
MODELS = (*BASES, "ember-vertex")
STAGES = ("probe", "pilot")
# The standard pilot has no clarify targets or address-only follow-ups.
# Preserve the two runner probes and cover all seven decisions in 14 tasks.
PILOT_IDS = ("T01", "T03", "T08", "T38") + tuple(
    f"{city}-{task}"
    for task in ("M71", "M73", "L1A", "L2A", "L6B")
    for city in ("CHI", "PHL")
)
ARTIFACT = Path(__file__).resolve().parents[1] / "research/dspy-nooa/policies.json"
REVIEWED = "4e0ee35e6388e603ed15328d8cebcf1de67c678c91e664047c6d33fa28da5d47"


@dataclass(frozen=True, kw_only=True)
class Variant(experiment.Route):
    # Both fields are part of the runner's persistent route fingerprint.
    base: str
    policy: experiment.Policy | None


@dataclass(frozen=True, kw_only=True)
class VertexVariant(Variant):
    # Keep projects separate even if the model name and prompts match.
    project: str


def provider(cap_cents=25):
    """Keep candidate routes out of the published model inventory."""
    if type(cap_cents) is not int or not 0 < cap_cents <= runner.CAP // 10_000_000:
        raise ValueError("Invalid spend cap")
    raw = ARTIFACT.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != REVIEWED:
        raise ValueError("Unreviewed policy export")
    policies = json.loads(raw, object_pairs_hook=unique_fields)
    routes = {key: experiment.ROUTES[key] for key in BASES}
    for key in BASES:
        routes[key + "+dspy"] = Variant(
            **vars(routes[key]), base=key, policy=experiment.Policy(**policies[key])
        )

    ember = routes["ember-v2"]
    vertex = VertexVariant(
        **vars(
            replace(ember, rate=replace(ember.rate, provider="Vertex AI · Meta global"))
        ),
        base="ember-v2",
        policy=None,
        project=os.getenv("GOOGLE_CLOUD_PROJECT", ""),
    )
    routes["ember-vertex"] = vertex
    routes["ember-vertex+dspy"] = replace(vertex, policy=routes["ember-v2+dspy"].policy)

    def generate(key, messages, tools):
        route = routes[key]
        if isinstance(route, VertexVariant):
            return experiment.generate(
                route.base,
                messages,
                tools,
                policy=route.policy,
                vertex_project=route.project,
            )
        if isinstance(route, Variant):
            return experiment.generate(route.base, messages, tools, policy=route.policy)
        return experiment.generate(key, messages, tools)

    return SimpleNamespace(
        ROUTES=routes, generate=generate, cap_nusd=cap_cents * 10_000_000
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, required=True)
    parser.add_argument(
        "--gcloud", action="store_true", help="Use the signed-in gcloud CLI for Vertex"
    )
    parser.add_argument("--stage", choices=STAGES, default="probe")
    parser.add_argument("--jobs", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument(
        "--root", type=Path, help="Private ledger outside this checkout"
    )
    parser.add_argument(
        "--cap-cents",
        type=int,
        default=25,
        help="Total list price ceiling in US cents across the shared ledger (default 25)",
    )
    parser.add_argument("--execute", action="store_true", help="Send billable requests")
    args = parser.parse_args()
    if args.gcloud and args.model != "ember-vertex":
        parser.error("--gcloud only applies to --model ember-vertex")
    if args.model == "ember-vertex" and not os.getenv("GOOGLE_CLOUD_PROJECT"):
        parser.error("Set GOOGLE_CLOUD_PROJECT for Vertex")
    if not 0 < args.cap_cents <= runner.CAP // 10_000_000:
        parser.error("--cap-cents must be between 1 and 4500")
    adapter = provider(args.cap_cents)
    arms = (args.model, args.model + "+dspy")
    if not args.execute:
        stages = runner.stages(pilot_ids=PILOT_IDS)
        target = stages[STAGES.index(args.stage)]
        for key in arms:
            print(key, len(target), "tasks", runner.fingerprint(adapter.ROUTES[key]))
        print(f"Dry run. Shared cap {args.cap_cents} US cents. No requests sent.")
        return
    if not args.root:
        parser.error("--execute needs --root")
    # Fail before reserving a charge if the route has no configured credential.
    if args.model == "ember-vertex":
        if args.gcloud:
            experiment.api._access_token = runner.meter.token
        experiment.vertex_ember_endpoint(adapter.ROUTES[args.model].project)
    else:
        experiment.endpoint(args.model)
    for key in arms:
        job = SimpleNamespace(
            model=key,
            stage=args.stage,
            root=args.root,
            jobs=args.jobs,
            pilot_ids=PILOT_IDS,
        )
        runner.run(job, adapter, agent.play, local_agent.play)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except runner.StopRun as exc:
        raise SystemExit(str(exc)) from None
    except experiment.api.APIError:
        raise SystemExit("Check the selected route's provider credential") from None
    except Exception:  # noqa: BLE001 - keep ledger and provider data private
        raise SystemExit(
            "Comparison stopped. Check the export and private ledger."
        ) from None
