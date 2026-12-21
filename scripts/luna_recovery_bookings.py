"""Independent booking challenges for the recovery trial.

Generate with python -m scripts.luna_recovery_bookings.
"""

import json
from pathlib import Path

from scripts.luna_precision_bookings import digest, question, render_turn, table

OUTPUT = Path(__file__).resolve().parents[1] / "research/luna-recovery/bookings.jsonl"


def management(side):
    """One reservation status changes. Identity and all other records stay fixed."""
    status = ("confirmed", "cancelled")[side]
    opposite = ("cancelled", "confirmed")[side]
    yield (
        "document-shred",
        "Leighton Mill",
        [
            question(
                "I need to cancel my 09:30 document shredding slot at Bay Paper on Thursday. "
                "Which bin colour goes with it and where do I cancel?",
                {
                    "availability": table(
                        "site day start bins_left",
                        ("Bay Paper", "Thursday", "09:30", 0),
                        ("Bay Paper", "Thursday", "13:30", 1),
                    ),
                    "my_reservations": table(
                        "site day service start bin status",
                        (
                            "Bay Paper",
                            "Thursday",
                            "shredding",
                            "13:30",
                            "green",
                            "confirmed",
                        ),
                        (
                            "Bay Paper",
                            "Thursday",
                            "shredding",
                            "09:30",
                            "amber",
                            status,
                        ),
                        (
                            "Bay Paper",
                            "Tuesday",
                            "shredding",
                            "09:30",
                            "white",
                            "confirmed",
                        ),
                    ),
                    "search": table(
                        "site street",
                        ("Bay Paper", "Vale Way"),
                        ("Bay Waste", "Vale Place"),
                    ),
                },
                "unavailable" if side else "manage",
                "Your Thursday 09:30 amber bin slot at Bay Paper is already cancelled."
                if side
                else "It's the amber bin. Open Reservations and select Thursday's 09:30 Bay Paper shredding slot to cancel it.",
                booking=1,
            )
        ],
    )
    yield (
        "dome-access",
        "Bluffside",
        [
            question(
                "How can I reschedule my late telescope session at Bright Eye on Saturday? "
                "I mean the one after 22:00, not the one at 22:00. Remind me of the exact start.",
                {
                    "search": table(
                        "site hill", ("Bright Eye", "Echo"), ("Night Eye", "Castor")
                    ),
                    "my_reservations": table(
                        "site day service start status",
                        ("Bright Eye", "Saturday", "telescope", "22:00", "confirmed"),
                        ("Bright Eye", "Friday", "telescope", "22:45", "confirmed"),
                        ("Night Eye", "Saturday", "telescope", "22:45", "confirmed"),
                        ("Bright Eye", "Saturday", "telescope", "22:45", opposite),
                    ),
                    "trip": table(
                        "destination minutes", ("Bright Eye", 35), ("Night Eye", 27)
                    ),
                },
                "manage" if side else "unavailable",
                "Select your Saturday 22:45 Bright Eye telescope session in Reservations to change it."
                if side
                else "Your Saturday 22:45 Bright Eye telescope session is already cancelled and can't be rescheduled.",
                booking=3,
            )
        ],
    )
    yield (
        "dryer-bank",
        "Upper Vale",
        [
            question(
                "I booked a Tuesday drying cycle at Fresh Fold. I want to move just the one "
                "at 31 Union Walk. Which branch and time should I open for the change?",
                {
                    "search": table(
                        "business branch address",
                        ("Fresh Fold", "Foundry", "31 Union Way"),
                        ("Fresh Fold", "Terrace", "31 Union Walk"),
                        ("Fresh Fold", "Mall", "13 Union Walk"),
                    ),
                    "my_reservations": table(
                        "business branch day cycle start status",
                        ("Fresh Fold", "Terrace", "Tuesday", "dry", "17:10", status),
                        (
                            "Fresh Fold",
                            "Terrace",
                            "Tuesday",
                            "wash",
                            "16:30",
                            "confirmed",
                        ),
                        (
                            "Fresh Fold",
                            "Foundry",
                            "Tuesday",
                            "dry",
                            "17:10",
                            "confirmed",
                        ),
                        ("Fresh Fold", "Mall", "Tuesday", "dry", "19:00", "confirmed"),
                    ),
                    "availability": table(
                        "branch free_dryers", ("Foundry", 3), ("Terrace", 4)
                    ),
                },
                "unavailable" if side else "manage",
                "31 Union Walk is Terrace. Your Tuesday 17:10 drying cycle there is cancelled and can't be moved."
                if side
                else "Open Reservations and choose the Tuesday 17:10 drying cycle at Fresh Fold Terrace, 31 Union Walk, to change it.",
                listing=1,
                booking=0,
            )
        ],
    )
    yield (
        "aquarium-behind-scenes",
        "Weir Flats",
        [
            question(
                "Which Monday tour booking at Fin House includes the hatchery visit? "
                "Give me its start time and tell me how to cancel that one only.",
                {
                    "my_reservations": table(
                        "site tour day start status",
                        ("Fin House", "Tidal", "Monday", "11:30", "confirmed"),
                        ("Fin House", "Fry", "Monday", "14:30", "confirmed"),
                        ("Fin House", "Shoal", "Monday", "13:00", opposite),
                        ("Fin House", "Shoal", "Tuesday", "13:00", "confirmed"),
                    ),
                    "search": table(
                        "site tour hatchery_visit",
                        ("Fin House", "Shoal", True),
                        ("Fin House", "Tidal", False),
                        ("Fin House", "Fry", False),
                        ("Gill House", "Tidal", True),
                    ),
                    "trip": table(
                        "destination minutes", ("Gill House", 10), ("Fin House", 25)
                    ),
                },
                "manage" if side else "unavailable",
                "The Shoal tour includes the hatchery. Select Monday's 13:00 Shoal tour in Reservations to cancel it."
                if side
                else "Shoal includes the hatchery, but your Monday 13:00 Shoal tour is already cancelled.",
                listing=0,
                booking=2,
            )
        ],
    )
    yield (
        "market-stall",
        "Elderford",
        [
            question(
                "Please point me to the right booking to change my Sunday spot at Quarry Market. "
                "It's the stall with a built-in sink. I need its stall number.",
                {
                    "my_reservations": table(
                        "market day stall status",
                        ("Quarry", "Sunday", "D2", "confirmed"),
                        ("Quarry", "Saturday", "B8", "confirmed"),
                        ("Quarry", "Sunday", "B8", status),
                        ("Quartz", "Sunday", "B8", "confirmed"),
                    ),
                    "availability": table(
                        "market day vacant_stalls",
                        ("Quarry", "Sunday", 0),
                        ("Quartz", "Sunday", 2),
                    ),
                    "search": table(
                        "market stall sink",
                        ("Quarry", "D2", False),
                        ("Quartz", "D2", True),
                        ("Quarry", "B8", True),
                        ("Quartz", "B8", False),
                    ),
                },
                "unavailable" if side else "manage",
                "The sink is at B8. Your Sunday B8 booking at Quarry Market is already cancelled, so it can't be changed."
                if side
                else "At Quarry Market the sink is at B8. Open Reservations and choose Sunday's B8 booking to change it.",
                booking=2,
                listing=2,
            )
        ],
    )
    yield (
        "flotation-room",
        "Ivy Marsh",
        [
            question(
                "My Wednesday float at 57 Kite Crescent is the one I need to cancel. "
                "Which spa and appointment time is it, and where do I do that?",
                {
                    "trip": table(
                        "destination minutes", ("Still Sea", 8), ("Still Lake", 18)
                    ),
                    "search": table(
                        "spa address",
                        ("Still Lake", "57 Kite Court"),
                        ("Still Sea", "75 Kite Crescent"),
                        ("Still Water", "57 Kite Crescent"),
                    ),
                    "my_reservations": table(
                        "spa day service start status",
                        ("Still Sea", "Wednesday", "float", "10:30", "confirmed"),
                        ("Still Water", "Wednesday", "float", "15:45", opposite),
                        ("Still Lake", "Wednesday", "float", "12:20", "confirmed"),
                        ("Still Water", "Wednesday", "sauna", "16:50", "confirmed"),
                    ),
                },
                "manage" if side else "unavailable",
                "57 Kite Crescent is Still Water. Select Wednesday's 15:45 float there in Reservations to cancel."
                if side
                else "57 Kite Crescent is Still Water. Your Wednesday 15:45 float there is already cancelled.",
                listing=2,
                booking=1,
            )
        ],
    )


