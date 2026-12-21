#!/usr/bin/env bash
# One-command patch build. Examples:
#   ./build_patch.sh --client "/path/to/WoW copy"
#   ./build_patch.sh --spell-dbc ~/fg-extract/DBFilesClient/Spell.dbc
# With no arguments, uses FG_CLIENT or FG_SPELL_DBC from the environment.
set -euo pipefail
cd "$(dirname "$0")"
if [ "$#" -eq 0 ]; then
  if [ -n "${FG_CLIENT:-}" ]; then set -- --client "$FG_CLIENT"
  elif [ -n "${FG_SPELL_DBC:-}" ]; then set -- --spell-dbc "$FG_SPELL_DBC"
  else
    echo "Usage: ./build_patch.sh --client \"/path/to/WoW copy\"   (or --spell-dbc <Spell.dbc>)" >&2
    exit 2
  fi
fi
exec python3 build_patch.py "$@"
