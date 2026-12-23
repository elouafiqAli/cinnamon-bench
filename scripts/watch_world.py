"""Run the offline fast checks at startup and on edits until interrupted."""

import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUTS = (
    "world/**/*.py",
    "world/v2/*.json",
    "world/v2/*.sha256",
    "tests/test_world_*.py",
    "tests/test_cannel_*.py",
    "research/cannel-model/**/*",
    "research/cinnamon-world/**/*",
    "research/assistant-effort/cards.jsonl",
    "cinnamon_bench/*.py",
    "scripts/check_world.sh",
    "scripts/check_cannel.sh",
    "scripts/build_local.py",
    "docs/data/effort/**/*",
    "docs/data/local/*.json",
    "docs/data/cases.jsonl",
    "docs/data/observations.json",
    "pyproject.toml",
    "uv.lock",
    "SOURCES.md",
    "CHICAGO.md",
    "PHILADELPHIA.md",
    "LICENSE.md",
)


def snapshot():
    observed = {}
    for pattern in INPUTS:
        for path in ROOT.glob(pattern):
            if "__pycache__" in path.parts or not path.is_file():
                continue
            try:
                stat = path.stat()
            except FileNotFoundError:
                continue
            observed[path] = (stat.st_mtime_ns, stat.st_size, stat.st_ino)
    return observed


def watch():
    last = None
    while True:
        current = snapshot()
        if current != last:
            # Detect edits during a run on the next pass. Never overlap runs.
            last = current
            result = subprocess.run(
                ["bash", "scripts/check_world.sh", "--fast"], cwd=ROOT, check=False
            )
            status = "PASS" if result.returncode == 0 else "FAIL"
            print(
                f"World checks {status}. Watching for changes. Ctrl-C stops.",
                flush=True,
            )
        time.sleep(1)


if __name__ == "__main__":
    try:
        watch()
    except KeyboardInterrupt:
        pass