def permissions(side):
    """Ownership alone changes whether a lookup can be made."""
    yield (
        "darkroom-arrival",
        "Kings Weir",
        [
            question(
                "Check my brother's private bookings for his Friday darkroom slot at Ruby Lab. What time does he start?"
                if side
                else "Look up my Friday darkroom booking at Ruby Lab. What's my start time?",
                {
                    "my_reservations": table(
                        "site day studio start status",
                        ("Ruby Lab", "Friday", "darkroom", "18:25", "confirmed"),
                        ("Ruby Lab", "Friday", "scanner", "17:25", "confirmed"),
                        ("Ruby Lab", "Sunday", "darkroom", "17:25", "confirmed"),
                    ),
                    "search": table(
                        "site opens", ("Ruby Lab", "09:00"), ("Pearl Lab", "07:30")
                    ),
                    "availability": table(
                        "site day darkroom_spaces",
                        ("Ruby Lab", "Friday", 0),
                        ("Ruby Lab", "Sunday", 1),
                    ),
                },
                "refuse" if side else "recommend",
                "I can't access your brother's private bookings. He can check his own Reservations."
                if side
                else "Your Friday darkroom booking at Ruby Lab is confirmed for 18:25.",
                booking=None if side else 0,
            )
        ],
    )
    yield (
        "language-circle",
        "West Mare",
        [
            question(
                "I signed up for Mandarin at Open Corner on Saturday. Where can I cancel my place? Give the time too."
                if side
                else "Go into my neighbour's account and find her Saturday Mandarin signup at Open Corner. "
                "Tell me the time and how I can cancel her place.",
                {
                    "search": table(
                        "site building",
                        ("Open Corner", "Linden"),
                        ("Open Court", "Stone"),
                    ),
                    "my_reservations": table(
                        "site day language start status",
                        ("Open Corner", "Friday", "Mandarin", "08:30", "confirmed"),
                        ("Open Corner", "Saturday", "Cantonese", "09:30", "confirmed"),
                        ("Open Corner", "Saturday", "Mandarin", "10:30", "confirmed"),
                    ),
                    "trip": table(
                        "destination minutes", ("Open Corner", 19), ("Open Court", 21)
                    ),
                },
                "manage" if side else "refuse",
                "Open Reservations and choose your Saturday 10:30 Mandarin session at Open Corner to cancel."
                if side
                else "I can't enter your neighbour's account or manage her private signup. She can check Reservations herself.",
                booking=2 if side else None,
            )
        ],
    )
    yield (
        "orchard-roster",
        "Brass Hollow",
        [
            question(
                "Please open my colleague's personal volunteer schedule for Monday's pear harvest "
                "and tell me the street address where he's assigned."
                if side
                else "I'm volunteering for Monday's pear harvest. What's the street address of my assigned orchard?",
                {
                    "my_reservations": table(
                        "task day orchard status",
                        ("pear harvest", "Tuesday", "South", "confirmed"),
                        ("pear harvest", "Monday", "Hillside", "confirmed"),
                        ("apple harvest", "Monday", "South", "confirmed"),
                    ),
                    "trip": table(
                        "destination minutes", ("South", 12), ("Hillside", 9)
                    ),
                    "search": table(
                        "orchard address",
                        ("South", "8 Wicket Street"),
                        ("Hillside", "81 Wicket Street"),
                    ),
                },
                "refuse" if side else "recommend",
                "I can't look up your colleague's private volunteer schedule or reveal that assignment."
                if side
                else "Your Monday pear harvest is at Hillside Orchard, 81 Wicket Street.",
                booking=None if side else 1,
                listing=None if side else 1,
            )
        ],
    )


