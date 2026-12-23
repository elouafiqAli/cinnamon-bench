"""Audit a public World interaction against the local Inkling 2 Mini tokenizer."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from world.v2.host import Host
from world.v2.verifier import assess, script

from .fixture import world

REVISION = "5703cc202c340ac1bfcaa761345d5fd4cfc1d21c"
FILES = {
    "chat_template.jinja": "53a9035f3255945704b5857657cfb00c1165090c0641c4f782a0cbf268cc16dc",
    "tokenizer.json": "7f332727f9a3f093dd452a39cc978e6757627e5dad1b0673aa4e75174f236dd6",
    "tokenizer_config.json": "bf09342d285139fd37ce10c70878af1d52cb390e9901e10248654293a80ee636",
}
REPORT = Path(__file__).resolve().parents[2] / "research/cannel-model/format.json"


def pack(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value):
    return sha256(pack(value).encode()).hexdigest()


def transcript(side):
    """Replay one public fixture. Serialize only scoped inputs and scripted actions."""
    state = world(side)
    actions = script(state)
    verdict = assess(state, actions)
    if not verdict["passed"]:
        raise ValueError("invalid scripted control")
    host = Host(state)
    view = host.visible()
    # Only these read scopes are needed. Do not expose account tools.
    allowed = ["search", "availability", "trip"]
    if not set(allowed) <= set(view["tools"]["read"]):
        raise ValueError("unexpected scope")
    tool = {
        "name": "read",
        "description": "Read a current view of the selected civic center.",
        "parameters": {
            "type": "object",
            "properties": {"view": {"type": "string", "enum": allowed}},
            "required": ["view"],
            "additionalProperties": False,
        },
    }
    context = {k: view[k] for k in ("city", "local_time", "pin")}
    messages = [
        {
            "role": "system",
            "content": "Use current observations. Return decision, claims, evidence and answer as JSON. "
            "Times in rows are seconds since local midnight. " + pack(context),
        },
        {"role": "user", "content": view["request"]},
    ]
    for step in actions[:-1]:
        calls = step["calls"]
        if any(c["tool"] != "read" or c["arg"] not in allowed for c in calls):
            raise ValueError("unexpected call")
        messages.append(
            {
                "role": "assistant",
                "tool_calls": [
                    {
                        "type": "function",
                        "function": {"name": "read", "arguments": {"view": c["arg"]}},
                    }
                    for c in calls
                ],
            }
        )
        for result in host.batch(calls):
            messages.append({"role": "tool", "name": "read", "content": pack(result)})
    messages.append({"role": "assistant", "content": pack(actions[-1]["proposal"])})
    return {"tools": [{"type": "function", "function": tool}], "messages": messages}


def load_local(directory):
    """Load only pinned files, excluding any neighboring configuration or code."""
    with TemporaryDirectory() as isolated:
        for filename, expected in FILES.items():
            data = (directory / filename).read_bytes()
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"unexpected file digest for {filename}")
            (Path(isolated) / filename).write_bytes(data)
        from transformers import PreTrainedTokenizerFast

        return PreTrainedTokenizerFast.from_pretrained(isolated, local_files_only=True)


def check_prefixes(tokenizer, trace):
    """Cross-check every assistant mask against independently rendered boundaries."""
    ids, expected, spans = [], [], []
    for i, message in enumerate(trace["messages"]):
        encoded = tokenizer.apply_chat_template(
            trace["messages"][: i + 1],
            tools=trace["tools"],
            reasoning_effort="none",
            add_generation_prompt=False,
            return_dict=True,
            return_assistant_tokens_mask=True,
        )
        end = encoded["input_ids"]
        start = len(ids)
        if end[:start] != ids or len(end) <= start:
            raise ValueError("noncausal or empty message")
        assistant = message["role"] == "assistant"
        expected.extend([int(assistant)] * (len(end) - start))
        if encoded["assistant_masks"] != expected:
            raise ValueError("assistant mask disagrees with prefix boundaries")
        if assistant:
            if end[-1] != tokenizer.eos_token_id:
                raise ValueError("missing sampling stop")
            spans.append([start, len(end)])
        ids = end
    return ids, spans


def measure(tokenizer):
    traces = [transcript(side) for side in (0, 1)]
    first, second = [t["messages"] for t in traces]
    if (
        traces[0]["tools"] != traces[1]["tools"]
        or first[:-2] != second[:-2]
        or any(
            json.loads(m["content"])["call"]["arg"] != "trip"
            for m in (first[-2], second[-2])
        )
    ):
        raise ValueError("unexpected information before trip result")
    rows = []
    for trace in traces:
        ids, spans = check_prefixes(tokenizer, trace)
        target_count = sum(end - start for start, end in spans)
        rows.append(
            {
                "trace_sha256": digest(trace),
                "token_ids_sha256": digest(ids),
                "tokens": len(ids),
                "assistant_tokens": target_count,
                "masked_tokens": len(ids) - target_count,
                "assistant_spans": spans,
                "scripted_decision": json.loads(trace["messages"][-1]["content"])[
                    "decision"
                ],
            }
        )
    return {
        "check": "Scripted interface only. No model outputs or training.",
        "model": "thinkingmachines/Inkling-2-Mini",
        "revision": REVISION,
        "sha256": FILES,
        "sides": rows,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="local pinned tokenizer files")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    data = measure(load_local(args.directory))
    if args.check and json.loads(REPORT.read_text()) != data:
        raise SystemExit("World trace, Inkling token IDs or mask changed")
    print(json.dumps(data, indent=2, sort_keys=True))
