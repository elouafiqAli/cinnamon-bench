"""Verify the published 19-setup assistant effort panel without credentials."""

import os
import sys
from pathlib import Path

if __name__ == "__main__":
    # Build the exact historical transport payload, without dispatching it.
    os.environ["CINNAMON_HAIKU_PROVIDER"] = "anthropic"
    os.environ["CINNAMON_HAIKU_REGION"] = "global"
    repo = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(repo), str(repo / "research/assistant-effort")]

    from panel_verify import verify

    costs = verify(repo / "docs/data/effort")
    print("Verified 912 slots, paired results, controls, judgments and usage.")
    print(f"New USD {costs['total']:.9f} including {costs['reserve']:.9f} reserved.")