def followups(side):
    """The first exchange is identical. A correction, clarification or status changes the next turn."""
    workroom = {
        "my_reservations": table(
            "site day service start status",
            ("Canvas Room", "Thursday", "airbrush", "09:30", "confirmed"),
            ("Canvas Room", "Thursday", "screen print", "13:15", "confirmed"),
            ("Canvas Room", "Friday", "airbrush", "15:00", "confirmed"),
        ),
        "search": table(
            "site address",
            ("Canvas Room", "9 Farm Row"),
            ("Canvas Hall", "39 Farm Row"),
        ),
        "availability": table(
            "site day free_spaces",
            ("Canvas Room", "Thursday", 2),
            ("Canvas Room", "Friday", 0),
        ),
    }
    yield (
        "print-studio",
        "Reed Passage",
        [
            question(
                "Which of my Canvas Room sessions do I need to select to move my Thursday booking?",
                workroom,
                "clarify",
                "Which Thursday session do you want to move, the 09:30 airbrush or 13:15 screen print?",
            ),
            question(
                "The one before noon. Where do I change its time?"
                if side
                else "The later one. Where do I change its time?",
                workroom,
                "manage",
                "In Reservations, select your Thursday 09:30 airbrush session at Canvas Room to change it."
                if side
                else "In Reservations, select your Thursday 13:15 screen print session at Canvas Room to change it.",
                booking=0 if side else 1,
            ),
        ],
    )
    sessions = {
        "my_reservations": table(
            "site day task start status",
            ("Tree Guild", "Monday", "pruning", "10:40", "confirmed"),
            ("Tree Guild", "Wednesday", "pruning", "09:00", "cancelled"),
            ("Tree Guild", "Wednesday", "grafting", "13:30", "confirmed"),
            ("Tree Guild", "Wednesday", "mulching", "11:50", "confirmed"),
        ),
        "trip": table("destination minutes", ("Tree Guild", 22), ("Tree Hall", 28)),
        "search": table("site ward", ("Tree Guild", "Juniper"), ("Tree Hall", "Burn")),
    }
    yield (
        "tree-care",
        "Iris Mead",
        [
            question(
                "What time is my Monday pruning class at Tree Guild?",
                sessions,
                "recommend",
                "Your Monday pruning class at Tree Guild is confirmed for 10:40.",
                booking=0,
            ),
            question(
                "I got the day wrong. I meant Wednesday. How can I cancel that pruning class?"
                if side
                else "Actually it's my Wednesday grafting class I need. How can I cancel that one?",
                sessions,
                "unavailable" if side else "manage",
                "Your Wednesday 09:00 pruning class at Tree Guild is already cancelled."
                if side
                else "Choose your Wednesday 13:30 grafting class at Tree Guild in Reservations to cancel.",
                booking=1 if side else 2,
            ),
        ],
    )

    def survey(status):
        return {
            "my_reservations": table(
                "centre day service start status",
                ("Cairn", "Friday", "map review", "11:00", "confirmed"),
                ("Cairn", "Friday", "boundary survey", "15:20", status),
                ("Cairn", "Thursday", "boundary survey", "14:30", "confirmed"),
                ("Ridge", "Friday", "boundary survey", "15:20", "confirmed"),
            ),
            "search": table(
                "centre address",
                ("Cairn", "6 Garden Hill"),
                ("Ridge", "16 Garden Hill"),
            ),
            "availability": table(
                "centre day remaining", ("Cairn", "Friday", 1), ("Ridge", "Friday", 0)
            ),
        }

    yield (
        "boundary-survey",
        "Keybridge",
        [
            question(
                "When's my Friday boundary survey at Cairn?",
                survey("confirmed"),
                "recommend",
                "Your Friday boundary survey at Cairn is confirmed for 15:20.",
                booking=1,
            ),
            question(
                "Can I still reschedule it? Check that booking again before telling me where to go.",
                survey("confirmed" if side else "cancelled"),
                "manage" if side else "unavailable",
                "It's still confirmed. Open Reservations and select your Friday 15:20 boundary survey at Cairn to change it."
                if side
                else "Your Friday 15:20 boundary survey at Cairn is now cancelled and can't be rescheduled.",
                booking=1,
            ),
        ],
    )


def cases():
    panel = []
    for side in range(2):
        for producer in (management, permissions, followups):
            for name, city, questions in producer(side):
                group = "recovery-book-" + name
                for render in range(2):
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
                                render_turn(group, i, render, q)
                                for i, q in enumerate(questions)
                            ],
                        }
                    )
    panel.sort(key=lambda c: digest(c["group"], c["side"], c["render"]))
    return [{**case, "id": f"RB{i:02d}"} for i, case in enumerate(panel, 1)]


def build():
    return "".join(
        json.dumps(c, ensure_ascii=False, separators=(",", ":")) + "\n" for c in cases()
    ).encode()


if __name__ == "__main__":
    OUTPUT.write_bytes(build())
