"""Freeze one reviewed four-model decision outside Git. No inference."""

import argparse
import os
from pathlib import Path

from scripts import four_run as run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("name", choices=sorted(run.GATES))
    parser.add_argument("file", type=Path, nargs="?")
    args = parser.parse_args()
    root = run.private(args.root)
    if args.name == "pilot":
        if args.file is not None:
            parser.error("The pilot gate is derived from the protocol")
        payload = run.protocol()
    else:
        run.gate(root, "pilot")
        if not args.file or root not in args.file.resolve().parents:
            parser.error("Supply a reviewed JSON file under the private run root")
        record = run.read(args.file)
        payload = record.get("proposed_gate", record)
    run.freeze(root, args.name, payload)


if __name__ == "__main__":
    os.umask(0o077)
    main()
