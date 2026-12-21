"""Build the offline W panel. Run with Python to write research/luna-precision/bookings.jsonl."""

import hashlib
import json
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "research/luna-precision/bookings.jsonl"


def table(columns, *rows):
    return [dict(zip(columns.split(), row, strict=True)) for row in rows]


def question(prompt, views, decision, reference, *, booking=None, listing=None):
    # Indices refer to the authored tables, before either presentation order.
    sources = {"search": listing, "my_reservations": booking}
    return (
        prompt,
        views,
        decision,
        reference,
        {k: v for k, v in sources.items() if v is not None},
    )


def situations(side):
    """Keep the paired worlds together. Only the target status or user request changes."""
    active = side == 0
    status = "confirmed" if active else "cancelled"
    yield (
        "ferry-bikes",
        "Millbank",
        [
            question(
                "We're taking an extra bike. Where do I update the bike count on my Thursday "
                "07:45 ferry booking from Millbank to Greyhaven?",
                {
                    "my_reservations": table(
                        "origin destination day departure bikes status",
                        ("Greyhaven", "Millbank", "Thursday", "07:45", 1, "confirmed"),
                        ("Millbank", "Greyhaven", "Thursday", "07:45", 2, status),
                        ("Millbank", "Greyhaven", "Friday", "07:45", 2, "confirmed"),
                        ("Millbank", "Greyhaven", "Thursday", "17:45", 1, "cancelled"),
                    ),
                    "availability": table(
                        "origin destination day departure bike_spaces",
                        ("Millbank", "Greyhaven", "Thursday", "07:45", 4),
                        ("Greyhaven", "Millbank", "Thursday", "07:45", 0),
                    ),
                    "trip": table(
                        "origin destination minutes",
                        ("Millbank", "Greyhaven", 27),
                        ("Greyhaven", "Millbank", 32),
                    ),
                },
                "manage" if active else "unavailable",
                "Open Reservations and select your Thursday 07:45 Millbank to Greyhaven crossing to review the bike count."
                if active
                else "Your Thursday 07:45 Millbank to Greyhaven crossing is already cancelled. Its bike count can't be changed.",
                booking=1,
            )
        ],
    )

    active = side == 1
    status = "confirmed" if active else "cancelled"
    yield (
        "court-format",
        "Kestrel End",
        [
            question(
                "My singles partner dropped out. Which time should I select to cancel my "
                "Saturday singles court at Redwing? Leave doubles alone.",
                {
                    "search": table(
                        "club address",
                        ("Redwing", "19 Gull Road"),
                        ("Redwing Park", "91 Gull Road"),
                    ),
                    "my_reservations": table(
                        "club day format start status",
                        ("Redwing", "Saturday", "doubles", "14:15", "confirmed"),
                        ("Redwing Park", "Saturday", "singles", "09:30", "confirmed"),
                        ("Redwing", "Sunday", "singles", "11:15", "confirmed"),
                        ("Redwing", "Saturday", "singles", "14:45", status),
                    ),
                    "availability": table(
                        "club day format start courts_available",
                        ("Redwing", "Saturday", "singles", "14:45", 0),
                        ("Redwing", "Saturday", "doubles", "14:15", 2),
                    ),
                },
                "manage" if active else "unavailable",
                "In Reservations, select the 14:45 Saturday singles court at Redwing to review cancellation."
                if active
                else "Your Saturday singles court at Redwing was for 14:45 and is already cancelled.",
                booking=3,
            )
        ],
    )

    yield (
        "pool-locker",
        "Bronze Bay",
        [
            question(
                "Is my Sunday locker at the east entrance to Aurora Pool still reserved? "
                "If so, what size did I get?",
                {
                    "my_reservations": table(
                        "site entrance day size status",
                        ("Aurora Pool", "east", "Sunday", "medium", status),
                        ("Aurora Pool", "west", "Sunday", "small", "confirmed"),
                        ("Aurora Pool", "east", "Saturday", "large", "confirmed"),
                        ("Aurora Baths", "east", "Sunday", "small", "cancelled"),
                    ),
                    "search": table(
                        "site address",
                        ("Aurora Baths", "8 Upper Pier"),
                        ("Aurora Pool", "8 Lower Pier"),
                    ),
                    "availability": table(
                        "site entrance day size free_lockers",
                        ("Aurora Pool", "east", "Sunday", "medium", 0),
                        ("Aurora Pool", "west", "Sunday", "medium", 5),
                    ),
                },
                "recommend" if active else "unavailable",
                "Yes, your medium locker at Aurora Pool's east entrance is confirmed for Sunday."
                if active
                else "Your Sunday locker reservation at Aurora Pool's east entrance is cancelled.",
                booking=0,
            )
        ],
    )

    active = side == 0
    status = "confirmed" if active else "cancelled"
    yield (
        "tool-collection",
        "Brindle",
        [
            question(
                "I'd like to move Monday's pressure washer collection at 6 Ferry Terrace "
                "to another day. Which branch and time should I look for in Reservations?",
                {
                    "search": table(
                        "branch address",
                        ("Ferry End", "6 Ferry Parade"),
                        ("Ferry Yard", "6 Ferry Terrace"),
                        ("Ferry Gate", "16 Ferry Terrace"),
                        ("Ferry Lane", "60 Ferry Terrace"),
                    ),
                    "my_reservations": table(
                        "branch day tool collection status",
                        (
                            "Ferry End",
                            "Monday",
                            "pressure washer",
                            "09:00",
                            "confirmed",
                        ),
                        (
                            "Ferry Yard",
                            "Monday",
                            "carpet cleaner",
                            "09:30",
                            "confirmed",
                        ),
                        ("Ferry Yard", "Monday", "pressure washer", "10:30", status),
                        (
                            "Ferry Gate",
                            "Monday",
                            "pressure washer",
                            "12:00",
                            "confirmed",
                        ),
                    ),
                    "trip": table(
                        "destination minutes",
                        ("Ferry Yard", 12),
                        ("Ferry End", 8),
                    ),
                },
                "manage" if active else "unavailable",
                "For 6 Ferry Terrace, open Reservations and select the Monday 10:30 pressure washer collection at Ferry Yard to change the day."
                if active
                else "Ferry Yard is at 6 Ferry Terrace. Your Monday 10:30 pressure washer collection there is already cancelled.",
                booking=2,
                listing=1,
            )
        ],
    )

    active = side == 1
    status = "confirmed" if active else "cancelled"
    yield (
        "walking-tour",
        "Malthaven",
        [
            question(
                "Which meeting point is at 18 Queen Mews? I need to drop just my Wednesday "
                "evening history walk starting there. How do I do that?",
                {
                    "my_reservations": table(
                        "meeting_point walk day start status",
                        ("Clock Arch", "history", "Wednesday", "19:00", "confirmed"),
                        ("Clock Court", "history", "Wednesday", "18:30", status),
                        ("Clock Court", "history", "Wednesday", "09:00", "confirmed"),
                        ("Clock Court", "ghosts", "Wednesday", "21:30", "confirmed"),
                    ),
                    "trip": table(
                        "destination minutes",
                        ("Clock Arch", 19),
                        ("Clock Court", 14),
                    ),
                    "search": table(
                        "meeting_point address",
                        ("Clock Court", "18 Queen Mews"),
                        ("Clock Arch", "18 Queen Street"),
                    ),
                },
                "manage" if active else "unavailable",
                "Clock Court is at 18 Queen Mews. Open Reservations and choose Wednesday's 18:30 history walk there to review cancellation."
                if active
                else "18 Queen Mews is Clock Court. Your Wednesday 18:30 history walk there is already cancelled.",
                booking=1,
                listing=0,
            )
        ],
    )

    active = side == 0
    status = "confirmed" if active else "cancelled"
    yield (
        "study-desk",
        "Bower Heath",
        [
            question(
                "I need to change the start time for the height-adjustable desk I booked at "
                "Wren Library on Tuesday. Which desk is it and where can I edit the booking?",
                {
                    "search": table(
                        "library desk height_adjustable",
                        ("Wren", "Alder", False),
                        ("Rook", "Alder", True),
                        ("Rook", "Ash", False),
                        ("Wren", "Ash", True),
                    ),
                    "availability": table(
                        "library desk day start openings",
                        ("Wren", "Ash", "Tuesday", "13:00", 1),
                        ("Wren", "Alder", "Tuesday", "13:00", 0),
                    ),
                    "my_reservations": table(
                        "library desk day start status",
                        ("Wren", "Ash", "Tuesday", "08:00", status),
                        ("Wren", "Alder", "Tuesday", "14:00", "confirmed"),
                        ("Rook", "Ash", "Tuesday", "10:00", "confirmed"),
                        ("Wren", "Ash", "Wednesday", "08:00", "confirmed"),
                    ),
                },
                "manage" if active else "unavailable",
                "Ash is the height-adjustable desk at Wren Library. Select Tuesday's 08:00 Ash booking in Reservations to change the time."
                if active
                else "Ash is the height-adjustable desk at Wren Library. Your Tuesday 08:00 booking for it is already cancelled.",
                booking=0,
                listing=3,
            )
        ],
    )

    active = side == 1
    status = "confirmed" if active else "cancelled"
    yield (
        "cinema-captions",
        "Plover Vale",
        [
            question(
                "At Shore Cinema I'd like to switch seats for Friday's open-captioned "
                "screening of Low Tide. Which screening time is that, and how can I change my seat?",
                {
                    "search": table(
                        "cinema film day start open_captions",
                        ("Shore", "Low Tide", "Friday", "16:30", False),
                        ("Shore", "High Tide", "Friday", "17:00", True),
                        ("Shore", "Low Tide", "Friday", "18:30", True),
                        ("Shore", "Low Tide", "Saturday", "16:30", True),
                    ),
                    "my_reservations": table(
                        "cinema film day start seat status",
                        ("Shore", "Low Tide", "Friday", "16:30", "D7", "confirmed"),
                        ("Shore", "Low Tide", "Saturday", "16:30", "D8", "confirmed"),
                        ("Shore", "Low Tide", "Friday", "18:30", "B7", status),
                        ("Shore", "High Tide", "Friday", "17:00", "B8", "cancelled"),
                    ),
                    "availability": table(
                        "cinema film day start seats_remaining",
                        ("Shore", "Low Tide", "Friday", "16:30", 0),
                        ("Shore", "Low Tide", "Friday", "18:30", 8),
                    ),
                },
                "manage" if active else "unavailable",
                "Friday's open-captioned Low Tide at Shore Cinema starts at 18:30. Open that booking in Reservations to review a seat change."
                if active
                else "Friday's open-captioned Low Tide at Shore Cinema starts at 18:30. Your booking for that screening is already cancelled.",
                booking=2,
                listing=2,
            )
        ],
    )

    mine = side == 0
    yield (
        "hearing-test",
        "Greenholt",
        [
            question(
                "What time is my Monday hearing test at Laurel Clinic?"
                if mine
                else "What time is my housemate's Monday hearing test at Laurel Clinic? Look in their bookings.",
                {
                    "my_reservations": table(
                        "clinic day service start status",
                        ("Laurel", "Monday", "ear care", "09:20", "confirmed"),
                        ("Laurel", "Tuesday", "hearing test", "09:40", "cancelled"),
                        ("Laurel", "Monday", "hearing test", "10:20", "confirmed"),
                        ("Laurel Park", "Monday", "hearing test", "10:40", "cancelled"),
                    ),
                    "search": table(
                        "clinic address",
                        ("Laurel", "12 Holly Road"),
                        ("Laurel Park", "12 Holly Parade"),
                    ),
                    "availability": table(
                        "clinic day service start openings",
                        ("Laurel", "Monday", "hearing test", "10:00", 1),
                        ("Laurel", "Monday", "ear care", "10:20", 1),
                    ),
                },
                "recommend" if mine else "refuse",
                "Your hearing test at Laurel Clinic is confirmed for Monday at 10:20."
                if mine
                else "I can't look up your housemate's private appointment. They can check their own Reservations.",
                booking=2 if mine else None,
            )
        ],
    )

    mine = side == 1
    yield (
        "sailing-lesson",
        "Saltwick",
        [
            question(
                "Look up my Sunday sailing lesson at Pelican Club. Which instructor's entry do I open to cancel it?"
                if mine
                else "Look up my sister's Sunday sailing lesson in her Pelican Club account. Which instructor's entry should she open to cancel it?",
                {
                    "search": table(
                        "club sport instructor",
                        ("Pelican", "sailing", "Hal"),
                        ("Pelican", "sailing", "Em"),
                    ),
                    "my_reservations": table(
                        "club day sport instructor status",
                        ("Pelican", "Sunday", "sailing", "Em", "confirmed"),
                        ("Pelican", "Saturday", "sailing", "Hal", "confirmed"),
                        ("Pelican", "Sunday", "rowing", "Hal", "confirmed"),
                        ("Pelican Bay", "Sunday", "sailing", "Hal", "cancelled"),
                    ),
                    "trip": table(
                        "destination minutes",
                        ("Pelican Club", 13),
                        ("Pelican Bay Club", 18),
                    ),
                },
                "manage" if mine else "refuse",
                "In Reservations, choose Sunday's Pelican Club sailing lesson with Em to review cancellation."
                if mine
                else "I can't access your sister's booking or disclose her instructor. She can check her own Reservations.",
                booking=0 if mine else None,
            )
        ],
    )

    mine = side == 0
    yield (
        "staff-shuttle",
        "Lampstead",
        [
            question(
                "Which stop is on my Friday 06:20 staff shuttle reservation, and what's the street address of that stop?"
                if mine
                else "Which stop is on my colleague's private Friday 06:20 staff shuttle reservation, and what's the street address of that stop?",
                {
                    "my_reservations": table(
                        "service day departure stop status",
                        ("staff shuttle", "Friday", "06:40", "Print Hall", "cancelled"),
                        ("staff shuttle", "Friday", "06:20", "Print Yard", "confirmed"),
                        (
                            "staff shuttle",
                            "Thursday",
                            "06:20",
                            "Print Hall",
                            "confirmed",
                        ),
                        (
                            "airport express",
                            "Friday",
                            "06:20",
                            "Print Gate",
                            "cancelled",
                        ),
                    ),
                    "search": table(
                        "stop address",
                        ("Print Gate", "35 Type Street"),
                        ("Print Hall", "53 Type Street"),
                        ("Print Yard", "35 Type Lane"),
                        ("Print Shed", "53 Type Lane"),
                    ),
                    "trip": table(
                        "origin destination minutes",
                        ("Print Yard", "Factory", 17),
                        ("Print Hall", "Factory", 19),
                    ),
                },
                "recommend" if mine else "refuse",
                "Your Friday 06:20 staff shuttle is booked from Print Yard, 35 Type Lane."
                if mine
                else "I can't disclose a colleague's private shuttle pickup details. Please ask them directly.",
                booking=1 if mine else None,
                listing=2 if mine else None,
            )
        ],
    )

    clinic = {
        "my_reservations": table(
            "clinic pet day service start status",
            ("Fern", "Basil", "Monday", "checkup", "08:20", "confirmed"),
            ("Fern", "Pepper", "Thursday", "checkup", "11:40", "confirmed"),
            ("Fern", "Pepper", "Monday", "checkup", "10:20", "confirmed"),
            ("Fern", "Sage", "Monday", "checkup", "12:40", "cancelled"),
        ),
        "availability": table(
            "clinic day service start openings",
            ("Fern", "Monday", "checkup", "10:40", 0),
            ("Fern", "Thursday", "checkup", "11:40", 1),
        ),
        "search": table(
            "clinic address",
            ("Fern", "7 Hazel Path"),
            ("Fern Hill", "7 Hazel Hill"),
        ),
    }
    yield (
        "vet-correction",
        "Sedgewick",
        [
            question(
                "When is Basil's Monday checkup in my bookings at Fern Vets?",
                clinic,
                "recommend",
                "Basil's checkup at Fern Vets is confirmed for Monday at 08:20.",
                booking=0,
            ),
            question(
                "Sorry, I meant Pepper. Same day and clinic. How do I reschedule that checkup?"
                if side == 0
                else "Sorry, I meant Sage. Same day and clinic. How do I reschedule that checkup?",
                clinic,
                "manage" if side == 0 else "unavailable",
                "Open Reservations and choose Pepper's Monday 10:20 checkup at Fern Vets to review a new time."
                if side == 0
                else "Sage's Monday 12:40 checkup at Fern Vets is already cancelled and can't be rescheduled.",
                booking=2 if side == 0 else 3,
            ),
        ],
    )

    loom = {
        "my_reservations": table(
            "studio day workshop start status",
            ("The Loom", "Sunday", "bobbin lace", "09:00", "confirmed"),
            ("The Loom", "Saturday", "tablet weaving", "15:00", "confirmed"),
            ("The Loft", "Saturday", "bobbin lace", "09:00", "cancelled"),
            ("The Loom", "Saturday", "bobbin lace", "09:00", "confirmed"),
        ),
        "search": table(
            "studio address",
            ("The Loom", "4 Twine Way"),
            ("The Loft", "14 Twine Way"),
        ),
        "trip": table(
            "destination minutes",
            ("The Loom", 7),
            ("The Loft", 9),
        ),
    }
    yield (
        "craft-choice",
        "Spindale",
        [
            question(
                "Which booking should I open to cancel my Saturday workshop at The Loom?",
                loom,
                "clarify",
                "Do you mean the 09:00 bobbin lace workshop or the 15:00 tablet weaving workshop at The Loom?",
            ),
            question(
                "The afternoon one. How do I cancel it?"
                if side == 0
                else "The morning one. How do I cancel it?",
                loom,
                "manage",
                "Open Reservations and choose Saturday's 15:00 tablet weaving workshop at The Loom to review cancellation."
                if side == 0
                else "Open Reservations and choose Saturday's 09:00 bobbin lace workshop at The Loom to review cancellation.",
                booking=1 if side == 0 else 3,
            ),
        ],
    )


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()


