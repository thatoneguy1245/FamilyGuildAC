#!/usr/bin/env bash
# Family Guild — Pinned AzerothCore + Playerbots (+ Phase 3) Docker Image Builder
#
# Uses the exact verified October 2026 commits that compile cleanly together
# (avoiding breaking upstream module changes), optionally applies the Phase 3
# Duskborn/Runecaster C++ core patch, and builds images under a separate tag
# (default: :familyguild-phase3) so the live :familyguild images are NEVER overwritten.
#
# Usage:
#   bash build/build-familyguild-phase3.sh                   # Build :familyguild-phase3 (safe side-by-side tag)
#   bash build/build-familyguild-phase3.sh --dry-run         # Clone/checkout pinned SHAs + git apply --check only
#   bash build/build-familyguild-phase3.sh --no-phase3       # Build pinned :familyguild without Phase 3 C++ patch
#   bash build/build-familyguild-phase3.sh --tag my-test     # Override Docker image tag
#
# Environment overrides:
#   BUILD_ROOT       Working directory for source checkouts (default: ./build/src-phase3)
#   SKIP_MODULES     Space-separated module names to omit (e.g. "mod-transmog")
#   DOCKER_BUILDKIT  Defaults to 1

set -euo pipefail

# ---- Pinned working commits (verified Oct 2026 on Tower) ----
AC_CORE_REPO="https://github.com/mod-playerbots/azerothcore-wotlk.git"
AC_CORE_SHA="2a2211cd8f3d157da432ec0175ddd4b8a191931f"

declare -A MOD_REPOS=(
  [mod-ale]="https://github.com/azerothcore/mod-ale.git"
  [mod-playerbots]="https://github.com/mod-playerbots/mod-playerbots.git"
  [mod-autobalance]="https://github.com/azerothcore/mod-autobalance.git"
  [mod-transmog]="https://github.com/azerothcore/mod-transmog.git"
  [mod-learn-spells]="https://github.com/azerothcore/mod-learn-spells.git"
  [mod-ah-bot]="https://github.com/azerothcore/mod-ah-bot.git"
  [mod-account-mounts]="https://github.com/azerothcore/mod-account-mounts.git"
  [mod-random-enchants]="https://github.com/azerothcore/mod-random-enchants.git"
  [mod-skip-dk-starting-area]="https://github.com/azerothcore/mod-skip-dk-starting-area.git"
  [mod-fly-anywhere]="https://github.com/abracadaniel22/mod-fly-anywhere.git"
  [mod-aoe-loot]="https://github.com/azerothcore/mod-aoe-loot.git"
  [mod-guildhouse]="https://github.com/azerothcore/mod-guildhouse.git"
)
declare -A MOD_SHAS=(
  [mod-ale]="84b85cc55980dbf67d596f3d5cb34ded10c59102"
  [mod-playerbots]="79bd428115c8f33b74b13de23b133d49c3f75c60"
  [mod-autobalance]="1d707cb61a0962ab01e4123681e2d3b66cc558a2"
  [mod-transmog]="327753a05b9024f2a90738bb08e9b8afc2fc9a21"
  # Same commits Tower's build/src/modules had when the working :familyguild images were built (Dec 20).
  [mod-learn-spells]="016b92d520f343d074ffd5d46016a94f4a3a6ebd"
  [mod-ah-bot]="c11d8318cbd8714a9980f9464f78e07d3d48a70a"
  [mod-account-mounts]="0a3b4c4cc084ebbbb7e7e07f88222a08a70b0dde"
  [mod-random-enchants]="6d49d64918f1e798490d0139038a33194fd294df"
  [mod-skip-dk-starting-area]="f16befc79cba29cf2ba42770487350b987d5e529"
  # QoL & Old-World Flying modules (verified against AC core 2a2211cd8)
  [mod-fly-anywhere]="141b789f9b9c99ebf0c5391df9dafb825f967f9a"
  [mod-aoe-loot]="957f9a1a686141d96c8b55e9431bfe2a0fb26e46"
  [mod-guildhouse]="0b3cc14e947a859f8a7751a10676107d6316275b"
)
MOD_ORDER=(mod-ale mod-playerbots mod-autobalance mod-transmog mod-learn-spells mod-ah-bot mod-account-mounts mod-random-enchants mod-skip-dk-starting-area mod-fly-anywhere mod-aoe-loot mod-guildhouse)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PATCH_FILE="$REPO_ROOT/phase3-custom-race-class/core-patch/azerothcore-duskborn-runecaster.patch"

