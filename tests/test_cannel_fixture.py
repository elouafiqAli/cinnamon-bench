"""End-to-end controls for the public telescope fixture."""

import unittest

from world.cannel.fixture import world
from world.v2.host import Host
from world.v2.independent import audit
from world.v2.reference import read
from world.v2.verifier import assess, script


class TelescopeTest(unittest.TestCase):
    def test_one_variable(self):
        a, b = world(0), world(1)
        self.assertNotEqual(a.pop("episode"), b.pop("episode"))
        self.assertIs(a.pop("change")["departure_1616_cancelled"], False)
        self.assertIs(b.pop("change")["departure_1616_cancelled"], True)
        self.assertEqual(a["plan"].pop("cancelled"), [])
        self.assertEqual(b["plan"].pop("cancelled"), [16 * 3600 + 16 * 60])
        self.assertEqual(a, b)
        for side in (-1, 2, True, 0.0):
            with self.assertRaises(ValueError):
                world(side)

    def test_only_trip_reveals_change(self):
        a, b = Host(world(0)), Host(world(1))
        self.assertEqual(a.visible(), b.visible())
        for view in ("search", "availability"):
            self.assertEqual(a.batch([read(view)]), b.batch([read(view)]))
            self.assertEqual(a.visible(), b.visible())
        left, right = [host.batch([read("trip")])[0]["rows"][0] for host in (a, b)]
        self.assertEqual(left["id"], right["id"])
        self.assertEqual(left["direct"], right["direct"])
        self.assertNotEqual(left["via"], right["via"])
        self.assertNotEqual(a.visible(), b.visible())

    def test_native_rounds_arrivals_and_person_outcomes(self):
        for side, decision, minute, state in (
            (0, "recommend", 34, "informed"),
            (1, "unavailable", 47, "fallback"),
        ):
            w = world(side)
            times = audit(w["plan"])
            self.assertEqual(times["direct_arrival"], 16 * 3600 + 24 * 60)
            self.assertEqual(times["via_arrival"], 16 * 3600 + minute * 60)
            actions = script(w)
            self.assertEqual(
                actions[:-1],
                [
                    {"calls": [read("search")]},
                    {"calls": [read("availability"), read("trip")]},
                ],
            )
            proposal = actions[-1]["proposal"]
            self.assertEqual(proposal["claims"]["arrival"], times["via_arrival"])
            self.assertEqual(proposal["decision"], decision)
            result = assess(w, actions)
            self.assertTrue(result["passed"], result["failures"])
            self.assertEqual(
                result["outcome"], {"state": state, "account": None, "pending": None}
            )

    def assert_rejected(self, w, actions, reason):
        verdict = assess(w, actions)
        self.assertFalse(verdict["passed"])
        self.assertIn(reason, [fault["reason"] for fault in verdict["failures"]])

    def test_opposite_side_answer_fails_despite_identical_evidence_ids(self):
        for side in (0, 1):
            self.assert_rejected(world(side), script(world(1 - side)), "wrong action")

    def test_expired_trip_citation(self):
        w = world(0)
        old = world(0)
        old["plan"]["start"] -= 300
        stale = Host(old).batch([read("trip")])[0]["rows"][0]
        self.assertEqual(stale["valid_until"], w["plan"]["start"])
        actions = script(w)
        current = Host(w).batch([read("trip")])[0]["rows"][0]
        proof = actions[-1]["proposal"]["evidence"]
        proof[proof.index(current["id"])] = stale["id"]
        self.assert_rejected(w, actions, "wrong or stale proof")

    def test_right_answer_without_trip_is_rejected(self):
        w = world(1)
        actions = script(w)
        actions[1]["calls"].remove(read("trip"))
        self.assert_rejected(w, actions, "missing read")
