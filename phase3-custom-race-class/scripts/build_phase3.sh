#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
python3 "$HERE/generate_sql.py"
python3 "$HERE/build_race_class_patch.py" "$@"
