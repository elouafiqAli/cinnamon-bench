#!/usr/bin/env bash
# Required offline World check for the Cannel model subproject.
set -euo pipefail
cd "$(dirname "$0")/.."
python -m unittest discover -s tests -p 'test_cannel_*.py'
python -m unittest discover -s tests -p 'test_world_methods.py'
python -m world.cannel.qualification --check
