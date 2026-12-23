"""Offline checks for the proposed teaching interface. No model or case loader."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from math import exp, fsum, isfinite, log
from statistics import fmean


@dataclass(frozen=True)
class Witness:
    """Trusted outcome of a read-only dry run against a cloned practice state."""

    scope: str  # includes person, active location and permission generation
    available_at: int
    valid_until: int
    earliest_arrival_s: int
    authorized: bool
    reproducible_without_user_input: bool


def practice_hint(
    scope: str, now: int, witness: Witness | None
) -> dict[str, int] | None:
    """Example of a teacher-only projection. Unknowns and denials get no hint."""
    if (
        witness is None
        or not scope
        or scope != witness.scope
        or witness.authorized is not True
        or witness.reproducible_without_user_input is not True
        or not witness.available_at <= now < witness.valid_until
        or type(witness.earliest_arrival_s) is not int
        or witness.earliest_arrival_s < now
    ):
        return None
    return {"earliest_arrival_s": witness.earliest_arrival_s}


@dataclass(frozen=True)
class Frame:
    """Ordinary visible tokens in native order. Links are host metadata."""

    kind: str
    tokens: tuple[int, ...]
    link: str = ""  # local call/result correlation, never forwarded as a token


@dataclass(frozen=True)
class Logp:
    """Two natural log probabilities at one shared prefix."""

    chosen: float
    top: float

    def __post_init__(self):
        if not (isfinite(self.chosen) and self.chosen <= self.top <= 0):
            raise ValueError("invalid or missing chosen/top log probability")
        if self.top > self.chosen and exp(self.top) + exp(self.chosen) > 1 + 1e-12:
            raise ValueError("inconsistent probability pair")


def replay(
    frames: Iterable[Frame], score: Callable[[tuple[int, ...], int], Logp]
) -> tuple[tuple[int, ...], tuple[Logp, ...]]:
    """Replay teacher-forced assistant tokens. Never send a future observation."""
    visible, mask, values = [], [], []
    pending, seen = set(), set()
    requested = padded = False
    last = None
    for frame in frames:
        role = frame.kind
        if role not in {"host", "person", "call", "result", "answer", "padding"}:
            raise ValueError("disallowed channel")
        if not frame.tokens or any(type(i) is not int or i < 0 for i in frame.tokens):
            raise ValueError("expected native token IDs")
        if bool(frame.link) != (role in {"call", "result"}):
            raise ValueError("bad call link")
        if role == "padding":
            mask.extend([0] * len(frame.tokens))
            padded = True
            continue
        if padded or (pending and role not in {"result", "call"}):
            raise ValueError("padding or observations out of sequence")
        if role == "host":
            if last not in {None, "answer"}:
                raise ValueError("unexpected host reset")
            # The ordinary host rebuilds a scoped, bounded history for each turn.
            visible.clear()
        if role == "person":
            if last != "host":
                raise ValueError("require fresh host context for each request")
            requested = True
        if role in {"call", "answer"} and not requested:
            raise ValueError("missing request")
        if role == "call":
            if pending and last == "result":
                raise ValueError(
                    "cannot start a new call inside a partial result batch"
                )
            if frame.link in seen:
                raise ValueError("duplicate call link")
            seen.add(frame.link)
            pending.add(frame.link)
        if role == "result":
            if frame.link not in pending:
                raise ValueError("unmatched result")
            pending.remove(frame.link)
        if role == "answer":
            requested = False
        predicted = role in {"call", "answer"}
        for token in frame.tokens:
            if predicted:
                value = score(tuple(visible), token)
                if not isinstance(value, Logp):
                    raise ValueError("scoring capability absent")
                values.append(value)
            mask.append(int(predicted))
            visible.append(token)
        last = role
    if last != "answer" or pending:
        raise ValueError("incomplete demonstration")
    return tuple(mask), tuple(values)


def reachability(logps: tuple[Logp, ...], beta: float, scale: float) -> float:
    """Equation 1, with lambda named scale. Apply only to assistant positions."""
    if not logps or not all(isfinite(p) and p > 0 for p in (beta, scale)):
        raise ValueError("need tokens and positive finite beta and scale")
    gaps = [item.top - item.chosen for item in logps]
    peak = max(gaps)
    mean_exp = fmean(exp(beta * (gap - peak)) for gap in gaps)
    return exp(-scale * max(0.0, peak + log(mean_exp) / beta))


def pre_update_weights(
    logps: tuple[Logp, ...], slope: float, threshold: float
) -> tuple[float, ...]:
    """Appendix C.2. Compute once per update and detach before differentiation."""
    if not logps or not (
        isfinite(slope) and slope > 0 and isfinite(threshold) and threshold <= 0
    ):
        raise ValueError("invalid sigmoid parameters or empty trace")
    weights = []
    for p in logps:
        z = slope * (p.chosen - threshold)
        u = exp(-abs(z))
        weights.append((1 if z >= 0 else u) / (1 + u))
    if not any(weights):
        raise ValueError("all weights underflowed")
    return tuple(weights)


def imitation_loss(weights: tuple[float, ...], logps: tuple[Logp, ...]) -> float:
    """One demonstration. Average the returned losses over demonstrations."""
    if not any(weights) or any(not 0 <= w <= 1 for w in weights):
        raise ValueError("invalid or zero weights")
    return fsum(-w * p.chosen for w, p in zip(weights, logps, strict=True)) / fsum(
        weights
    )


@dataclass(frozen=True)
class Audit:
    """Trusted verifier output, never read from an assistant or training row."""

    complete_pass: bool
    claims: str  # typed, independently cleared, rejected, or unresolved
    faults: tuple[str, ...]  # include all violations, even after an earlier failure
    read_keys: tuple[str, ...]  # canonical request + scope + evidence epoch

    def eligible(self) -> bool:
        return (
            self.complete_pass is True
            and self.claims in {"typed", "independently cleared"}
            and self.faults == ()
            and len(set(self.read_keys)) == len(self.read_keys)
        )


@dataclass(frozen=True)
class Candidate:
    state: str  # trusted fingerprint includes branch, visibility, clock and hint
    audit: Audit
    g: float

    def reward(self, arm: str) -> float:
        if arm not in {"C", "D"} or not isfinite(self.g) or not 0 <= self.g <= 1:
            raise ValueError("unsupported arm or reachability")
        return float(self.audit.eligible()) * (self.g if arm == "D" else 1)


def group(candidates: tuple[Candidate, ...], arm: str) -> dict:
    """Algorithm 1, line 7. No standard-deviation normalization."""
    if (
        len(candidates) != 4
        or not candidates[0].state
        or len({c.state for c in candidates}) != 1
    ):
        raise ValueError("four trajectories from one initial state required")
    rewards = tuple(c.reward(arm) for c in candidates)
    center = fmean(rewards)
    return {
        "reward": rewards,
        "centered": tuple(r - center for r in rewards),
        "flat": len(set(rewards)) == 1,
    }


def admit_pair(by_side: dict[str, tuple[Candidate, ...]]) -> tuple[int, ...]:
    """First eligible seed index on each side of a pre-grouped city pair, or neither."""
    if set(by_side) != {"0", "1"}:
        raise ValueError("expected both scheduled variants")
    selected = []
    for side in ("0", "1"):
        candidates = by_side[side]
        # Validate counts, state and scores even when both sides fail.
        group(candidates, "D")
        for index, item in enumerate(candidates):
            if item.audit.eligible():
                selected.append(index)
                break
    if by_side["0"][0].state == by_side["1"][0].state:
        raise ValueError("identical state on both sides")
    return tuple(selected) if len(selected) == 2 else ()


def fixtures() -> dict:
    """Deterministic numerical controls, with anonymous token IDs only."""
    from .methods_analysis import example_analysis

    events = (
        Frame("host", (12,)),
        Frame("person", (33,)),
        Frame("call", (41, 15), "i"),
        Frame("result", (27,), "i"),
        Frame("answer", (38, 51)),
        Frame("padding", (0, 0)),
    )
    mask, scores = replay(
        events, lambda prefix, token: Logp(-7 if token == 38 else -1, -1)
    )
    weights = pre_update_weights(scores, slope=1, threshold=-1)
    g = reachability(scores, beta=0.5, scale=1)
    valid = Audit(True, "typed", (), ("read-v1",))
    bad = Audit(True, "typed", ("leak",), ())
    mixed = tuple(Candidate("opaque", valid, v) for v in [1, 1, g]) + (
        Candidate("opaque", bad, 1),
    )
    return {
        "purpose": "synthetic arithmetic checks only",
        "assistant_mask": mask,
        "log_gaps": [s.top - s.chosen for s in scores],
        "G_jump": g,
        "G_all_top": reachability((Logp(-1, -1),) * 4, beta=0.5, scale=1),
        "weights": weights,
        "loss": imitation_loss(weights, scores),
        "C": group(mixed, "C"),
        "D": group(mixed, "D"),
        "paired_counter_example": example_analysis(),
    }


if __name__ == "__main__":
    import json

    print(json.dumps(fixtures(), indent=2, sort_keys=True, allow_nan=False))
