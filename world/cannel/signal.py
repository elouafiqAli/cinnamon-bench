"""Falsification controls with invented tokens and probabilities. No model calls."""

from math import exp, isclose, log

from world.v2.methods import (
    Audit,
    Candidate,
    Frame,
    Logp,
    group,
    imitation_loss,
    pre_update_weights,
    reachability,
    replay,
)


def check_signal() -> dict:
    """One synthetic state, four continuations. Both answer forms are acceptable."""
    start = (Frame("host", (1,)), Frame("person", (2,)))
    read = (Frame("call", (3, 4), "a"), Frame("result", (5,), "a"))
    repeat = (Frame("call", (3, 4), "b"), Frame("result", (5,), "b"))
    easy = (Frame("answer", (6, 8)),)
    hard = (Frame("answer", (7, 8)),)
    # Leave mass for both tied choices and the rare answer at the same prefix.
    top = log(0.25)
    tied, jump = Logp(top, top), Logp(top - 6, top)

    def score(prefix, token):
        return jump if token == 7 else tied

    def candidate(trace):
        _, scores = replay(trace, score)
        # One required read at a fixed scope and epoch. Links may change on retry.
        keys = tuple(str(f.tokens) for f in trace if f.kind == "call")
        audit = Audit(bool(keys), "typed", (), keys)
        return Candidate("fixture", audit, reachability(scores, beta=0.5, scale=1))

    plain = start + read
    cases = (
        candidate(plain + easy),
        candidate(plain + hard),
        candidate(start + easy),  # lucky guess without evidence
        candidate(plain + repeat + hard),  # dilute the jump with a redundant read
    )
    baseline, weighted = (group(cases, arm) for arm in ("C", "D"))
    gs = [case.g for case in cases]
    expected_jump = ((3 + exp(3)) / 4) ** -2
    mean = (1 + expected_jump) / 4

    seen = []

    def record(prefix, token):
        seen.append((prefix, token))
        return score(prefix, token)

    mask, before = replay(plain + hard + (Frame("padding", (0,)),), record)
    causal = seen == [
        ((1, 2), 3),
        ((1, 2, 3), 4),
        ((1, 2, 3, 4, 5), 7),
        ((1, 2, 3, 4, 5, 7), 8),
    ]
    # Move the jump to another token. These scalar losses test the weight
    # schedule only. An actual training backend must verify gradient detachment.
    after = (jump, tied, tied, tied)
    held = imitation_loss(pre_update_weights(before, 1, top), after)
    refreshed = imitation_loss(pre_update_weights(after, 1, top), after)
    low = 1 / (1 + exp(6))
    passed = (
        causal
        and mask == (0, 0, 1, 1, 0, 1, 1, 0)
        and before == (tied, tied, jump, tied)
        and gs[0] == gs[2] == 1
        and isclose(gs[1], expected_jump)
        and isclose(gs[3], ((5 + exp(3)) / 6) ** -2)
        and gs[3] > gs[1]
        and baseline["reward"] == (1, 1, 0, 0)
        and baseline["centered"] == (0.5, 0.5, -0.5, -0.5)
        and weighted["reward"] == (1, gs[1], 0, 0)
        and all(
            isclose(a, b)
            for a, b in zip(
                weighted["centered"],
                (1 - mean, expected_jump - mean, -mean, -mean),
                strict=True,
            )
        )
        and isclose(held, -top + 3 / (1.5 + low))
        and isclose(refreshed, -top + 6 * low / (1.5 + low))
    )
    return {
        "source": "Synthetic arithmetic only",
        "order": ["valid_easy", "valid_jump", "guess", "duplicate_read"],
        "G": gs,
        "R": list(baseline["reward"]),
        "R_times_G": list(weighted["reward"]),
        "centered_R_times_G": list(weighted["centered"]),
        "mask": list(mask),
        "causal_prefixes": causal,
        "loss_held_weights": held,
        "loss_refreshed_weights": refreshed,
        "passed": passed,
    }
