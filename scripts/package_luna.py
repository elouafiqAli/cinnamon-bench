"""Regrade and package the reviewed Luna reasoning study without provider access."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from scripts import package_experiment as experiment
from scripts.build_release import archive, require, sha
from scripts.package_experiment import read
from scripts.package_local import regular
from scripts.reader import verify

DATA = "docs/data/luna/"
ZIP = "docs/data/luna.zip"
MANIFEST = DATA + "manifest.json"
CITY = "docs/data/cases.jsonl"
GUIDED = "docs/data/local/cases.json"
# Reuse the exact study inputs, without redistributing the earlier replies.
INPUTS = {
    name: digest
    for name, digest in experiment.BASELINE.items()
    if name not in {"docs/data/study.json", "docs/data/local/results.json"}
}
NOTICES = (
    "LUNA.md",
    "LICENSE.md",
    "SOURCES.md",
    "CHICAGO.md",
    "PHILADELPHIA.md",
    "DATA.md",
    "NEIGHBORHOODS.md",
    "LOCAL_PROTOCOL.md",
    "LOCAL_AGENT.md",
    "PROVIDERS.md",
)
# Pin the four screened public exports, including the exact CSV line endings.
PINNED = {
    "models.json": "2e173629129bbb7e44e0fa13ec138691305736f715bf6584c9065d8dbc6ca77c",
    "results.json": "3f8de08ea963eb040ada49991be2aba92b6f0b3ad264673a557686b3073f463f",
    "receipts.csv": "2ca63502559c9e57f93a6f8b2e30c6e518a72823f8ca6046093e3ec4a320ed8b",
    "spend.json": "b7a2cbdb891e44d31638d7ac092abcd3f30ab52578c4385f362928fdc97a8728",
}


def coverage(files):
    models = read(files[DATA + "models.json"])
    require(
        len(models) == 1
        and models[0]["key"] == "luna-low"
        and models[0]["model_id"] == "gpt-6-luna"
        and models[0]["effort"] == "low"
        and models[0]["prompt"] == "shared",
        "Unexpected Luna configuration",
    )
    # The ledger uses the same per-request, round, turn and task schema as
    # the first experiment. Alias only its input paths, never its contents.
    counts = experiment.coverage(
        {
            CITY: files[CITY],
            GUIDED: files[GUIDED],
            **{experiment.DATA + name: files[DATA + name] for name in PINNED},
        }
    )
    cases = {c["id"]: c for c in map(read, files[CITY].splitlines())}
    cases.update({c["id"]: c for c in read(files[GUIDED])})
    for row in read(files[DATA + "results.json"]):
        verify(cases[row["case_id"]], row)
    return counts


def release(root=ROOT):
    root = root.resolve()
    members = {}
    for name, digest in (INPUTS | {DATA + k: v for k, v in PINNED.items()}).items():
        raw = regular(root, name)
        if name == CITY:
            raw = raw.replace(b"\r\n", b"\n")
        require(sha(raw) == digest, f"Unapproved snapshot for {name}")
        members[name] = raw
    members.update({name: regular(root, name) for name in NOTICES})
    manifest = {
        "name": "Cinnamon Bench · GPT-6 Luna with low reasoning",
        "schema_version": 1,
        "release": "0.9.0",
        "counts": coverage(members),
        "files": [
            {"path": name, "bytes": len(raw), "sha256": sha(raw)}
            for name, raw in sorted(members.items())
        ],
    }
    members[MANIFEST] = (json.dumps(manifest, indent=2) + "\n").encode()
    blob = archive(members)
    return {
        MANIFEST: members[MANIFEST],
        ZIP: blob,
        ZIP + ".sha256": f"{sha(blob)}  {Path(ZIP).name}\n".encode(),
    }


def package(root=ROOT, *, check=False):
    root = root.resolve()
    outputs = release(root)
    for name in outputs:
        path = root / name
        require(
            path.resolve() == path
            and not path.is_symlink()
            and (not path.exists() or path.is_file() and path.stat().st_nlink == 1),
            f"Unsafe output {name}",
        )
    for name, raw in outputs.items():
        path = root / name
        if check:
            require(
                path.is_file() and path.read_bytes() == raw, f"Stale download {name}"
            )
        else:
            path.write_bytes(raw)
        print(sha(raw), name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify without writing")
    package(check=parser.parse_args().check)
