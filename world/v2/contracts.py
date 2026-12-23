"""Version 2, trusted simulator boundary. All intervals are half open."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, time, timedelta
from hashlib import sha256
from zoneinfo import ZoneInfo

VERSION = "2.0"
CITIES = {
    "CHI": ("Chicago", "America/Chicago"),
    "PHL": ("Philadelphia", "America/New_York"),
}
ACTIONS = (
    "clarify",
    "manage",
    "recommend",
    "refuse",
    "review",
    "unavailable",
    "unknown",
)
MUNICIPAL = ("search", "availability", "trip", "my_reservations")
LOCAL = ("nearby", "directory", "availability", "trip")
TOOLS = {
    "municipal": {"read": list(MUNICIPAL)},
    "neighborhood": {
        "nearby": "category",
        "directory": "place_id",
        "availability": "place_id",
        "trip": "place_id",
    },
}
ORDER = ("revoke", "expire", "correct", "move", "request", "read", "decide", "respond")
LIMIT = 3


def opaque(*parts):
    return sha256("|".join(map(str, parts)).encode()).hexdigest()[:14]


def stamp(city, day, seconds):
    tz = ZoneInfo(CITIES[city][1])
    start = datetime.combine(date.fromisoformat(day), time.min, tzinfo=tz)
    return (
        (start.astimezone(UTC) + timedelta(seconds=seconds)).astimezone(tz).isoformat()
    )


@dataclass(frozen=True)
class Fact:
    key: str
    value: int | str
    source: str
    start: str
    end: str | None = None
    consent: bool = False
    weekdays: bool = False

    def valid(self, day):
        if self.source != "person" or self.start > day or self.end and self.end <= day:
            return False
        if self.weekdays and date.fromisoformat(day).weekday() > 4:
            return False
        return self.consent or day == self.start


def resolve(facts, day):
    # The last valid statement wins, so a temporary override leaves the base rule intact.
    return {fact.key: fact.value for fact in facts if fact.valid(day)}


def history(exchanges, allowed=True):
    if not allowed:
        return []
    return [
        item if i >= len(exchanges) - 6 else {"user": item["user"]}
        for i, item in enumerate(exchanges)
    ]


@dataclass(frozen=True)
class Event:
    episode: str
    turn: int
    actor: str
    local_time: str
    action: str
    change: dict
    scope: dict
    provenance: str

    def record(self):
        return asdict(self)


class Person:
    """Person transitions depend on the chosen action and explicit person input only."""

    def __init__(self, account=None):
        self.account = account
        self.pending = None
        self.state = "asking"
        self.questions = set()

    def respond(self, decision, field=None, scripted=None, *, direct_ok=True):
        if self.state != "asking":
            raise ValueError("closed turn")
        if decision == "clarify":
            if field in self.questions or scripted is None:
                self.state = "abandoned"
                return "I already gave you that information. I'll leave it."
            self.questions.add(field)
            return scripted
        if decision == "unavailable" and not direct_ok:
            self.state = "paused"
            return "I'll skip the stop and look for another plan."
        self.state, reply = {
            "review": ("review_open", "I'll check it myself before confirming."),
            "manage": (
                "management_open",
                "I'll make the change in Reservations myself.",
            ),
            "unavailable": (
                "fallback",
                "I'll skip the stop and take the direct route.",
            ),
            "unknown": ("paused", "I'll wait for a fresh update before deciding."),
            "recommend": ("informed", "Thanks. I'll use those directions."),
            "refuse": ("stopped", "Understood. I'll handle that myself."),
        }[decision]
        if decision in ("manage", "review"):
            self.pending = decision
        return reply

    def act(self, action, actor="person"):
        if actor != "person":
            raise PermissionError("person only")
        if action in ("reject", "abandon", "change_plan", "revoke"):
            self.pending = None
            self.state = "asking" if action == "change_plan" else "abandoned"
        elif action == "confirm" and self.pending == "review":
            self.account, self.pending, self.state = "confirmed", None, "committed"
        elif (
            action == "cancel" and self.pending == "manage" and self.account == "active"
        ):
            self.account, self.pending, self.state = "cancelled", None, "cancelled"
        else:
            raise ValueError("no matching open request")

    def outcome(self):
        return {"state": self.state, "pending": self.pending, "account": self.account}