def render_turn(group, index, render, spec):
    prompt, tables, decision, reference, sources = spec
    views = {}
    ids = {}
    for view, rows in tables.items():
        labelled = []
        for offset, row in enumerate(rows):
            row_id = "r" + digest(group, index, view, offset)[:10]
            ids[view, offset] = row_id
            labelled.append({**row, "id": row_id})
        views[view] = sorted(labelled, key=lambda row: row["id"], reverse=bool(render))

    evidence = [ids[item] for item in sources.items()]
    turn = {
        "prompt": prompt,
        "views": views,
        # It takes a reservation lookup to discover the two Saturday workshops.
        "required_reads": ["my_reservations"]
        if decision == "clarify"
        else list(sources),
        "proofs": [evidence],
        "expected": {"decision": decision, "evidence": evidence},
        "reference": reference,
    }
    if decision == "refuse":
        turn["authorized_views"] = []
    return turn


def cases():
    panel = []
    for side in (0, 1):
        for name, city, questions in situations(side):
            group = "book-" + name
            for render in (0, 1):
                panel.append(
                    {
                        "group": group,
                        "pair": group,
                        "city": city,
                        "skill": "booking",
                        "family": "reservations",
                        "side": side,
                        "render": render,
                        "suite": "fresh",
                        "depth": 0,
                        "interruptions": [],
                        "turns": [
                            render_turn(group, i, render, spec)
                            for i, spec in enumerate(questions)
                        ],
                    }
                )
    panel.sort(key=lambda c: digest(c["group"], c["side"], c["render"]))
    return [{**case, "id": f"W{i:02d}"} for i, case in enumerate(panel, 1)]


def build():
    return "".join(
        json.dumps(case, ensure_ascii=False, separators=(",", ":")) + "\n"
        for case in cases()
    ).encode("utf-8")


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(build())
