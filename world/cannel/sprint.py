"""Offline planning inventory. No prompts, model client, credentials or dispatch."""

import argparse
import csv
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import asdict, dataclass, fields
from itertools import product
from pathlib import Path

BUDGET = Path(__file__).resolve().parents[2] / "research/cannel-model/sprint/budget.md"
STAGES = {
    "interface": "Interface and sentries",
    "source": "Source draws",
    "score": "Eligible source rescoring",
    "transfer": "Paired transfer",
    "dialogue": "Long conversations",
    "shift_source": "New sources for E07",
    "shift_score": "E07 rescoring",
    "shift_transfer": "E07 crossed targets",
}
VIEWS = ("original", "repeat", "reverse", "relabel")
PLACEMENTS = ("explicit", "remembered", "missing", "corrected", "interrupted")
SHIFTS = ("same", "city", "domain", "both")


@dataclass(frozen=True)
class Slot:
    stage: str
    block: str
    family: str
    variant: str
    side: str
    arm: str
    draw: int
    generations: int = 1
    scores: int = 0

    @property
    def seed_group(self) -> str:
        """A placeholder for one private seed shared across matched conditions."""
        if self.scores:
            return ""
        if self.stage == "dialogue":
            return f"{self.family}-{self.variant}-{self.draw}"
        return f"{self.family}-{self.variant}-{self.side}-{self.draw}"

    @property
    def shared_allowance(self) -> str:
        # R already pays for one of H and L. Reserve one additional generation.
        if self.stage == "transfer" and self.arm in {"H", "L"}:
            return self.seed_group + "-other"
        return ""

    @property
    def input_cap(self) -> int:
        return self.generations * (8192 if self.stage == "dialogue" else 2048) + (
            self.scores * 4096
        )

    @property
    def output_cap(self) -> int:
        return (
            self.generations * (192 if self.stage == "dialogue" else 64) + self.scores
        )


def transfer_slots(shift: bool) -> Iterator[Slot]:
    prefix = "shift_" if shift else ""
    blocks = [f"{'X' if shift else 'B'}{i:02}" for i in range(1, 9)]
    for b, draw, arm in product(
        blocks, range(1, 5), ("ordinary", "privileged", "neutral")
    ):
        yield Slot(prefix + "source", b, b + "-S", "anchor", "-", arm, draw)
    # Exactly two feasible choices. At most two distinct canonical successes.
    for b, choice, view in product(blocks, (1, 2), VIEWS):
        yield Slot(prefix + "score", b, b + "-S", view, "-", f"valid{choice}", 0, 0, 1)
    arms = ("N", "H") if shift else ("N", "R", "L", "H")
    scenarios_by_block = ("switch",) * 4 + ("overlap",) * 2 + ("invariant",) * 2
    for i, b in enumerate(blocks):
        scenarios = SHIFTS if shift else [scenarios_by_block[i]]
        for scenario, side, arm in product(scenarios, ("a", "b"), arms):
            family = f"{b}-T-{scenario}" if shift else f"{b}-T"
            yield Slot(prefix + "transfer", b, family, scenario, side, arm, 1)


def slots() -> Iterator[Slot]:
    for case in ("stockout", "expired", "denied", "corrected"):
        yield Slot("interface", "I", "I-" + case, case, "-", "ordinary", 1)
    for probe, path in product(
        ("off_top", "utf8", "parallel", "reset"), ("primary", "reference")
    ):
        yield Slot("interface", "I", "I-" + probe, probe, "-", path, 0, 0, 1)
    yield from transfer_slots(False)
    for i, placement, side in product(range(1, 5), PLACEMENTS, ("a", "b")):
        family = f"D{i:02}"
        # Nine authorized requests plus an optional follow-up, then a denial.
        cap = 3 * (9 + (placement == "missing")) + 1
        yield Slot("dialogue", family, family, placement, side, "ordinary", 1, cap)
    yield from transfer_slots(True)


def inventory() -> None:
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "slot",
            *(f.name for f in fields(Slot)),
            "seed_group",
            "shared_allowance",
            "status",
        ]
    )
    for index, item in enumerate(slots(), 1):
        writer.writerow(
            [
                f"S{index:04}",
                *asdict(item).values(),
                item.seed_group,
                item.shared_allowance,
                "planned",
            ]
        )


def budget() -> str:
    lines = [
        "# Frozen Mini workload ceilings",
        "",
        (
            "These are reserved slots under the [sprint rules](README.md). "
            "No work has been dispatched by the inventory. A slot holds one generation, "
            "one forced score or one complete dialogue. The first four rows are the first decision."
        ),
        "",
        "| Stage | Slots | Generation calls | Forced sequences | Input positions | Output positions |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    total = Counter()
    for stage, label in STAGES.items():
        stage_counts = Counter()
        reserved = set()
        for item in slots():
            if item.stage != stage:
                continue
            stage_counts["rows"] += 1
            if item.shared_allowance:
                if item.shared_allowance in reserved:
                    continue
                reserved.add(item.shared_allowance)
            stage_counts.update(
                gen=item.generations,
                scores=item.scores,
                inputs=item.input_cap,
                outputs=item.output_cap,
            )
        total += stage_counts
        lines.append(
            f"| {label} | " + " | ".join(f"{v:,}" for v in stage_counts.values()) + " |"
        )
        if stage == "transfer":
            lines.append(
                "| **First decision subtotal** | "
                + " | ".join(f"**{v:,}**" for v in total.values())
                + " |"
            )
    lines.append(
        "| **All stages** | " + " | ".join(f"**{v:,}**" for v in total.values()) + " |"
    )
    lines.extend(
        [
            "",
            (
                "The 64 paired transfer slots require at most 48 generations. On each eligible "
                "side R already uses H or L. The two ranked slots share one extra generation "
                "allowance for the other example. Count a nonempty `shared_allowance` only once "
                "in the CSV. All four arms keep their logical slots."
            ),
            "",
            (
                "Cap each short generation at 2,048 input and 64 output tokens. Allow 4,096 input "
                "positions and at most one discarded output per forced sequence. The four interface probes "
                "use two scoring paths each. Reserve 8,192 input and 192 output tokens per dialogue "
                "generation, counting every repeated prefix. Count stops and failed attempts. "
                "Stop before exceeding a limit. Never clip a prompt."
            ),
            "",
            (
                "Run the four dialogue families in fixed order. Each adds at most 286 generation calls. "
                "The two possible verified responses per source each have four scoring views. "
                "Duplicate demonstrations, missing contrasts and early stops reduce usage. "
                "Retain the original slot IDs and reasons for every unused slot."
            ),
            "",
            (
                "Before any dispatch, price generation inputs, outputs, scoring and local compute "
                "separately at the locked rates. Add storage and tool costs. Reserve the worst case "
                "for the approved stage and reconcile actual receipts before continuing. "
                "No allowance for retries, independent confirmation, training or the [adapter test](canary.md) "
                "is included."
            ),
            "",
            (
                "Regenerate with `python -m world.cannel.sprint`. "
                "Export the blank, anonymous inventory with `python -m world.cannel.sprint --slots`. "
                "These commands have no execution mode."
            ),
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--slots", action="store_true", help="print the proposed CSV inventory"
    )
    group.add_argument("--check", action="store_true", help="compare the saved budget")
    args = parser.parse_args()
    if args.slots:
        inventory()
    elif args.check:
        if budget() != BUDGET.read_text(encoding="utf-8"):
            raise SystemExit("Sprint budget differs from the proposed inventory")
    else:
        sys.stdout.write(budget())


if __name__ == "__main__":
    main()
