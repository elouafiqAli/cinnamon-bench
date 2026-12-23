"""Planning checks only. No access to World fixtures or an inference backend."""

import csv
import io
import unittest
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from itertools import product

from world.cannel import sprint


class SprintInventoryTest(unittest.TestCase):
    def setUp(self):
        self.rows = list(sprint.slots())

    def test_reproducible_blank_inventory(self):
        with redirect_stdout(io.StringIO()) as output:
            sprint.inventory()
        rows = list(csv.DictReader(io.StringIO(output.getvalue())))
        self.assertEqual(len(rows), 564)
        self.assertEqual(len(set(self.rows)), 564)
        self.assertEqual(len({row["slot"] for row in rows}), len(rows))
        self.assertEqual({row["status"] for row in rows}, {"planned"})
        self.assertEqual(self.rows, list(sprint.slots()))

    def test_no_shared_family_between_stages_except_source_replay(self):
        roles = defaultdict(set)
        for row in self.rows:
            roles[row.family].add(row.stage.replace("score", "source"))
        for family, stages in roles.items():
            self.assertEqual(len(stages), 1, family)
        self.assertEqual(len(roles), 8 + 16 + 40 + 4)

    def test_sources_and_scores(self):
        for prefix in ("", "shift_"):
            draws, views = defaultdict(set), defaultdict(set)
            for row in self.rows:
                if row.stage == prefix + "source":
                    draws[row.family].add((row.draw, row.arm))
                if row.stage == prefix + "score":
                    self.assertFalse(row.seed_group)
                    self.assertEqual((row.generations, row.scores), (0, 1))
                    views[row.family].add((row.arm, row.variant))
            self.assertEqual(len(draws), 8)
            self.assertEqual(set(draws), set(views))
            for family, cases in draws.items():
                self.assertEqual(
                    cases,
                    set(product(range(1, 5), ["ordinary", "privileged", "neutral"])),
                )
                self.assertEqual(
                    views[family],
                    set(
                        product(
                            ["valid1", "valid2"],
                            ["original", "repeat", "reverse", "relabel"],
                        )
                    ),
                )

    def test_arms_share_one_seed_group_per_draw_and_side(self):
        groups = defaultdict(list)
        for row in self.rows:
            if row.generations:
                self.assertTrue(row.seed_group)
                groups[row.seed_group].append(row)
        for rows in groups.values():
            if rows[0].stage == "dialogue":
                self.assertEqual({r.stage for r in rows}, {"dialogue"})
                self.assertEqual(len({(r.family, r.variant) for r in rows}), 1)
                self.assertCountEqual([r.side for r in rows], ["a", "b"])
                continue
            self.assertEqual(
                len({(r.family, r.variant, r.side, r.draw) for r in rows}), 1
            )
            expected = {
                "transfer": ["N", "R", "L", "H"],
                "shift_transfer": ["N", "H"],
                "source": ["ordinary", "privileged", "neutral"],
                "shift_source": ["ordinary", "privileged", "neutral"],
            }.get(rows[0].stage, ["ordinary"])
            self.assertCountEqual([r.arm for r in rows], expected)

    def test_counterfactuals_and_shifts(self):
        targets = [r for r in self.rows if r.stage == "transfer" and r.arm == "N"]
        self.assertEqual(
            Counter(r.variant for r in targets),
            {"switch": 8, "overlap": 4, "invariant": 4},
        )
        shifted = defaultdict(list)
        for row in self.rows:
            if row.stage == "shift_transfer" and row.arm == "N":
                shifted[row.block].append((row.variant, row.side))
        self.assertEqual(len(shifted), 8)
        for cases in shifted.values():
            self.assertCountEqual(
                cases, product(["same", "city", "domain", "both"], ["a", "b"])
            )
        for family in {r.family for r in targets}:
            self.assertCountEqual(
                [r.side for r in targets if r.family == family], ["a", "b"]
            )

    def test_dialogue_is_one_shared_panel(self):
        sessions = [r for r in self.rows if r.stage == "dialogue"]
        self.assertEqual(len(sessions), 40)
        self.assertEqual(len({r.seed_group for r in sessions}), 20)
        self.assertEqual(Counter(r.generations for r in sessions), {28: 32, 31: 8})
        self.assertEqual(
            Counter(r.family for r in sessions), {f"D{i:02}": 10 for i in range(1, 5)}
        )
        for family in {r.family for r in sessions}:
            self.assertCountEqual(
                [(r.variant, r.side) for r in sessions if r.family == family],
                product(
                    ["explicit", "remembered", "missing", "corrected", "interrupted"],
                    ["a", "b"],
                ),
            )
            self.assertEqual(
                sum(r.generations for r in sessions if r.family == family), 286
            )

    def test_workload_and_saved_budget(self):
        self.assertEqual(sprint.BUDGET.read_text(encoding="utf-8"), sprint.budget())
        first = [
            r
            for r in self.rows
            if r.stage in {"interface", "source", "score", "transfer"}
        ]
        for rows, calls, scores in ((first, 148, 72), (self.rows, 1516, 136)):
            separate = [r for r in rows if not r.shared_allowance]
            groups = defaultdict(list)
            for r in rows:
                if r.shared_allowance:
                    groups[r.shared_allowance].append(r)
            self.assertEqual(len(groups), 16)
            for group in groups.values():
                self.assertCountEqual([r.arm for r in group], ["L", "H"])
                self.assertEqual(len({r.seed_group for r in group}), 1)
            paid = separate + [group[0] for group in groups.values()]
            self.assertEqual(sum(r.generations for r in paid), calls)
            self.assertEqual(sum(r.scores for r in paid), scores)
            if rows is self.rows:
                self.assertEqual(sum(r.input_cap for r in paid), 10690560)
                self.assertEqual(sum(r.output_cap for r in paid), 243592)

    def test_dependency_order_and_staffing(self):
        # Recompute earliest completion with unrestricted parallelism. If any
        # owner is double-booked, the stated critical path is unattainable.
        table = sprint.BUDGET.with_name("assets.md").read_text(encoding="utf-8")
        finish, hours, busy = {}, Counter(), defaultdict(list)
        for line in table.splitlines():
            if not line.startswith("| A"):
                continue
            asset, needs, role, estimates, output, acceptance = (
                c.strip() for c in line.strip("|").split("|")
            )
            self.assertTrue(output and acceptance)
            self.assertNotIn(asset, finish)
            low, likely, high = map(int, estimates.split("/"))
            self.assertTrue(0 < low <= likely <= high)
            duration = (low + 4 * likely + high) / 6
            start = max((finish[a] for a in needs.split() if a != "—"), default=0)
            end = start + duration
            for other, left, right in busy[role]:
                self.assertTrue(end <= left or start >= right, (asset, other))
            busy[role].append((asset, start, end))
            finish[asset] = end
            hours[role] += duration
        self.assertEqual(set(finish), {f"A{i:02}" for i in range(1, 24)})
        self.assertEqual((finish["A14"], finish["A23"]), (37, 72))
        self.assertEqual(hours, {"W": 46, "E": 42, "M": 29})
