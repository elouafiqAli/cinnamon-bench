"""Metered native Mini sampling. The path, action checkpoints and provider output stay private."""

import os
import re
from contextlib import contextmanager
from threading import Lock
from time import monotonic_ns

from scripts.four_routes import digest, private
from scripts.four_run import put, read

BASE = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
LIMIT = 1024
EFFORT = 0.2
SEED = 1701
_LOCK = Lock()


def unpack(message, end, index, writer):
    """Never pass reasoning or partial tool calls to the host or writer."""
    empty = "" if writer else {"role": "assistant", "content": ""}
    if not end.is_clean or message.get("unparsed_tool_calls"):
        return empty
    calls = message.get("tool_calls") or []
    if writer:
        if calls:
            return ""
        parts = message.get("content") or ""
        if isinstance(parts, list):
            parts = "".join(p["text"] for p in parts if p["type"] == "text")
        if not isinstance(parts, str) or re.search(
            r"</?(?:think|analysis|reasoning)\b", parts, re.IGNORECASE
        ):
            return ""
        return parts.strip()
    if not calls:
        return empty
    batch = []
    for i, call in enumerate(calls):
        c = call.model_dump()
        if c["type"] != "function" or not isinstance(c["function"]["arguments"], str):
            return empty
        batch.append(
            {
                "type": "function",
                "id": f"mini_{index}_{i}",
                "function": {k: c["function"][k] for k in ("name", "arguments")},
            }
        )
    return {"role": "assistant", "content": "", "tool_calls": batch}


@contextmanager
def session(path):
    import tinker
    from tinker.lib.retry_handler import RetryConfig
    from tinker_cookbook.renderers.tml_v0 import TmlV0Renderer
    from tinker_cookbook.tokenizer_utils import get_tokenizer

    if not re.fullmatch(r"tinker://[\w.:-]+/sampler_weights/[\w.:-]+", path):
        raise ValueError("Expected a sampler checkpoint")
    codec = TmlV0Renderer(get_tokenizer(BASE))
    with tinker.ServiceClient(api_key=os.environ["THINKER_API_KEY"]) as service:
        cache = {}

        def client(base):
            with _LOCK:
                if base not in cache:
                    cache[base] = service.create_sampling_client(
                        base_model=BASE,
                        model_path=None if base else path,
                        retry_config=RetryConfig(enable_retry_logic=False),
                    ).result(timeout=240)
            return cache[base]

        def generate(base, messages, tools):
            text = messages[0]["content"] if messages[0]["role"] == "system" else ""
            history = messages[1:] if messages[0]["role"] == "system" else messages
            if tools is not None:
                schema = [t["function"] for t in tools]
                history = (
                    codec.create_conversation_prefix_with_tools(schema, text) + history
                )
            elif text:
                history = messages
            prompt = codec.build_generation_prompt(history, effort=EFFORT)
            n = prompt.length
            if not 0 < n <= 65536 - LIMIT:
                raise ValueError("Context limit")
            config = tinker.SamplingParams(
                max_tokens=LIMIT,
                seed=SEED,
                temperature=0.0,
                stop=codec.get_stop_sequences(),
            )
            handle = client(base)
            start = monotonic_ns()
            result = handle.sample(prompt, 1, config).result(timeout=240)
            elapsed = round((monotonic_ns() - start) / 1e6)
            (seq,) = result.sequences
            output = len(seq.tokens)
            hit = result.prompt_cache_hit_tokens
            if type(hit) is not int or not 0 <= hit <= n or not 0 < output <= LIMIT:
                raise ValueError("Unverified usage")
            response, stop = codec.parse_response(seq.tokens)
            answer = unpack(response, stop, len(messages), tools is None)
            usd = (0.15 * (n - hit) + 0.015 * hit + 0.50 * output) / 1e6
            return {
                "output": answer,
                "input_tokens": n,
                "cached": hit,
                "output_tokens": output,
                "ms": elapsed,
                "usd": usd,
                "tokens_sha": digest(prompt.to_ints()),
            }

        yield generate


def checkpoint(root, label, identity, generate, *, base=False):
    if not re.fullmatch("[a-zA-Z0-9_-]+", label):
        raise ValueError("Invalid label")
    folder = private(root / "calls" / label)
    seq = 0

    def call(messages, tools=None):
        nonlocal seq
        seq += 1
        if seq > 48:
            raise ValueError("Episode dispatch bound")
        ctx = digest([identity, base, BASE, EFFORT, SEED, LIMIT, messages, tools])
        f = folder / f"{seq:02}.json"
        pending = f.with_suffix(".pending")
        if not f.exists():
            if generate is None:
                raise ValueError("No checkpoint")
            with pending.open("x") as receipt:
                receipt.write(ctx)
            data = generate(base, messages, tools)
            put(f, {"request": ctx, **data})
            pending.rename(f.with_suffix(".settled"))
        if pending.exists() or f.with_suffix(".settled").read_text() != ctx:
            raise ValueError("Unresolved request or changed configuration")
        row = read(f)
        if ctx != row["request"]:
            raise ValueError("Changed request")
        return row["output"]

    return call
