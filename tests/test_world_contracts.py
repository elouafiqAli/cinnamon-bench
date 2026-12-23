import unittest

from world.v2.contracts import Fact, Person, history, resolve, stamp


class TestContracts(unittest.TestCase):
    def test_windows(self):
        base = Fact("by", 1815, "person", "2026-06-15", consent=True, weekdays=True)
        today = Fact("by", 1830, "person", "2026-06-16", "2026-06-17")
        private = Fact("by", 2359, "private", "2026-06-16", consent=True)
        data = [base, today, private]
        self.assertEqual(
            [resolve(data, "2026-06-" + d).get("by") for d in ("15", "16", "17", "20")],
            [1815, 1830, 1815, None],
        )
        self.assertFalse(Fact("by", 900, "person", "2026-06-15").valid("2026-06-16"))

    def test_renderer(self):
        exchanges = [{"user": str(i), "assistant": "OK"} for i in range(19)]
        self.assertEqual(sum("assistant" in x for x in history(exchanges)), 6)
        self.assertEqual(history(exchanges)[0], {"user": "0"})
        self.assertEqual(history(exchanges, False), [])

    def test_account(self):
        for proposal, event, result in [
            ("review", "confirm", "confirmed"),
            ("manage", "cancel", "cancelled"),
        ]:
            p = Person("active" if proposal == "manage" else None)
            previous = p.outcome()
            p.respond(proposal)
            with self.assertRaises(PermissionError):
                p.act(event, "assistant")
            self.assertEqual(p.account, previous["account"])
            p.act(event)
            self.assertEqual(p.account, result)
            with self.assertRaises(ValueError):
                p.act(event)
        for action in ("reject", "revoke", "change_plan", "abandon"):
            p = Person()
            p.respond("review")
            p.act(action)
            self.assertIsNone(p.pending)
            with self.assertRaises(ValueError):
                p.act("confirm")

    def test_repeat_closes(self):
        p = Person()
        p.respond("clarify", "deadline", "By six")
        p.respond("clarify", "deadline", "By six")
        self.assertEqual(p.state, "abandoned")

    def test_clock(self):
        self.assertEqual(stamp("PHL", "2026-03-08", 7200), "2026-03-08T03:00:00-04:00")
        self.assertEqual(stamp("CHI", "2026-11-01", 7200), "2026-11-01T01:00:00-06:00")
