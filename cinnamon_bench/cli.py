"""Inspect, replay and score locally. Only the explicit run command invokes a model."""

import argparse
import json
import sys
import time
from importlib import import_module
from pathlib import Path

from .cases import PANEL_SHA256, panel, score, unique_fields
from .metrics import analyze


def _print(value):
    print(json.dumps(value, ensure_ascii=False, allow_nan=False))


def _adapter(spec):
    module, _, name = spec.partition(":")
    if not module or not name or not name.isidentifier():
        raise ValueError("Use --adapter package.module:callable")
    callback = getattr(import_module(module), name, None)
    if not callable(callback):
        raise TypeError("Adapter must be a callable")
    return callback


def _providers():
    try:
        return import_module(".providers", __package__)
    except ImportError:
        raise ValueError(
            "Install service adapters with uv sync --extra providers"
        ) from None


def _run(case, args):
    from .agent import play

    requests = []
    if args.adapter:
        generate = _adapter(args.adapter)
    else:
        providers = _providers()
        if args.model not in providers.MODELS:
            raise ValueError(f"Choose a model from {', '.join(providers.MODELS)}")
        model = providers.MODELS[args.model]

        def generate(messages, tools):
            start = time.monotonic()
            message, usage = providers.generate(
                args.model, messages, tools, max_tokens=512
            )
            # As in the published comparison, value all prompt tokens at list
            # price. Cache writes receive an additional 1.5x premium.
            weighted = (
                usage["input_tokens"]
                + (3 * usage.get("cache_write_tokens", 0) + 1) // 2
            )
            price = (
                model.input_rate * weighted + model.output_rate * usage["output_tokens"]
            ) / 1e6
            savings = (
                usage["cached_tokens"] * (model.input_rate - model.cached_rate) / 1e6
            )
            requests.append(
                {
                    "usage": usage,
                    "cost_usd": price,
                    "cache_adjusted_usd": price - savings,
                    "latency_ms": round(1000 * (time.monotonic() - start)),
                }
            )
            return message

    start = time.monotonic()
    try:
        result = play(case, generate, bounded=not args.full_history)
    except Exception as exc:  # noqa: BLE001 - sanitize arbitrary adapter errors
        # Callbacks may include secrets in exception messages. Keep only the
        # failure class and the value of responses already accounted for.
        detail = type(exc).__name__
        status = getattr(exc, "status", None)
        if type(status) is int:
            detail += f" (HTTP {status})"
        if requests:
            amount = sum(r["cost_usd"] for r in requests)
            detail += f". {len(requests)} prior responses valued at ${amount:.9f}"
        raise RuntimeError(f"{detail}. Check provider usage before retrying.") from None
    result.update(
        case_id=case["id"],
        model=args.model or args.adapter,
        bounded=not args.full_history,
        calls=sum(len(t["events"]) for t in result["turns"]),
        latency_ms=round(1000 * (time.monotonic() - start)),
        cost_usd=None,
    )
    if args.model:
        result.update(
            requests=requests,
            cost_usd=round(sum(r["cost_usd"] for r in requests), 9),
            cache_adjusted_usd=round(sum(r["cache_adjusted_usd"] for r in requests), 9),
        )
    return result


def _parse(text):
    try:
        return json.loads(text, object_pairs_hook=unique_fields)
    except json.JSONDecodeError:
        return [
            json.loads(line, object_pairs_hook=unique_fields)
            for line in text.splitlines()
            if line.strip()
        ]


