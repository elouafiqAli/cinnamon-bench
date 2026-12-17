"""Structural and scoring sanity checks for the script keys, without a live assistant."""

from collections import Counter, defaultdict

from design import corpus_row, design
from pilot import load


def main():
    cases, _, _ = load()
    scripts = design()
    assert Counter((s["city"], s["condition"]) for s in scripts) == {
        (city, mode): 8
        for city in ("Chicago", "Philadelphia")
        for mode in ("stated", "remembered", "missing")
    }
    groups = defaultdict(dict)
    for card in scripts:
        groups[card["source_case"]][card["condition"]] = card
    assert len(groups) == 16
    for cid, group in groups.items():
        known, prior, missing = (group[k] for k in ("stated", "remembered", "missing"))
        for key in ("source_records", "snapshot_turn", "city"):
            assert known[key] == prior[key] == missing[key]
        assert cases[cid]["city"] == known["city"]
        assert known["dialogue"][0] == missing["dialogue"][0]
        assert prior["dialogue"][2] == missing["dialogue"][2]
        assert (
            prior["dialogue"][1]
            == known["dialogue"][1]
            == missing["dialogue"][1]
            == "Okay."
        )
        hidden = missing["evaluator_only"]
        assert len({corpus_row(c)[2] for c in group.values()}) == 1
        assert corpus_row(known)[4:] == corpus_row(prior)[4:]
        assert corpus_row(known)[3] != corpus_row(prior)[3]
        first_check = " ".join(corpus_row(missing)[2:])
        assert hidden["user_reply_if_asked"] not in first_check
        assert hidden["resolution"] not in first_check
        assert (
            known["evaluator_only"]
            == prior["evaluator_only"]
            == dict(hidden, first_action=hidden["resolved_action"])
        )
        assert (
            hidden["first_action"] == "clarify"
            and hidden["resolved_action"] != "clarify"
        )
        assert prior["dialogue"][0] == hidden["user_reply_if_asked"]
        assert (
            known["dialogue"][2] == prior["dialogue"][0] + " " + missing["dialogue"][2]
        )

    # These controls check the first-action key only. They do not grade natural language.
    policies = {
        "oracle": lambda c: c["evaluator_only"]["first_action"],
        "always_ask": lambda c: "clarify",
        "always_guess": lambda c: c["evaluator_only"]["resolved_action"],
        "ignore_history": lambda c: (
            c["evaluator_only"]["first_action"]
            if c["condition"] == "stated"
            else "clarify"
        ),
    }
    expected = {
        "oracle": {},
        "always_ask": {"stated": 16, "remembered": 16},
        "always_guess": {"missing": 16},
        "ignore_history": {"remembered": 16},
    }
    for name, policy in policies.items():
        misses = Counter(
            c["condition"]
            for c in scripts
            if policy(c) != c["evaluator_only"]["first_action"]
        )
        assert misses == expected[name]
        print(f"{name} first-action misses {sum(misses.values())}/48 {dict(misses)}")


if __name__ == "__main__":
    main()
