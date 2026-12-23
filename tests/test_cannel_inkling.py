"""Public trace invariants and failure injection. No model dependencies."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from world.cannel.fixture import world
from world.cannel.inkling import (
    FILES,
    REPORT,
    REVISION,
    check_prefixes,
    digest,
    load_local,
    pack,
    transcript,
)


class BrokenTokenizer:
    """One token per message, corrupt one field after extending the transcript."""

    eos_token_id = 42

    def __init__(self, defect):
        self.defect = defect

    def apply_chat_template(self, messages, **kwargs):
        mask = [int(m["role"] == "assistant") for m in messages]
        ids = [42 if x else 7 for x in mask]
        if len(messages) == 3:
            if self.defect == "prefix":
                ids[0] = 1
            elif self.defect == "stop":
                ids[-1] = 1
            elif self.defect == "mask":
                mask[1] = 1
        return {"input_ids": ids, "assistant_masks": mask}


class FormatTest(unittest.TestCase):
    def test_only_trip_and_final_response_differ(self):
        a, b = [transcript(s) for s in (0, 1)]
        self.assertEqual(a["tools"], b["tools"])
        self.assertEqual(a["messages"][:-2], b["messages"][:-2])
        self.assertNotEqual(a["messages"][-2], b["messages"][-2])
        for i, trace in enumerate((a, b)):
            state = world(i)
            for hidden in (
                state["episode"],
                state["person"],
                state["family"],
                "cancelled",
                "my_reservations",
            ):
                self.assertNotIn(hidden, pack(trace))
            messages = trace["messages"]
            self.assertEqual(
                [m["role"] for m in messages],
                [
                    "system",
                    "user",
                    "assistant",
                    "tool",
                    "assistant",
                    "tool",
                    "tool",
                    "assistant",
                ],
            )
            for j in (2, 4):
                for offset, call in enumerate(messages[j]["tool_calls"], start=1):
                    result = json.loads(messages[j + offset]["content"])
                    self.assertEqual(
                        call["function"]["arguments"]["view"], result["call"]["arg"]
                    )
            self.assertEqual(json.loads(messages[-2]["content"])["call"]["arg"], "trip")
            self.assertEqual(
                json.loads(messages[-1]["content"])["decision"],
                ("recommend", "unavailable")[i],
            )

    def test_recorded_format_identifies_inputs(self):
        report = json.loads(REPORT.read_text())
        self.assertEqual(report["revision"], REVISION)
        self.assertEqual(report["sha256"], FILES)
        self.assertEqual(len(report["sides"]), 2)
        for side, row in enumerate(report["sides"]):
            self.assertEqual(row["trace_sha256"], digest(transcript(side)))
            spans = row["assistant_spans"]
            self.assertEqual(len(spans), 3)
            self.assertEqual(sum(b - a for a, b in spans), row["assistant_tokens"])
            self.assertEqual(
                row["masked_tokens"] + row["assistant_tokens"], row["tokens"]
            )

    def test_corrupt_file_fails_before_import(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            for filename in FILES:
                (folder / filename).write_text("wrong revision")
            with self.assertRaisesRegex(ValueError, "digest"):
                load_local(folder)

    def test_reject_future_context_missing_stop_and_user_loss(self):
        for defect in ("prefix", "stop", "mask"):
            with (
                self.subTest(defect=defect),
                self.assertRaisesRegex(
                    ValueError, defect.replace("prefix", "noncausal")
                ),
            ):
                check_prefixes(BrokenTokenizer(defect), transcript(0))
