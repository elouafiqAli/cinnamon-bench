"""Append two controlled demonstration arms to the all-Luna-Low development pilot."""

import argparse
import json
import os
from pathlib import Path

from scripts import luna_contrasts
from scripts import luna_lab as lab

DEMOS = ("DEV01", "DEV08", "DEV02", "DEV03")


def supplements():
    bank = {c["id"]: c for c in luna_contrasts.examples()}
    examples = []
    for key in DEMOS:
        turn = bank[key]["turns"][0]
        records = {
            v: [{k: x for k, x in row.items() if k != "id"} for row in turn["views"][v]]
            for v in turn["required_reads"]
        }
        examples.append(
            "\n".join(
                [
                    "Request: " + turn["prompt"],
                    "Records: "
                    + json.dumps(records, ensure_ascii=False, separators=(",", ":")),
                    "Reply: " + turn["reference"],
                ]
            )
        )
    pre = "Training examples only. Never reuse their facts.\n"
    return {arm: pre + "\n\n".join(examples[:n]) for arm, n in (("D", 2), ("F", 4))}


def policies():
    selected = lab.read(lab.DATA / "selected.json")
    variants = selected["policies"]
    if set(variants) | set(selected["aliases"]) != {"T", "E"}:
        raise ValueError("Incomplete candidate list")
    for arm, text in variants.items():
        key = selected["winners"][arm]
        if (
            not text.strip()
            or lab.g.digest(text.encode()) != selected["selection"][key]["sha256"]
        ):
            raise ValueError("Candidate mismatch")
    return {**lab.BASE, **variants, **supplements()}


def contract(items, variants):
    return {
        **lab.contract("P", items, variants),
        "ablation": lab.g.digest(Path(__file__).read_bytes()),
    }


class Pilot(lab.Lab):
    def visit(self, phase, key, case, text, cid):
        if key not in {"D", "F"}:
            return super().visit(phase, key, case, text, cid)

        def play(call):
            def generate(messages, tools):
                return lab.experiment.normalize(
                    call(*lab.g.request("D", text, messages, tools))
                )

            trace = lab.agent.play(case, generate)
            trace["empty_checks"] = 0
            return trace

        return self.transaction(phase, key, cid, play)


def main():
    from scripts import luna_lab_validate

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--jobs", type=int, choices=range(1, 21), default=16)
    args = p.parse_args()
    items = lab.data("P")
    luna_lab_validate.validate(items)
    variants = policies()
    lock = contract(items, variants)
    print(
        len(items) * 3 * len(variants),
        "pilot conversations",
        list(variants),
        flush=True,
    )
    if args.execute:
        if not args.root:
            p.error("Private --root required")
        with lab.opened(args.root) as active:
            if lab.read(args.root / "lab-selected.json") != lab.read(
                lab.DATA / "selected.json"
            ):
                raise ValueError("Selection differs from original run")
            lab.freeze(args.root / "lab-P.json", lock)
            Pilot(active.path).race("evalP", items, variants, 3, args.jobs)


if __name__ == "__main__":
    os.umask(0o077)
    main()