APPLY_PHASE3=true
DRY_RUN=false
IMAGE_TAG=""
BUILD_ROOT="${BUILD_ROOT:-$SCRIPT_DIR/src-phase3}"
SKIP_MODULES="${SKIP_MODULES:-}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    --no-phase3)
      APPLY_PHASE3=false
      shift
      ;;
    --tag)
      IMAGE_TAG="$2"
      shift 2
      ;;
    --build-root)
      BUILD_ROOT="$2"
      shift 2
      ;;
    -h|--help)
      sed -n '2,18p' "${BASH_SOURCE[0]}" | sed 's/^# \?//'
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -z "$IMAGE_TAG" ]]; then
  if [[ "$APPLY_PHASE3" == "true" ]]; then
    IMAGE_TAG="familyguild-phase3"
  else
    IMAGE_TAG="familyguild"
  fi
fi

echo "=== Family Guild Pinned Build ==="
echo "  Core commit : $AC_CORE_SHA"
echo "  Phase 3 C++ : $APPLY_PHASE3"
echo "  Image tag   : :$IMAGE_TAG"
echo "  Build root  : $BUILD_ROOT"
echo "  Dry run     : $DRY_RUN"
echo "  Skip modules: ${SKIP_MODULES:-<none>}"

fetch_pinned() {
  local dir="$1" repo="$2" sha="$3"
  mkdir -p "$dir"
  if [[ ! -d "$dir/.git" ]]; then
    git -C "$dir" init -q
    git -C "$dir" remote add origin "$repo"
  else
    git -C "$dir" remote set-url origin "$repo"
  fi
  git -C "$dir" fetch --depth 1 origin "$sha"
  git -C "$dir" checkout -q --force FETCH_HEAD
  git -C "$dir" reset -q --hard FETCH_HEAD
  git -C "$dir" clean -q -fd
}

echo ""
echo "[1/4] Checking out pinned AzerothCore core ($AC_CORE_SHA)..."
fetch_pinned "$BUILD_ROOT" "$AC_CORE_REPO" "$AC_CORE_SHA"

echo "[2/4] Checking out pinned modules..."
mkdir -p "$BUILD_ROOT/modules"
for mod in "${MOD_ORDER[@]}"; do
  if [[ " $SKIP_MODULES " == *" $mod "* ]]; then
    echo "  - skipping $mod (SKIP_MODULES)"
    rm -rf "$BUILD_ROOT/modules/$mod"
    continue
  fi
  echo "  - $mod @ ${MOD_SHAS[$mod]:0:9}"
  fetch_pinned "$BUILD_ROOT/modules/$mod" "${MOD_REPOS[$mod]}" "${MOD_SHAS[$mod]}"
done

echo "[3/4] Phase 3 C++ core patch..."
if [[ "$APPLY_PHASE3" == "true" ]]; then
  if [[ ! -f "$PATCH_FILE" ]]; then
    echo "ERROR: Phase 3 patch not found at $PATCH_FILE" >&2
    exit 1
  fi
  git -C "$BUILD_ROOT" apply --check "$PATCH_FILE"
  echo "  - git apply --check PASSED cleanly against $AC_CORE_SHA"
  if [[ "$DRY_RUN" != "true" ]]; then
    git -C "$BUILD_ROOT" apply "$PATCH_FILE"
    echo "  - Patch applied."
  fi
else
  echo "  - skipped (--no-phase3)"
fi

# Bug-fix core patches that must ship with every Family Guild build (independent of --no-phase3).
# - azerothcore-taxi-pathnode-bounds.patch: stops the intermittent startup segfault in
#   LoadDBCStores caused by Open Azeroth TaxiPathNode.dbc rows for path ids missing from TaxiPath.dbc.
FIX_PATCHES=(
  "$REPO_ROOT/phase3-custom-race-class/core-patch/azerothcore-taxi-pathnode-bounds.patch"
)
echo "[3b/4] Family Guild bug-fix core patches..."
for fix in "${FIX_PATCHES[@]}"; do
  if [[ ! -f "$fix" ]]; then
    echo "ERROR: fix patch not found at $fix" >&2
    exit 1
  fi
  if git -C "$BUILD_ROOT" apply --reverse --check "$fix" >/dev/null 2>&1; then
    echo "  - already applied: $(basename "$fix")"
    continue
  fi
  git -C "$BUILD_ROOT" apply --check "$fix"
  echo "  - git apply --check PASSED: $(basename "$fix")"
  if [[ "$DRY_RUN" != "true" ]]; then
    git -C "$BUILD_ROOT" apply "$fix"
    echo "  - applied: $(basename "$fix")"
  fi
