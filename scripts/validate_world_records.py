"""Validate public pilot data against the versioned schema. Needs jsonschema."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
pilot = ROOT / "research/cinnamon-world/pilot"
schema = json.loads((ROOT / "world/v2/schema.json").read_bytes())
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema, format_checker=FormatChecker())


def read(path):
    for line in (pilot / path).read_bytes().splitlines():
        yield json.loads(line)


def records():
    yield from read("worlds.jsonl")
    yield from read("review/review.jsonl")
    for item in read("supplements.jsonl"):
        yield item["world"]
        yield from check_run(item["run"])
    for item in read("replays.evaluation.jsonl"):
        yield from check_run(item)


def check_run(run):
    for event in run["events"]:
        yield event
        if event["action"] in ("request", "decide"):
            yield event["change"]


count = 0
for record in records():
    validator.validate(record)
    count += 1
print(f"Schema v2.0 accepted {count} records including nested observations.")
