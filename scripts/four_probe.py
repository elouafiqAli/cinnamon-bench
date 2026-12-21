"""Small independent transport probe. No study questions or grading."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from scripts import luna_dialogue as d
from scripts.four_routes import ROUTES, private, request


def probe(root, name):
    def call(messages, tools=None):
        return request(name, root, "probe", messages, tools)

    try:
        messages = [
            {"role": "system", "content": d.BASE["H"].system()},
            {
                "role": "user",
                "content": "What is the listed street address of North Mill?",
            },
        ]
        read = call(messages, [d.agent._tools(["search"])[0], *d.experiment.TERMINALS])
        (c,) = read["tool_calls"]
        if c["function"]["name"] != "read" or json.loads(
            c["function"]["arguments"]
        ) != {"view": "search"}:
            raise ValueError("read")
        messages.extend(
            [
                read,
                {
                    "role": "tool",
                    "tool_call_id": c["id"],
                    "content": json.dumps(
                        {
                            "view": "search",
                            "rows": [
                                {
                                    "id": "r3",
                                    "site": "North Mill",
                                    "address": "92 Elm St",
                                }
                            ],
                        }
                    ),
                },
            ]
        )
        stop = call(messages, d.experiment.TERMINALS)
        if not stop.get("tool_calls"):
            messages.append(
                {
                    "role": "user",
                    "content": "Respond only by calling one final function with the answer and evidence.",
                }
            )
            stop = call(messages, d.experiment.TERMINALS)
        (f,) = stop["tool_calls"]
        if (
            f["function"]["name"] != "give_result"
            or "92" not in json.loads(f["function"]["arguments"])["answer"]
        ):
            raise ValueError("stop")
        text = call(
            [
                {
                    "role": "user",
                    "content": "Write one short operating instruction for a city assistant to check the latest address. Return plain text only.",
                }
            ]
        )
        if not text:
            raise ValueError("writer")
        return name, "verified"
    except RuntimeError as e:
        return name, str(e)
    except (KeyError, ValueError, TypeError) as e:
        return name, type(e).__name__


if __name__ == "__main__":
    root = private(sys.argv[1])
    with ThreadPoolExecutor(4) as pool:
        for result in pool.map(lambda x: probe(root, x), sys.argv[2:] or ROUTES):
            print(*result, flush=True)
