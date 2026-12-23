# Original suite and archive receipts

These checks use the original commit at `e17f03056bbbdd699bddb1138666618763c85b19`. The full checkout remains separate. Archive commands verify existing releases locally. The original spend totals are historical and excluded from the new study.

## Contributor and release checks

```text
+ pytest -q tests research/assistant-effort
1861 passed, 58 skipped, 124 subtests passed in 98.56s (0:01:38)
+ python scripts/verify_effort.py
Verified 912 slots, paired results, controls, judgments and usage.
+ ruff check .
All checks passed!
+ python -m scripts.reader --check
Verified 19 configurations, 3496 complete conversations and 9595 turns.
+ python scripts/build_release.py --check
b698002aa20c58412149d8d3992a1530ebfb62230bfae92a6749e36561cb8664 scores.csv
fbbcfe4b82b1f3e378a8916d013d14423d1bea6ab524b8865109587777a0aaa3 turns.jsonl
a42ae6651f43202cd36f3bce9d66e010580aba07c390ae496f9270128296e98b manifest.json
54e2649460121e0789c3c133d63b2f261014da22baa9ee0eb56f394a07970da8 commuter-bench.zip
55b802d388aafe0402e7b1ec4262efab5319a12ddffc79153d1b471e4c28e2a4 commuter-bench.zip.sha256
+ python scripts/package_local.py --check
42b136ccbf407850d00a83a60e5c61310c3a8326a4858849901c9afa8b8b3851 docs/data/local/manifest.json
cf3e11d01b9693dc29e8bbb2bb5120162a767ea4ef9c57c1cf75fd6e7d81b54d docs/data/neighborhoods.zip
9d041ce33fa51f49fa6bae094e7a52b83bfbe34a2868619c4199f4b1ab7ec57f docs/data/neighborhoods.zip.sha256
+ python scripts/analyze_experiment.py --check
+ python scripts/package_experiment.py --check
4c26fb9051d62334c5ca5a26ae916359bb25c69a49c626f4c89c594ef9ca9a76 docs/data/experiment/manifest.json
56725c9feb31664605c728fad0f010c7b074062240bd50c7be1faa3fa072fa7b docs/data/experiment.zip
fc0bf34d2c20b9ce3b7b07c609ba73db5839aebb7688f03f01dcff250aafc4c7 docs/data/experiment.zip.sha256
+ python -m scripts.package_luna --check
80b0a41aeccf5923e275d4c7b735b52ffac39c7d0535e0510a4926e53c996810 docs/data/luna/manifest.json
0b0b2073ff35f065423eb70b44ebbcff704ecfea12febdcf5ff7eac07fe3cf50 docs/data/luna.zip
076e83de318b0d6ff88c5988f73fb2d45c9cce5ff6f226eced626d8c3d2300dc docs/data/luna.zip.sha256
+ cinnamon-bench replay
{"completed": 160, "passed": 160, "turns": 433, "failed": []}
+ python -m scripts.build_local --replay
24 cases, 72 scored turns
+ python -m scripts.build_local --control --replay
24 cases, 72 scored turns
+ git diff --exit-code HEAD
```

## Optional research tests

The contributor environment skipped 58 tests because DSPy was absent. The following rerun used a separate dependency overlay at the documented versions. All 101 tests in those 11 files passed, including the 58 previously skipped. The remaining 43 duplicate tests from the first run. Optuna issued 29 experimental-feature warnings for its multivariate option. All predictions in these checks use offline fixtures.

```sh
uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 python -m pytest -q -rs tests/test_beyond_search.py tests/test_four_search.py tests/test_gepa_luna.py tests/test_ink_search.py tests/test_luna_contrasts.py tests/test_luna_dialogue_replay.py tests/test_luna_dialogue_search.py tests/test_luna_evidence_search.py tests/test_luna_lab_search.py tests/test_luna_recovery_direct.py tests/test_luna_recovery_search.py
```

The upstream commands and hashes above were checked with the full [source manifest](../source.sha256) before and after replay. No tracked file changed.
