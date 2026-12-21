#!/usr/bin/env bash
# End-to-end test: manifest generator -> HTTP patch server -> launcher sync.
# SPDX-License-Identifier: MIT
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
T="$(mktemp -d)"
PORT="${PORT:-18088}"
trap 'kill ${SRV:-0} 2>/dev/null || true; rm -rf "$T"' EXIT

# Patch server folder
PS="$T/patchserver"; mkdir -p "$PS/patches/Data"
cp "$REPO/patchserver/generate-patch-manifest.sh" "$PS/"
printf 'MPQA-v1' > "$PS/patches/Data/Patch-A.MPQ"
printf 'MPQB' > "$PS/patches/patch-enUS-B.MPQ"
"$PS/generate-patch-manifest.sh" >/dev/null
python3 -m json.tool "$PS/manifest.json" >/dev/null
(cd "$PS" && exec python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1) & SRV=$!
for i in $(seq 50); do curl -fs "http://127.0.0.1:$PORT/manifest.json" >/dev/null 2>&1 && break; sleep 0.1; done

# Launcher build (runs natively on Linux in console mode)
L="$T/launcher"; mkdir -p "$L"
(cd "$REPO/launcher" && go build -o "$L/fglauncher" ./cmd/familyguild-launcher)

# Fake Family Guild client with a retired custom patch and a stock patch
C="$T/WOW-FamilyGuild"; mkdir -p "$C/Data/enUS" "$C/Cache/WDB"
echo MZ > "$C/Wow.exe"; echo stock > "$C/Data/enUS/patch-enUS-3.MPQ"
echo old > "$C/Data/enUS/patch-enUS-C.MPQ"; echo cache > "$C/Cache/WDB/a.wdb"
echo 'set realmlist old.example' > "$C/Data/enUS/realmlist.wtf"
echo 'Data/enUS/patch-enUS-C.MPQ' > "$PS/patches/retired.txt"
"$PS/generate-patch-manifest.sh" >/dev/null
cat > "$L/familyguild-launcher.json" <<JSON
{"serverUrl": "http://127.0.0.1:$PORT", "realmHost": "realm.test", "clientFolder": "$C"}
JSON

"$L/fglauncher" --sync-only --config "$L/familyguild-launcher.json"
cmp "$PS/patches/Data/Patch-A.MPQ" "$C/Data/Patch-A.MPQ"
cmp "$PS/patches/patch-enUS-B.MPQ" "$C/Data/enUS/patch-enUS-B.MPQ"
[ ! -e "$C/Data/enUS/patch-enUS-C.MPQ" ] || { echo FAIL retired; exit 1; }
[ ! -e "$C/Cache" ] || { echo FAIL cache; exit 1; }
[ "$(cat "$C/Data/enUS/patch-enUS-3.MPQ")" = stock ] || { echo FAIL stock; exit 1; }
grep -q '^set realmlist realm.test' "$C/Data/enUS/realmlist.wtf" || { echo FAIL realmlist; cat "$C/Data/enUS/realmlist.wtf"; exit 1; }

# Second run: no changes
out="$("$L/fglauncher" --sync-only --config "$L/familyguild-launcher.json")"
echo "$out" | grep -q 'Updated:' && { echo FAIL idempotent; exit 1; }

# Updated patch on server
mkdir -p "$C/Cache"; printf 'MPQA-v2' > "$PS/patches/Data/Patch-A.MPQ"
"$PS/generate-patch-manifest.sh" >/dev/null
"$L/fglauncher" --sync-only --config "$L/familyguild-launcher.json" >/dev/null
cmp "$PS/patches/Data/Patch-A.MPQ" "$C/Data/Patch-A.MPQ"
[ ! -e "$C/Cache" ] || { echo FAIL cache2; exit 1; }

# Guard: folder named WOW is refused
M="$T/WOW"; cp -r "$C" "$M"
sed "s#$C#$M#" "$L/familyguild-launcher.json" > "$L/main.json"
if "$L/fglauncher" --sync-only --config "$L/main.json" >"$T/guard.txt" 2>&1; grep -q refusing "$T/guard.txt"; then echo "guard ok"; else echo FAIL guard; exit 1; fi

echo "E2E PASS"
