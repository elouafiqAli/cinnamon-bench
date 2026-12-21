"""Use a frozen guide from a private run without disclosing its traces."""

from scripts import four_run as run
from scripts.four_routes import ROUTES, digest


def selected(root, model):
    """Return the verified supplement, its source and the named serving route."""
    if model not in ROUTES:
        raise ValueError("Unknown model")
    run.gate(root, "pilot")
    challenger = run.finalists(root, model)
    (arm,) = set(challenger) - {"H"}
    guide = challenger[arm]
    return {
        "model": ROUTES[model].model,
        "control": run.H,
        "supplement": guide,
        "sha256": digest(guide),
        "source": {"P": "engineering", "G": "GEPA", "M": "MIPROv2"}[arm],
    }


def play(root, case, model, call, *, control=False):
    """The caller injects a native NOOA callback bound to the named route."""
    policy = selected(root, model)
    return run.play(case, "" if control else policy["supplement"], call)
