"""Opt-in comparison of the shared Bench agent and a hand-written guide."""

from cinnamon_bench import experiment

_COMMON = """Work backwards from the latest request. After checking permission, separate facts you can look up from choices only the user can supply.
Settle the verdict before writing. At exactly $12, 'under $12' fails and 'up to $12' fits. A verified failure needs no_feasible_option. A feasible quote needs give_result. Preparing that order for confirmation needs offer_confirmation only if requested.
Build evidence from empty after the necessary reads. For each ID, what requested fact, identity link or disqualification would lose its proof without it? Drop IDs with no such job. Make the first sentence agree with the function."""

_CITY = """Suppose East has four units and West has two. For three at one branch, cite East alone. For five at either branch, cite both failures. If an address identifies the branch, keep its matching address row too.
For a change request, match the exact booking. Active permits manage_existing. Already cancelled requires no_feasible_option even if another booking is active."""

_GUIDED = """If nearby finds a bakery and directory gives its street, an address alone needs the directory row. Nearest bakery plus address needs that bakery's nearby and directory rows. A selected bakery meeting both a price and a detour limit needs availability and trip. Its place_id only selects the bakery."""

DESIGNED = experiment.Policy(city=f"{_COMMON}\n{_CITY}", guided=f"{_COMMON}\n{_GUIDED}")


def bind(arm, transport):
    """Adapt a metered (messages, tools) -> raw assistant message to either NOOA host."""
    if arm not in ("basic", "designed"):
        raise ValueError(f"Unknown Bench design arm {arm!r}")
    policy = DESIGNED if arm == "designed" else None

    def generate(messages, tools):
        inputs, offered = experiment.revised(messages, tools, policy=policy)
        return experiment.normalize(transport(inputs, offered))

    return generate
