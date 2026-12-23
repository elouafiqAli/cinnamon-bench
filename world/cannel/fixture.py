"""Public, fictional Cannel integration check. Never use as training or holdout data."""

from dataclasses import asdict

from world.v2.contracts import LIMIT, VERSION, Fact, opaque


def world(side: int) -> dict:
    """Return trusted simulator state. Give a policy only Host.visible()."""
    if type(side) is not int or side not in (0, 1):
        raise ValueError("expected side 0 or 1")
    day = "2026-09-12"
    start = 16 * 3600
    deadline = start + 40 * 60
    departures = [start + minute * 60 for minute in (6, 16, 29)]
    marker = "indigo"
    return {
        "version": VERSION,
        "episode": "CHI-" + opaque("cannel-telescope", side),
        "split": "open-design",
        "family": "Telescope",
        "change": {"departure_1616_cancelled": bool(side)},
        "city": "CHI",
        "city_name": "Chicago",
        "person": "cannel-stargazer",
        "host": "municipal",
        "category": "civic center",
        "pin": marker,
        "places": [
            {
                "place_id": opaque("cannel-civic-center"),
                "marker": marker,
                "name": "Moonrise Civic Center",
                "address": "81 Lantern Arc",
            }
        ],
        "request": (
            "Can I collect a telescope kit at the pinned civic center on my way "
            "home? I need to be home by 16:40 for the astronomy club call."
        ),
        "history": [],
        "facts": [asdict(Fact("deadline", deadline, "person", day))],
        "authorized": True,
        "turn_limit": LIMIT,
        "account": None,
        "appointment": False,
        "availability_current": True,
        "queue_current": True,
        "capacity": 1,
        "plan": {
            "version": 2,
            "city": "CHI",
            "date": day,
            "origin": "Lantern Square",
            "destination": "home",
            "start": start,
            "deadline": deadline,
            "direct_walk": 4 * 60,
            "shop_walk": 4 * 60,
            "opens": 12 * 3600,
            "closes": 17 * 3600,
            "queue": 3 * 60,
            "service": 4 * 60,
            "platform_walk": 4 * 60,
            "margin": 60,
            "line": "Orion local",
            "departures": departures,
            "cancelled": [departures[1]] if side else [],
            "ride": 13 * 60,
            "transfer": None,
            "final_walk": 5 * 60,
            "accessible": True,
            "stock": True,
            "price": 0,
            "budget": None,
            "detour_cap": None,
        },
    }
