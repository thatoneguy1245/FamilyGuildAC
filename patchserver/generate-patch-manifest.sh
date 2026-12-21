#!/usr/bin/env bash
# Build manifest.json for the Family Guild LAN patch server.
# SPDX-License-Identifier: MIT
#
# Usage: ./generate-patch-manifest.sh [PATCHSERVER_DIR]
#   PATCHSERVER_DIR defaults to this script's folder. It must contain patches/.
#
# Every *.MPQ in patches/ is published. Where it lands in the client:
#   patches/Data/<name>.MPQ        -> Data/<name>.MPQ
#   patches/Data/enUS/<name>.MPQ   -> Data/enUS/<name>.MPQ
#   patches/<name>.MPQ (flat)      -> Data/<name>.MPQ, or Data/enUS/<name>.MPQ
#                                     when the name contains "enUS"
# Put retired custom patch paths (one per line, e.g. Data/enUS/patch-enUS-B.MPQ)
# in patches/retired.txt to have launchers delete them.
# Only custom letter patches (patch-X.MPQ / patch-enUS-X.MPQ) are allowed.
set -euo pipefail

ROOT="${1:-$(cd "$(dirname "$0")" && pwd)}"
SRC="$ROOT/patches"
OUT="$ROOT/manifest.json"
[ -d "$SRC" ] || { echo "No patches folder at $SRC" >&2; exit 1; }
command -v sha256sum >/dev/null || { echo "sha256sum not found" >&2; exit 1; }

is_custom() { [[ "$1" =~ ^(Data/)?(enUS/)?[Pp]atch(-enUS)?-[4-9A-Za-z]\.MPQ$ ]] || [[ "$1" =~ ^(Data/)?(enUS/)?[Pp]atch(-enUS)?-[4-9A-Za-z]\.mpq$ ]]; }

entries=()
while IFS= read -r -d '' f; do
  rel="${f#"$SRC"/}"
  base="$(basename "$rel")"
  case "$rel" in
    Data/enUS/*) dest="Data/enUS/$base" ;;
    Data/*)      dest="Data/$base" ;;
    */*)         echo "Skipping $rel (put MPQs in patches/, patches/Data/ or patches/Data/enUS/)" >&2; continue ;;
    *)           if [[ "${base,,}" == *enus* ]]; then dest="Data/enUS/$base"; else dest="Data/$base"; fi ;;
  esac
  if ! is_custom "$dest"; then
    echo "ERROR: $rel is not a custom letter patch (expected e.g. Patch-A.MPQ or patch-enUS-A.MPQ)" >&2
    exit 1
  fi
  sha="$(sha256sum "$f" | cut -d' ' -f1)"
  size="$(stat -c %s "$f")"
  entries+=("$(printf '    {"path": "%s", "url": "patches/%s", "sha256": "%s", "size": %s}' "$dest" "$rel" "$sha" "$size")")
done < <(find "$SRC" -type f \( -iname '*.mpq' \) -print0 | sort -z)

retired=()
if [ -f "$SRC/retired.txt" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    line="$(echo "$line" | tr -d '\r' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    [ -z "$line" ] || [[ "$line" == \#* ]] && continue
    is_custom "$line" || { echo "ERROR: retired.txt entry '$line' is not a custom letter patch" >&2; exit 1; }
    retired+=("\"$line\"")
  done < "$SRC/retired.txt"
fi

tmp="$OUT.tmp"
{
  echo '{'
  echo '  "version": 1,'
  echo '  "files": ['
  n=${#entries[@]}
  for ((i=0; i<n; i++)); do
    if (( i < n-1 )); then echo "${entries[$i]},"; else echo "${entries[$i]}"; fi
  done
  echo '  ],'
  echo '  "retired": ['
  n=${#retired[@]}
  for ((i=0; i<n; i++)); do
    if (( i < n-1 )); then echo "    ${retired[$i]},"; else echo "    ${retired[$i]}"; fi
  done
  echo '  ]'
  echo '}'
} > "$tmp"
mv "$tmp" "$OUT"
echo "Wrote $OUT (${#entries[@]} patch file(s), ${#retired[@]} retired)"
