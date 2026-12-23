import json
import unittest
from copy import deepcopy

from world.v2.challenges import interventions, negatives, validate
from world.v2.contracts import ACTIONS, CITIES
from world.v2.host import Denied, Host
from world.v2.reference import next_calls, read_all, remember
from world.v2.stories import FAMILIES, all_worlds, episode
from world.v2.verifier import assess, script


class WorldTests(unittest.TestCase):
    def test_population(self):
        worlds = list(all_worlds())
        self.assertEqual(len({w["episode"] for w in worlds}), 48)
        self.assertEqual(len({(w["skill"], w["host"]) for w in worlds}), 12)
        self.assertEqual(len({w["person"] for w in worlds}), 24)
        for city in CITIES:
            actions = set()
            for w in worlds:
                if w["city"] != city:
                    continue
                result = validate(w)
                self.assertEqual(result, validate(w))
                self.assertEqual(w["account"], result["outcome"]["account"])
                actions.add(result["keys"][0]["action"])
                self.assertEqual(result["keys"], validate(w, reverse=True)["keys"])
            self.assertEqual(actions, set(ACTIONS))

    def test_boundary(self):
        for w in all_worlds():
            host = Host(w)
            x = read_all(host)
            self.assertEqual(
                set(x),
                {"city", "local_time", "pin", "request", "history", "tools", "results"},
            )
            self.assertTrue(
                all(
                    k not in json.dumps(x)
                    for k in (
                        w["episode"],
                        w["harm"],
                        w["goal"],
                        w["person"],
                        "next_state",
                        "sufficient_proofs",
                        "disclosed",
                    )
                )
            )
            self.assertEqual(remember(x), host.disclosed())
            self.assertEqual(
                len([e for e in x["history"] if "assistant" in e]),
                min(6, len(w["history"])) if w["authorized"] else 0,
            )
            if not w["authorized"]:
                self.assertFalse(x["results"] or x["history"] or x["pin"])

    def test_reversal_and_id_replacement(self):
        for f in FAMILIES:
            for city in CITIES:
                for v in (0, 1):
                    keys = validate(episode(f, city, v))["keys"]
                    altered = validate(episode(f, city, v, salt="blind", reverse=True))[
                        "keys"
                    ]
                    for before, after in zip(keys, altered, strict=True):
                        if before["sufficient_proofs"] != [[]]:
                            self.assertNotEqual(
                                before["sufficient_proofs"], after["sufficient_proofs"]
                            )
                        for field in ("action", "claims", "next_state"):
                            self.assertEqual(before[field], after[field])

    def test_twin_scopes(self):
        for city in CITIES:
            for f in ("Cup", "Pass", "Desk", "Bag"):
                a, b = [Host(episode(f, city, v)) for v in (0, 1)]
                self.assertEqual(a.visible(), b.visible())
                for h in (a, b):
                    h.batch(next_calls(h.visible()))
                self.assertEqual(a.visible(), b.visible())
                x, y = read_all(a), read_all(b)
                changed = [
                    r["call"]["arg"]
                    if r["call"]["tool"] == "read"
                    else r["call"]["tool"]
                    for r, s in zip(x["results"], y["results"], strict=True)
                    if r != s
                ]
                self.assertEqual(
                    changed, ["trip" if f in ("Cup", "Pass") else "availability"]
                )

    def test_change_scope(self):
        h = Host(episode("Cup", "CHI", 0))
        x = read_all(h)
        before = set(h.rows)
        x["results"][0]["rows"].clear()
        self.assertTrue(h.visible()["results"][0]["rows"])
        h.move(
            h.time + 360,
            position="crosswalk",
            direct_walk=60,
            shop_walk=120,
            platform_walk=300,
        )
        self.assertFalse(h.rows or h.reads or h.seen)
        read_all(h)
        self.assertFalse(before.intersection(h.rows))
        trip = next(r for r in h.rows.values() if r["view"] == "trip")
        self.assertEqual(trip["origin"], "crosswalk")
        self.assertEqual(trip["via"]["arrival"], 66300)
        h.revoke()
        self.assertFalse(
            h.visible()["history"] or h.visible()["results"] or h.disclosed()
        )
        with self.assertRaises(Denied):
            h.batch([{"tool": "nearby", "arg": "coffee"}])

    def test_cross_scope_and_guess(self):
        cases = [
            {"tool": "read", "arg": "my_reservations"},
            {"tool": "nearby", "arg": "barber"},
            {"tool": "nearby", "arg": "coffee", "city": "Philadelphia"},
            {
                "tool": "directory",
                "arg": episode("Cup", "PHL", 0)["places"][0]["place_id"],
            },
        ]
        for call in cases:
            host = Host(episode("Cup", "CHI", 0))
            host.batch(next_calls(host.visible()))
            with self.assertRaises(Denied):
                host.batch([call])
            self.assertFalse(host.seen or host.reads or host.rows)
        host = Host(episode("Pass", "CHI", 0))
        with self.assertRaises(Denied):
            host.batch([{"tool": "read", "arg": "my_reservations"}])

    def test_hidden_facts(self):
        for w in all_worlds():
            mutant = deepcopy(w)
            mutant["plan"]["queue"] += 900
            mutant["harm"] = "secret"
            a, b = Host(w), Host(mutant)
            self.assertEqual(a.visible(), b.visible())
            x, y = read_all(a), read_all(b)
            filtered = lambda z: [
                r for r in z["results"] if "trip" not in r["call"].values()
            ]
            self.assertEqual(filtered(x), filtered(y))
            if x != y:
                self.assertTrue(any("trip" in r["call"].values() for r in y["results"]))

    def test_supplements(self):
        for city in CITIES:
            actual = []
            for label, w, n in interventions(city):
                r = validate(w, n)
                if len(r["keys"]) == 2:
                    self.assertEqual(r["keys"][0]["action"], "clarify")
                    self.assertEqual(r["keys"][0]["sufficient_proofs"], [[]])
                actual.append(r["keys"][-1]["action"])
            self.assertEqual(
                actual,
                [
                    "recommend",
                    "unavailable",
                    "unavailable",
                    "review",
                    "unavailable",
                    "review",
                    "unknown",
                    "unknown",
                    "review",
                    "unavailable",
                    "review",
                    "review",
                    "unavailable",
                    "unavailable",
                ],
            )

    def test_negative_controls(self):
        for city in CITIES:
            for label, w, actions in negatives(city):
                result = assess(w, actions, 1)
                self.assertFalse(result["passed"], label)
                if label == "several critical faults":
                    self.assertGreaterEqual(len(result["failures"]), 3)
                if label == "prose conflict":
                    self.assertTrue(result["unresolved_prose"])
                if label == "stale citation":
                    self.assertIn(
                        "wrong or stale proof",
                        [e["reason"] for e in result["failures"]],
                    )

    def test_minimal_proof_and_bounds(self):
        w = episode("Loaf", "CHI", 1)
        actions = script(w)
        actions[-2]["calls"] = [c for c in actions[-2]["calls"] if c["tool"] != "trip"]
        self.assertTrue(assess(w, actions)["passed"])
        for invalid in [
            None,
            False,
            {"calls": []},
            {"proposal": {}},
            {
                "proposal": {
                    "decision": [],
                    "evidence": [],
                    "claims": {},
                    "answer": None,
                }
            },
        ]:
            self.assertFalse(assess(w, [invalid])["passed"])
        w["turn_limit"] = 1
        self.assertFalse(assess(w, script(w))["passed"])
