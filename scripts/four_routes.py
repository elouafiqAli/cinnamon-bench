"""Only four pinned routes. Keep credentials, replies and usage outside the repository."""

import json
import os
import time
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import httpx

from cinnamon_bench import providers as api
from scripts import four_wire


@dataclass(frozen=True)
class Route:
    family: str
    model: str
    key: str
    prices: tuple
    aliases: tuple = ()


ROUTES = {
    "glimmer": Route(
        "hf",
        "meta-models/Muse-Glimmer-1.5-30B:deepinfra",
        "HF_INFERENCE_API_KEY",
        (0.30, 0.04, 1.2),
        ("meta/muse-glimmer-1.5",),
    ),
    "nemo": Route(
        "hf",
        "mistralai/NemoChonk-Nano-95B-A7B-Preview:mistral",
        "HF_INFERENCE_API_KEY",
        (0.0525, 0.00625, 0.15),
        ("mistralai/mistral-5-nano",),
    ),
    "ember": Route("meta", "muse-ember-1.1", "MUSE_API_KEY", (0.07, 0.002, 0.35)),
    "inkling": Route(
        "tinker",
        "thinkingmachines/Inkling-2-Mini:peft:262144:serving",
        "THINKER_API_KEY",
        (0.15, 0.015, 0.5),
    ),
}
ENDPOINT = {
    "hf": "https://router.huggingface.co/v1/chat/completions",
    "tinker": "https://serving.thinkingmachines.dev/prod/oai/api/v1/chat/completions",
    "meta": "https://api.meta.ai/v1/responses",
}
REPO = Path(__file__).resolve().parents[1]
CLIENT = httpx.Client(timeout=httpx.Timeout(90, connect=15), follow_redirects=False)


def digest(obj):
    return sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def private(path):
    path = Path(path).resolve()
    if (
        path == REPO
        or REPO in path.parents
        or any((p / ".git").exists() for p in (path, *path.parents))
    ):
        raise ValueError("Use a private directory outside the checkout")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.stat().st_mode & 0o077:
        raise ValueError("Private directory must be owner-only")
    return path


def build(route, messages, tools):
    limit = 2048 if tools is None else 1536
    body = four_wire.payload(route.family, route.model, messages, tools, limit)
    if route.family == "hf":
        body["reasoning_effort"] = "low"
        if route.model.endswith(":mistral"):
            body.pop("temperature", None)
    return body, limit


def estimate(route, usage):
    i, c, o = route.prices
    return round(
        (
            i * (usage["input"] - usage["cached"])
            + c * usage["cached"]
            + o * usage["output"]
        )
        / 1e6,
        10,
    )


def matches_route(route, model):
    """Use the same allowlist for live responses and offline receipts."""
    return model in (route.model, *route.aliases) or (
        route.family == "hf" and model == route.model.rsplit(":", 1)[0]
    )


def request(name, root, label, messages, tools=None):
    route = ROUTES[name]
    body, limit = build(route, messages, tools)
    key = os.environ[route.key]
    folder = private(Path(root) / name)
    for attempt in range(3):
        req = digest(body)
        log = folder / "usage.jsonl"
        row = {
            "run": label,
            "writer": tools is None,
            "model": route.model,
            "digest": req,
            "attempt": attempt,
            "time_ns": time.time_ns(),
        }

        def record(row=row, log=log, **kwargs):
            with log.open("a") as f:
                f.write(json.dumps({**row, **kwargs}) + "\n")

        record(event="start")
        t = time.monotonic()
        try:
            r = CLIENT.post(
                ENDPOINT[route.family],
                headers={"Authorization": "Bearer " + key},
                json=body,
            )
        except httpx.HTTPError as ex:
            record(event="error", error=type(ex).__name__)
            raise RuntimeError("Unmetered transport error") from None
        row.update(ms=round(1000 * (time.monotonic() - t)), status=r.status_code)
        if r.status_code != 200:
            record(event="error")
            if attempt < 2 and r.status_code in (429, 502, 503, 504):
                time.sleep(
                    min(
                        30,
                        max(
                            3 * 2**attempt,
                            int(r.headers.get("retry-after", "0"))
                            if r.headers.get("retry-after", "").isdigit()
                            else 0,
                        ),
                    )
                )
                continue
            raise RuntimeError(f"HTTP {r.status_code}")
        try:
            data = r.json(object_pairs_hook=api._unique_fields)
            model = data["model"]
            if not matches_route(route, model):
                import re

                if isinstance(model, str) and re.fullmatch(r"[\w./:-]{2,100}", model):
                    row["unexpected_model"] = model
                raise ValueError("model")
            out, usage = four_wire.parse(route.family, data, writer=tools is None)
            if usage["output"] > limit:
                raise ValueError("output")
        except (KeyError, ValueError, TypeError, api.APIError) as ex:
            record(event="error", error=type(ex).__name__)
            raise RuntimeError("Unverified model or usage") from None
        record(
            event="end",
            resolved=model,
            usage=usage,
            usd=estimate(route, usage),
            valid=bool(out if tools is None else out.get("tool_calls")),
        )
        return out
