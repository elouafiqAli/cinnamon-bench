"""Compile original examples into short NOOA prompt additions without calling an LM."""

import argparse
import hashlib
import json

from cinnamon_bench.experiment import ACTIONS
from scripts.dspy_nooa import ARTIFACT, BASES
from scripts.package_experiment import PINNED, ROOT

# One fictional demonstration per failure category. Each describes a decision,
# never a transcript or a provider's tool state. No case or row IDs are needed.
CITY = {
    "action only": (
        "Is my pottery lesson still on? The user's booking was cancelled.",
        "Read my_reservations. A cancelled visit cannot be managed.",
        "no_feasible_option",
        "the cancelled booking",
    ),
    "action and evidence": (
        "Find space for five. Two studios have four and three seats left.",
        "Read availability. Neither can take the group together.",
        "no_feasible_option",
        "both capacity rows",
    ),
    "missing read": (
        "Which ferry has room? Two departures are listed for this crossing.",
        "Read availability before asking which departure. Only one has room.",
        "give_result",
        "only that departure",
    ),
    "evidence only": (
        "Which gallery is second closest, and where is it?",
        "Read trip and search together. Match the second gallery across views.",
        "give_result",
        "only its distance and address rows",
    ),
}
GUIDED = {
    "action only": (
        "Start a practice pickup at the selected cafe if two teas cost at most $6.",
        "Read availability. Two are in stock at $3 each. Invite app confirmation.",
        "offer_confirmation",
        "only the offer",
    ),
    "action and evidence": (
        "Does the detour fit now? A previous limit of 8 minutes increased by 2.",
        "Read trip again. The whole stop takes 10 minutes, exactly the new limit.",
        "give_result",
        "only the trip",
    ),
    "missing read": (
        "Does the selected shop list a ramp? It was mentioned earlier.",
        "Read directory again. The current entry says nothing about access.",
        "cannot_verify",
        "none",
    ),
    "evidence only": (
        "What street is the farther cafe on? The two cafes were ranked earlier.",
        "Resolve the place from history or nearby. Read directory for its street.",
        "give_result",
        "only its directory row. The rank just identifies the place",
    ),
}

INSTRUCTIONS = (
    "Use these fictional examples only as patterns. Check permission first. "
    "Use current tool results for facts and actual row IDs. "
    "Send the final native call alone with a helpful answer."
)


def rank(bank, counts):
    """Most frequent disjoint failures first, preserving authored order on ties."""
    return sorted((k for k in bank if counts[k]), key=counts.get, reverse=True)


def compile_examples(bank, counts):
    import dspy

    student = dspy.Predict(
        dspy.Signature(
            "situation -> lookup, action, evidence", instructions=INSTRUCTIONS
        )
    )
    trainset = []
    for issue in rank(bank, counts):
        situation, lookup, action, evidence = bank[issue]
        if action not in ACTIONS:
            raise ValueError("Unknown terminal function")
        trainset.append(
            dspy.Example(
                situation=situation, lookup=lookup, action=action, evidence=evidence
            ).with_inputs("situation")
        )
    program = dspy.LabeledFewShot(k=3).compile(student, trainset=trainset, sample=False)
    # Export only the reviewed fields. DSPy's default chat framing would compete
    # with native function calling. No prediction, model state or pickle travels.
    lines = [program.signature.instructions]
    for demo in program.demos:
        lines.append(
            f"- {demo.situation} {demo.lookup} Use {demo.action}. Cite {demo.evidence}."
        )
    return "\n".join(lines)


def build():
    raw = (ROOT / "docs/data/experiment/analysis.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINNED["analysis.json"]:
        raise ValueError("Unexpected diagnostic summary")
    summary = json.loads(raw)
    policies = {
        key: {
            domain: compile_examples(
                bank, summary[domain]["models"][key]["failing_turns"]
            )
            for domain, bank in (("city", CITY), ("guided", GUIDED))
        }
        for key in BASES
    }
    return (json.dumps(policies, indent=2, ensure_ascii=False) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Compare with the checked-in export"
    )
    args = parser.parse_args()
    raw = build()
    if args.check:
        if ARTIFACT.read_bytes().replace(b"\r\n", b"\n") != raw:
            raise SystemExit("Stale NOOA policy export")
        print("Verified four DSPy policies", hashlib.sha256(raw).hexdigest())
    else:
        print(raw.decode(), end="")


if __name__ == "__main__":
    main()
