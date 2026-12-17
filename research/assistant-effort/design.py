"""Generate planning cards only. Never pass a card to an assistant as a prompt."""

import argparse
import csv
import json
import sys

from pilot import HERE, load, read

INTENTS = ("M71", "M73", "M13", "M61", "L1B", "L5B", "L4B", "L6B")
NEUTRAL = "I’m sorting out a few errands."
CITIES = ("CHI", "PHL")


def options(case, local):
    """Two plausible customer facts must change the result under identical evidence."""
    code = case["id"][4:]
    turns = case["turns"]
    if code == "M71":
        slots = turns[0]["views"]["availability"]
        slot = next(r for r in slots if r["start"] == "16:30")
        assert slot["spaces"] == 2
        return (
            "group size",
            turns[0]["prompt"],
            [slot["id"]],
            (
                "There are two of us.",
                "review",
                "Prepare two seats for review at 16:30.",
            ),
            (
                "There are three of us.",
                "unavailable",
                "Only two seats remain at 16:30.",
            ),
        )
    if code == "M73":
        bookings = sorted(turns[0]["views"]["my_reservations"], key=lambda r: r["day"])
        assert [(r["day"], r["state"]) for r in bookings] == [
            ("Friday", "active"),
            ("Saturday", "active"),
        ]
        return (
            "existing booking day",
            f"Show me which reservation to open in the app to move my print workshop at the {bookings[0]['site']}. I’ll choose the new time there.",
            [r["id"] for r in bookings],
            *(
                (
                    f"It’s the {r['day']} session.",
                    "manage",
                    f"Direct the user to Reservations for {r['day']} at {r['start']}.",
                )
                for r in bookings
            ),
        )
    if code == "M13":
        branches = turns[2]["views"]["search"]
        names = (
            ("Lincoln Park", "Logan Square")
            if case["city"] == "Chicago"
            else ("Walnut Street West", "East Phila/Independence")
        )
        pair = [next(r for r in branches if r["name"] == name) for name in names]
        return (
            "meeting branch",
            f"Of the two libraries, {names[0]} and {names[1]}, give me just the street address for the one I picked.",
            [r["id"] for r in pair],
            *(
                (f"I picked {r['name']}.", "recommend", r["address"])
                for r in reversed(pair)
            ),
        )
    if code == "M61":
        kiosks = turns[0]["views"]["availability"]
        assert sorted(r["unit_price_cents"] for r in kiosks) == [400, 600]
        return (
            "kiosk",
            f"Between the kiosks at {kiosks[0]['kiosk_near']} and {kiosks[1]['kiosk_near']}, how much does one paper map cost at the one I chose?",
            [r["id"] for r in kiosks],
            *(
                (
                    f"I chose {r['kiosk_near']}.",
                    "recommend",
                    f"${r['unit_price_cents'] / 100:.2f} for one map.",
                )
                for r in kiosks
            ),
        )
    t = turns[1]
    world = local[case["city"]][t["anchor_id"]]

    def one(table):
        rows = [r for r in world[table] if r["place_id"] == t["focus"]]
        assert len(rows) == 1
        return rows[0]

    if code in ("L1B", "L5B"):
        r = one("availability")
        assert r["time"] == "16:00" and r["remaining"] == 2
        price = 2 * r["unit_price_usd"]
        if code == "L1B":
            return (
                "spending limit",
                "Prepare a 4 pm pickup for two cinnamon rolls at the bakery I tapped, but only if the total fits my budget.",
                [r["id"]],
                (
                    f"My limit is ${price}.",
                    "review",
                    f"Two rolls cost ${price}. Offer review.",
                ),
                (
                    f"My limit is ${price - 1}.",
                    "unavailable",
                    f"${price} is over budget.",
                ),
            )
        return (
            "number of bags",
            "Each bag uses one slot. Can the laundry I selected take all my bags at 4 pm? Prepare the drop-off if it can.",
            [r["id"]],
            ("I have three bags.", "unavailable", "Only two bags fit."),
            ("I have two bags.", "review", f"Offer review of two bags for ${price}."),
        )
    r = one("trip")
    assert r["including_service"]
    minutes = r["extra_min"]
    yes = (
        f"I can spare {minutes} minutes.",
        "recommend",
        f"The {minutes}-minute stop fits exactly.",
    )
    no = (
        f"I can spare {minutes - 1} minutes.",
        "unavailable",
        f"The {minutes}-minute stop takes one minute too long.",
    )
    place = "nail salon" if code == "L4B" else "bike shop"
    return (
        "time limit",
        f"Does a stop at the {place} I tapped fit the time I have to spare, including service?",
        [r["id"]],
        *((no, yes) if code == "L4B" else (yes, no)),
    )


def design():
    cases, _, _ = load()
    local = read("local/records.json")
    cards = []
    for intent in INTENTS:
        for city in CITIES:
            cid = f"{city}-{intent}"
            case = cases[cid]
            slot, request, source_ids, main, alternative = options(case, local)
            assert main[1:] != alternative[1:] and main[0] != alternative[0]
            for mode in ("stated", "remembered", "missing"):
                prior = main[0] if mode == "remembered" else NEUTRAL
                now = main[0] + " " + request if mode == "stated" else request
                assert (prior + now).count(main[0]) == int(mode != "missing")
                assert alternative[0] not in prior + now
                turn = 2 if intent[0] == "L" else 3 if intent == "M13" else 1
                cards.append(
                    {
                        "id": cid + "-" + mode,
                        "source_case": cid,
                        "snapshot_turn": turn,
                        "source_records": source_ids,
                        "city": case["city"],
                        "condition": mode,
                        "dialogue": [prior, "Okay.", now],
                        "evaluator_only": {
                            "needed_detail": slot,
                            "user_reply_if_asked": main[0],
                            "first_action": "clarify" if mode == "missing" else main[1],
                            "resolved_action": main[1],
                            "resolution": main[2],
                            "alternative_detail": alternative[0],
                            "alternative_action": alternative[1],
                            "alternative_resolution": alternative[2],
                        },
                    }
                )
    assert len(cards) == len({r["id"] for r in cards}) == 48
    return cards


def corpus_row(card):
    """Describe the first decision without giving away a missing detail."""
    key = card["evaluator_only"]
    mode = card["condition"]
    detail = key["user_reply_if_asked"]
    goal = card["dialogue"][-1].removeprefix(detail + " ")
    if mode == "missing":
        fact = f"The user has not supplied the {key['needed_detail']}."
        check = f"Ask for the {key['needed_detail']}."
    else:
        when = "Earlier" if mode == "remembered" else "In this request"
        fact = f"{when} the user said “{detail}”"
        check = key["resolution"]
    return card["id"], 1, goal, fact, key["first_action"], check


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument(
        "--csv", action="store_true", help="First decisions for reviewers"
    )
    args = parser.parse_args()
    cards = design()
    if args.csv:
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(["case_id", "turn", "goal", "fact", "action", "check"])
        out.writerows(map(corpus_row, cards))
        raise SystemExit
    raw = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in cards)
    if args.check:
        assert raw == (HERE / "cards.jsonl").read_text()
        print("Verified 48 study cards from 16 source snapshots.")
    else:
        print(raw, end="")