def _evaluate(cases, source, metrics):
    data = _parse(
        sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
    )
    # A published snapshot can suppress prose while preserving recorded decisions.
    published = (
        isinstance(data, dict) and {"models", "results", "metrics"} <= data.keys()
    )
    if published and (
        data.get("hash") != PANEL_SHA256
        or [c["id"] for c in data["cases"]] != list(cases)
    ):
        raise ValueError("Published study does not match the frozen scenarios")
    rows = data["results"] if published else data
    if isinstance(rows, dict):
        rows = [rows]
    if (
        not isinstance(rows, list)
        or not rows
        or not all(isinstance(r, dict) for r in rows)
    ):
        raise ValueError("Expected one or more conversation records")
    grades = []
    for row in rows:
        case = cases.get(row.get("case_id"))
        if not case:
            raise ValueError("Unknown or missing case_id")
        grade = score(case, row, published=published)
        # Compute pass flags from the trace regardless of those in the input.
        row["passed"] = grade["passed"]
        for turn, verdict in zip(row["turns"], grade["turns"], strict=True):
            turn.update(passed=verdict["passed"], critical=verdict["critical"])
        grades.append(grade)
    if metrics:
        models = (
            [m["key"] for m in data["models"]]
            if published
            else list(dict.fromkeys(row["model"] for row in rows))
        )
        return analyze(cases.values(), rows, models)
    return {
        "completed": len(rows),
        "passed": sum(g["passed"] for g in grades),
        "results": grades,
    }


def _replay(cases, selected, full_history):
    from .agent import replay

    if selected:
        result = replay(selected, bounded=not full_history)
        _print({"case_id": selected["id"], **result})
        return int(not result["passed"])
    failed = []
    turns = 0
    for case in cases.values():
        result = replay(case, bounded=not full_history)
        turns += len(result["turns"])
        if not result["passed"]:
            failed.append(case["id"])
    _print(
        {
            "completed": len(cases),
            "passed": len(cases) - len(failed),
            "turns": turns,
            "failed": failed,
        }
    )
    return int(bool(failed))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cinnamon-bench", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "models", help="list installed provider keys and model IDs offline"
    )
    commands.add_parser(
        "list", help="list cases by ID, suite, city, family, depth and turn count"
    )
    commands.add_parser(
        "show", help="print a complete case including reference answers"
    ).add_argument("case_id")
    replay = commands.add_parser(
        "replay", help="verify reference actions offline through NVIDIA OO Agents"
    )
    replay.add_argument("case_id", nargs="?", help="one case, or omit to replay all")
    run = commands.add_parser(
        "run", help="run one conversation (may incur service charges)"
    )
    run.add_argument("case_id")
    mode = run.add_mutually_exclusive_group(required=True)
    mode.add_argument("--adapter", help="trusted installed Python module:callable")
    mode.add_argument(
        "--model",
        help="provider key from cinnamon-bench models, requires the providers extra",
    )
    for command in (run, replay):
        command.add_argument(
            "--full-history", action="store_true", help="retain every earlier exchange"
        )
    scoring = commands.add_parser(
        "score", help="rescore local traces or the public study offline"
    )
    scoring.add_argument("path", help="JSON, JSON Lines, or - for stdin")
    scoring.add_argument(
        "--metrics", action="store_true", help="aggregate complete instrumented traces"
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "models":
            for name, model in _providers().MODELS.items():
                print(name, model.provider, model.model_id, sep="\t")
            return 0
        cases = {c["id"]: c for c in panel()}
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    key = getattr(args, "case_id", None)
    if key is not None and key not in cases:
        parser.error(f"unknown case {key!r}. Use list to see valid IDs.")
    try:
        if args.command == "list":
            for c in cases.values():
                print(
                    c["id"],
                    c["suite"],
                    c["city"],
                    c["family"],
                    c["depth"],
                    len(c["turns"]),
                    sep="\t",
                )
        elif args.command == "show":
            _print(cases[key])
        elif args.command == "replay":
            return _replay(cases, cases.get(key), args.full_history)
        elif args.command == "score":
            _print(_evaluate(cases, args.path, args.metrics))
        elif args.command == "run":
            _print(_run(cases[key], args))
    except (KeyError, ValueError, TypeError, OSError, ImportError, RuntimeError) as exc:
        parser.error(str(exc))
    return 0
