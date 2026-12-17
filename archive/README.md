# Why these guides still say Commuter Bench

Cinnamon Bench was first published as Commuter Bench. Each study ZIP includes the guides, source credits and license that accompanied its data. Changing one word in a bundled guide changes the ZIP checksum, even if every score stays the same.

The [13 original documents](notices/) match the files in the `v0.6.0` checkout (commit `a6c0e17`). They retain the original names, links and commands. Relative paths refer to that checkout. Use the [current guide](../REPLICATION.md) to reproduce the results today.

| Study | Data release | Published ZIP | Checksum |
| --- | --- | --- | --- |
| City tasks | 0.4.0 | [commuter-bench.zip](../docs/data/commuter-bench.zip) | [SHA-256](../docs/data/commuter-bench.zip.sha256) |
| Neighborhood errands | 0.4.0 | [neighborhoods.zip](../docs/data/neighborhoods.zip) | [SHA-256](../docs/data/neighborhoods.zip.sha256) |
| Follow-up experiment | 0.5.0 | [experiment.zip](../docs/data/experiment.zip) | [SHA-256](../docs/data/experiment.zip.sha256) |

## Verify the downloads

After installing the project, run these commands from the repository root. They work offline and leave the downloads untouched.

```sh
uv run --locked --offline python scripts/build_release.py --check
uv run --locked --offline python scripts/package_local.py --check
uv run --locked --offline python scripts/package_experiment.py --check
```

Each builder checks the data and the [document digests](../scripts/build_release.py), then assembles its ZIP in memory using the original member paths. It compares the result, manifest and checksum file with the published copies. Edit the guides at the repository root for current readers. Keep these historical copies intact.