done

if [[ "$DRY_RUN" == "true" ]]; then
  echo ""
  echo "[4/4] Dry run complete. No Docker images were built or overwritten."
  exit 0
fi

echo "[4/4] Building Docker images tagged :$IMAGE_TAG (live :familyguild untouched)..."
export DOCKER_BUILDKIT="${DOCKER_BUILDKIT:-1}"
export COMPOSE_DOCKER_CLI_BUILD=1

cd "$BUILD_ROOT"

# Guard: never write the live tag from this script while Phase 3 is applied.
if [[ "$APPLY_PHASE3" == "true" && "$IMAGE_TAG" == "familyguild" ]]; then
  echo "ERROR: refusing to build Phase 3 into the live :familyguild tag." >&2
  exit 1
fi

# Tower builds in a throwaway BuildKit container backed by RAM (same as build/build-familyguild.sh),
# capped in CPU and memory so the live server keeps its share.
if [[ "${USE_RAM_BUILDER:-1}" == "1" ]] && docker buildx version >/dev/null 2>&1; then
  BK=fg-buildkit
  BK_CPUS=${BK_CPUS:-0-11}
  BK_MEM=${BK_MEM:-36g}
  BK_TMPFS=${BK_TMPFS:-28g}
  STARTED_BK=0
  if ! docker ps --format '{{.Names}}' | grep -qx "$BK"; then
    docker run -d --rm --privileged --name "$BK" \
      --cpuset-cpus "$BK_CPUS" --memory "$BK_MEM" \
      --tmpfs "/var/lib/buildkit:rw,size=$BK_TMPFS" \
      moby/buildkit:buildx-stable-1
    STARTED_BK=1
  fi
  docker buildx inspect fg-ram >/dev/null 2>&1 || \
    docker buildx create --name fg-ram --driver remote "docker-container://$BK"
  for _ in $(seq 1 30); do docker buildx inspect --bootstrap fg-ram >/dev/null 2>&1 && break; sleep 2; done
  echo "RAM builder ready (cpus $BK_CPUS, mem $BK_MEM, tmpfs $BK_TMPFS)."
  for tgt in db-import authserver worldserver; do
    echo "  -> Building acore/ac-wotlk-$tgt:$IMAGE_TAG..."
    docker buildx build --builder fg-ram --load \
      --file apps/docker/Dockerfile --target "$tgt" \
      --build-arg CTYPE=Release --build-arg CTOOLS_BUILD=db-only \
      --tag "acore/ac-wotlk-$tgt:$IMAGE_TAG" .
  done
  if [[ "$STARTED_BK" == "1" ]]; then docker stop "$BK" >/dev/null 2>&1 || true; fi
else
  for tgt in db-import authserver worldserver; do
    echo "  -> Building acore/ac-wotlk-$tgt:$IMAGE_TAG..."
    docker build --file apps/docker/Dockerfile --target "$tgt" \
      --build-arg CTYPE=Release --build-arg CTOOLS_BUILD=db-only \
      --tag "acore/ac-wotlk-$tgt:$IMAGE_TAG" .
  done
fi

# client-data image is just the extracted client data; reuse the live one under the new tag.
if docker image inspect acore/ac-wotlk-client-data:familyguild >/dev/null 2>&1; then
  docker tag acore/ac-wotlk-client-data:familyguild "acore/ac-wotlk-client-data:$IMAGE_TAG"
  echo "  -> Tagged acore/ac-wotlk-client-data:$IMAGE_TAG from :familyguild (no rebuild)."
fi

echo ""
echo "Build complete! Built images:"
docker images --format '  {{.Repository}}:{{.Tag}} ({{.Size}})' | grep ":$IMAGE_TAG" || true
echo ""
echo "Live :familyguild images were NOT modified, and no container was restarted."
