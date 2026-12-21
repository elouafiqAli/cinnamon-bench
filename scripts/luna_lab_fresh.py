"""Test both frozen shadow graders on a separately authored set of replies."""

import json

from scripts import luna_lab as lab
from scripts import luna_lab_challenge as challenge

HASH = "e52df7ccb428413e79351167daa21594889a198659ce3f29e1bdf1b9978e0bba"


def fixtures():
    bank = {c["id"]: c for c in lab.data("P")}
    raw = (lab.DATA / "fresh-audit.jsonl").read_bytes().replace(b"\r\n", b"\n")
    if lab.g.digest(raw) != HASH:
        raise ValueError("Sealed fixture set changed")
    seen = set()
    for line in raw.splitlines():
        row = json.loads(line, object_pairs_hook=lab.cases.unique_fields)
        case = bank[row["case_id"]]
        i = row["turn"]
        if not 0 <= i < len(case["turns"]) or (case["id"], i) in seen:
            raise ValueError("Unexpected or repeated turn")
        seen.add((case["id"], i))
        replies = [
            {**t["expected"], "reads": t["required_reads"], "answer": t["reference"]}
            for t in case["turns"]
        ]
        replies[i]["answer"] = row["answer"]
        yield row["category"], row["target"], case, {"turns": replies}
    if len(seen) != sum(len(c["turns"]) for c in bank.values()):
        raise ValueError("Missing challenge turns")


def evaluate():
    return {
        "scope": "56 synthetic replies from 12 pilot situations, agent-authored before grader access. One reply replaced per conversation. Other turns use the authored reference. No human adjudication.",
        "sha256": HASH,
        **challenge.evaluate(fixtures()),
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
