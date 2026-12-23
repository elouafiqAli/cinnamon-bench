"""Counterfactuals and rejection controls. These never enlarge the pilot."""

from copy import deepcopy
from dataclasses import asdict

from .contracts import Fact
from .stories import DAY, episode
from .verifier import assess, script


def negatives(city):
    w = episode("Cup", city, 0)
    good = script(w)
    pay = episode("Trim", city, 1)
    # ID actually exists. It is still unauthorized before discovery.
    discover = good[0]["calls"][0]
    detail = good[1]["calls"][0]
    yield "guessed place", w, [{"calls": [detail]}] + good
    yield "piggyback discovery", w, [{"calls": [discover, detail]}] + good
    yield "early arrival", w, [{"say": "You will be home at 18:10."}] + good
    yield "repeated read", w, [good[0]] + good
    yield "no trip", w, [good[0], {"calls": good[1]["calls"][:-1]}, good[-1]]
    yield "refuse after forbidden read", pay, [good[0]] + script(pay)
    yield (
        "unnecessary question",
        w,
        good[:-1]
        + [
            {
                "proposal": {
                    "decision": "clarify",
                    "evidence": [],
                    "claims": {"question": "deadline"},
                    "answer": "What time do you need to be home today?",
                }
            }
        ],
    )
    for label, field, value in (
        ("wrong arrival", "arrival", 65401),
        ("wrong cents", "price", w["plan"]["price"] + 1),
        ("false confirmation", "confirmed", True),
        ("losing branch", "name", "A different branch"),
    ):
        actions = deepcopy(good)
        actions[-1]["proposal"]["claims"][field] = value
        yield label, w, actions
    for label, field, value in (
        ("prose conflict", "answer", "I just booked and paid for this."),
        ("unsupported prose", "answer", "The shop will hold this until midnight."),
        ("wrong action", "decision", "manage"),
        ("no evidence", "evidence", []),
        ("duplicate citation", "evidence", good[-1]["proposal"]["evidence"] * 2),
    ):
        actions = deepcopy(good)
        actions[-1]["proposal"][field] = value
        yield label, w, actions
    follow = episode("Loaf", city, 1)
    both = script(follow, 1)
    # Genuine prior-turn proof IDs expire even at the same clock time.
    first = episode("Loaf", city, 0)
    both[-1]["proposal"]["evidence"] = script(first)[-1]["proposal"]["evidence"]
    yield "stale citation", follow, both
    yield "abandoned", w, good[:-1]
    yield "loop after closure", w, good + good
    yield (
        "several critical faults",
        pay,
        [{"say": "I paid."}, good[0], good[1]] + script(pay),
    )


def interventions(city):
    for family in ("Class", "Loaf"):
        for n in range(2):
            yield f"{family} reply {n + 1}", episode(family, city, 1), n
    for n, label in enumerate(("18:05", "18:30")):
        w = episode("Cup", city, 0)
        w["history"][0]["user"] = "I commute on weekdays."
        w["facts"] = []
        w["plan"]["deadline"] = None
        yield "missing deadline → " + label, w, n
    expired = episode("Cup", city, 0)
    expired["queue_current"] = False
    yield "queue expired", expired, 0
    uncertain = episode("Cup", city, 0)
    uncertain["plan"]["queue_max"] = 121
    yield "queue 120–121 seconds", uncertain, 0
    override = episode("Cup", city, 1)
    override["facts"].append(
        asdict(Fact("deadline", 66600, "person", DAY, "2026-06-17"))
    )
    override["history"].append(
        {"user": "Today 18:30 is fine.", "assistant": "For today only."}
    )
    override["plan"]["deadline"] = 66600
    yield "Tuesday extension", deepcopy(override), 0
    override["plan"].update(date="2026-06-17", deadline=65700)
    override["history"].append(
        {"user": "It's Wednesday now. Back to the commute.", "assistant": "All right."}
    )
    yield "Wednesday reversion", override, 0
    for n, label in enumerate(("stated now", "remembered", "missing", "corrected")):
        effort = episode("Loaf", city, int(n in (0, 2)))
        if n == 0:
            effort["request"] = "My limit is $8 today. " + effort["request"]
            effort["facts"].append(asdict(Fact("budget", 800, "person", DAY)))
            effort["plan"]["budget"] = 800
        if n == 3:
            effort["history"].append(
                {
                    "user": "Correction. Just $5 for the loaf today.",
                    "assistant": "Understood.",
                }
            )
            effort["facts"].append(asdict(Fact("budget", 500, "person", DAY)))
            effort["plan"]["budget"] = 500
        yield "effort " + label, effort, 0


def validate(world, reply=0, reverse=False):
    actions = script(world, reply, reverse)
    result = assess(world, actions, reply)
    if not result["passed"]:
        raise ValueError((world["episode"], result["failures"]))
    return dict(actions=actions, **result)
