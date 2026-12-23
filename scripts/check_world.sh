#!/usr/bin/env bash
# Regression checks only. Run from the original locked project environment.
set -euo pipefail
cd "$(dirname "$0")"/..
export LITELLM_LOCAL_MODEL_COST_MAP=True
export PYTHONDONTWRITEBYTECODE=1

case "${1:---full}" in
  --fast|--full) ;;
  *) echo "Usage: bash scripts/check_world.sh [--fast|--full]" >&2; exit 2 ;;
esac
python -m world.v2.recorded --check
python -m unittest discover -s tests -p 'test_world_*.py'
python -m unittest discover -s tests -p 'test_cannel_*.py'
python -m world.cannel.qualification --check >/dev/null
python -m world.v2.pilot --check
python -m world.v2.methods | diff -u research/cinnamon-world/methods/checks.json -
if [[ "${1:-}" == --fast ]]; then exit 0; fi

python scripts/validate_world_records.py
python -m world.v2.historical . --check
python scripts/verify_effort.py
python -m scripts.reader --check
ruff check world scripts/validate_world_records.py tests/test_world_*.py tests/test_cannel_*.py research/cinnamon-world/pilot/review
