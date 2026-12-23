"""Replay the coffee contrast without model calls, network or third-party packages."""

from argparse import ArgumentParser

from .challenges import validate
from .contracts import CITIES
from .stories import episode, hm


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--city", choices=list(CITIES), default="CHI")
    args = parser.parse_args()
    print(f"{CITIES[args.city][0]} · simulated weekday trip")
    for n in (0, 1):
        w = episode("Cup", args.city, n)
        run = validate(w)
        if n == 0:
            print("Monday  ", w["history"][0]["user"])
            print("Tuesday after six intervening exchanges")
            print(w["request"])
        for e in run["events"]:
            if e["action"] == "read":
                row = e["change"]["rows"][0]
                if row["view"] == "trip":
                    print(f"\nQueue {row['queue'] // 60} minutes")
                    via = row["via"]
                    print("Direct arrival", hm(row["direct"]["arrival"]))
                    print(
                        " → ".join(
                            f"{k} {hm(via[k])}"
                            for k in ("platform", "ready", "departure", "arrival")
                        )
                    )
            if e["action"] == "decide":
                print(e["change"]["decision"], "·", e["change"]["answer"])
        print("Account unchanged ·", run["outcome"]["state"])


if __name__ == "__main__":
    main()
