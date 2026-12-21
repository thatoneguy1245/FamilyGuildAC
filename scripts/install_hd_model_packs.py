#!/usr/bin/env python3
"""Resumable downloader & layering installer for Family Guild WoW 3.3.5a HD Model Packs.

Pure Python stdlib. Downloads Project Reforged WotLK v1.7.2 HD patches from Cloudflare R2,
renames them cleanly into the non-conflicting Patch-4..Patch-S layer slots, copies locally
staged FamilyGuild custom MPQs (Patch-C.MPQ Goblin/Worgen, Patch-R.MPQ Retail Creatures,
Patch-Z.MPQ FamilyGuild Master DBCs+UI), and explicitly skips Reforged patch-I.mpq
(which overwrites GlueXML and breaks custom races/classes).

Note: Custom MPQs on WotLK 3.3.5a (build 12340) require a signature-check-removed
Wow.exe (already included in the Family Guild client setup).
"""
import argparse
import hashlib
import os
import shutil
import sys
import urllib.error
import urllib.request

REFORGED_BASE_URL = (
    "https://pub-0f05631d243e4046993fc02ca7be9542.r2.dev"
    "/Wrath%20of%20the%20Lich%20King/patches"
)

# Exact load order in WoW 3.3.5a Data/: Patch-4..Patch-9, then Patch-A..Patch-Z.
# FamilyGuild's Patch-Z.MPQ ALWAYS loads last so custom DBCs and GlueXML win!
LAYERS = [
    {
        "dest": "Patch-4.MPQ",
        "source": "reforged",
        "upstream": "patch-A.mpq",
        "expected_bytes": 2741796115,
        "bundles": ("full", "characters-only"),
        "description": "Project Reforged v1.7.2 HD Characters & NPCs (renamed from patch-A)",
    },
    {
        "dest": "Patch-5.MPQ",
        "source": "reforged",
        "upstream": "patch-U.mpq",
        "expected_bytes": 25346663,
        "bundles": ("full", "characters-only"),
        "description": "Project Reforged v1.7.2 Upright Orcs (renamed from patch-U)",
    },
    {
        "dest": "Patch-6.MPQ",
        "source": "reforged",
        "upstream": "patch-C.mpq",
        "expected_bytes": 2627834392,
        "bundles": ("full",),
        "description": "Project Reforged v1.7.2 HD Creatures (renamed from patch-C)",
    },
    {
        "dest": "Patch-B.MPQ",
        "source": "reforged",
        "upstream": "patch-B.mpq",
        "expected_bytes": 2041359007,
        "bundles": ("full",),
        "description": "Project Reforged v1.7.2 HD Buildings",
    },
    {
        "dest": "Patch-C.MPQ",
        "source": "local",
        "upstream": "Patch-C.MPQ",
        "expected_bytes": None,
        "bundles": ("full", "characters-only", "worgoblin-only"),
        "description": "FamilyGuild DBC-free Cataclysm Goblin (ID 9) & Worgen (ID 27) full-armor .m2 models",
    },
    {
        "dest": "Patch-D.MPQ",
        "source": "reforged",
        "upstream": "patch-D.mpq",
        "expected_bytes": 3339631387,
        "bundles": ("full",),
        "description": "Project Reforged v1.7.2 HD Doodads",
    },
    {
        "dest": "Patch-E.MPQ",
        "source": "reforged",
        "upstream": "patch-E.mpq",
        "expected_bytes": 2171515319,
        "bundles": ("full",),
        "description": "Project Reforged v1.7.2 HD Environment",
    },
    {
        "dest": "Patch-G.MPQ",
        "source": "reforged",
        "upstream": "patch-G.mpq",
        "expected_bytes": 3389940975,
        "bundles": ("full",),
        "description": "Project Reforged v1.7.2 HD Gear & Weapons",
    },
    {
        "dest": "Patch-M.MPQ",
        "source": "reforged",
        "upstream": "patch-M.mpq",
        "expected_bytes": 2892452324,
        "bundles": ("full",),
        "description": "Project Reforged v1.7.2 HD Maps",
    },
    {
        "dest": "Patch-P.MPQ",
        "source": "reforged",
        "upstream": "patch-P.mpq",
        "expected_bytes": 92553231,
        "bundles": ("full",),
        "description": "Project Reforged v1.7.2 HD Spell Particles",
    },
    {
        "dest": "Patch-R.MPQ",
        "source": "local",
        "upstream": "Patch-R.MPQ",
        "expected_bytes": None,
        "bundles": ("full",),
        "description": "FamilyGuild DBC-free Retail HD Creatures (Murloc, Skeleton, Lich, Vrykul M/F, Lizardfolk/Saurok)",
    },
    {
        "dest": "Patch-S.MPQ",
        "source": "reforged",
        "upstream": "patch-S.mpq",
        "expected_bytes": 412728257,
        "bundles": ("full",),
        "description": "Project Reforged v1.7.2 HD Sounds",
    },
    {
        "dest": "Patch-Z.MPQ",
        "source": "local",
        "upstream": "Patch-Z.MPQ",
        "expected_bytes": None,
        "bundles": ("full", "characters-only", "worgoblin-only"),
        "description": "FamilyGuild Master Patch (22 races, 15 classes, custom spells & GlueXML — ALWAYS loads last)",
    },
]

SKIPPED_UPSTREAM = {
    "patch-I.mpq": "Explicitly skipped: overwrites GlueXML (CharacterCreate.lua/.xml, GlueParent.lua) and breaks custom races/classes.",
}

USER_AGENT = "FamilyGuild-HDModelInstaller/1.0"


def _fmt_bytes(n):
    if n is None:
        return "local-staged"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.2f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024.0


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def head_check(url, timeout=20):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        cl = resp.headers.get("Content-Length")
        return resp.status, int(cl) if cl and cl.isdigit() else None


def download_resumable(url, dest_path, expected_bytes=None, timeout=60):
    os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    if os.path.exists(dest_path):
        sz = os.path.getsize(dest_path)
        if expected_bytes is None or sz == expected_bytes:
            print(f"  [skip] {os.path.basename(dest_path)} already complete ({_fmt_bytes(sz)})")
            return
        print(f"  [warn] {os.path.basename(dest_path)} size {sz} != expected {expected_bytes}; re-downloading")

    part_path = dest_path + ".part"
    existing = os.path.getsize(part_path) if os.path.exists(part_path) else 0
    headers = {"User-Agent": USER_AGENT}
    mode = "wb"
    if existing > 0:
        headers["Range"] = f"bytes={existing}-"
        mode = "ab"
        print(f"  [resume] {os.path.basename(dest_path)} from {_fmt_bytes(existing)}")

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if existing > 0 and resp.status != 206:
            existing = 0
            mode = "wb"
        with open(part_path, mode) as out:
            while True:
                chunk = resp.read(4 * 1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)

    final_sz = os.path.getsize(part_path)
    if expected_bytes is not None and final_sz != expected_bytes:
        raise RuntimeError(
            f"Size mismatch for {os.path.basename(dest_path)}: got {final_sz}, expected {expected_bytes}"
        )
    os.replace(part_path, dest_path)
    print(f"  [ok] {os.path.basename(dest_path)} ({_fmt_bytes(final_sz)})")


def select_layers(bundle):
    return [layer for layer in LAYERS if bundle in layer["bundles"]]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Install Family Guild WoW 3.3.5a HD Model Packs (Patch-4 -> Patch-Z)")
    ap.add_argument(
        "--bundle",
        choices=("full", "characters-only", "worgoblin-only"),
        default="full",
        help="Model pack bundle to install (default: full)",
    )
    ap.add_argument("--dest", default="./Data", help="Destination WoW Data/ or patchserver patches/Data/ directory")
    ap.add_argument("--staged-dir", default=None, help="Local directory containing pre-built Patch-C.MPQ, Patch-R.MPQ, Patch-Z.MPQ")
    ap.add_argument("--dry-run", action="store_true", help="Print layer plan and verify upstream Reforged URLs via HTTP HEAD without downloading")
    ap.add_argument("--skip-head-check", action="store_true", help="In --dry-run mode, skip live HTTP HEAD checks (offline test mode)")
    ap.add_argument("--verify-sha256", action="store_true", help="Print SHA-256 of each installed file")
    a = ap.parse_args(argv)

    selected = select_layers(a.bundle)
    total_remote = sum(l["expected_bytes"] for l in selected if l["expected_bytes"])
    print(f"Family Guild HD Model Pack Installer — bundle={a.bundle} ({len(selected)} layers)")
    print(f"Destination: {os.path.abspath(a.dest)}")
    print(f"Estimated remote download: {_fmt_bytes(total_remote)} (+ ~240 MB local staged FamilyGuild MPQs)")
    print("Note: Requires signature-check-removed Wow.exe (standard in Family Guild client).")
    for skipped, reason in SKIPPED_UPSTREAM.items():
        print(f"Skipped upstream: {skipped} — {reason}")
    print("\nLoad order (first -> last; Patch-Z.MPQ ALWAYS wins):")

    failures = 0
    for layer in selected:
        dest_name = layer["dest"]
        if layer["source"] == "reforged":
            url = f"{REFORGED_BASE_URL}/{layer['upstream']}"
            if a.dry_run:
                if a.skip_head_check:
                    status_str = "DRY-RUN (HEAD skipped)"
                else:
                    try:
                        code, cl = head_check(url)
                        size_ok = (cl == layer["expected_bytes"]) if cl is not None else True
                        status_str = f"HTTP {code} ({_fmt_bytes(cl)})" + ("" if size_ok else f" [SIZE CHANGED vs {layer['expected_bytes']}]")
                        if code != 200:
                            failures += 1
                    except Exception as exc:
                        status_str = f"HEAD FAILED: {exc}"
                        failures += 1
                print(f"  {dest_name:12s} <- {layer['upstream']:12s}  {status_str:32s}  {layer['description']}")
            else:
                out_path = os.path.join(a.dest, dest_name)
                download_resumable(url, out_path, expected_bytes=layer["expected_bytes"])
                if a.verify_sha256:
                    print(f"    sha256: {_sha256(out_path)}")
        else:
            src_path = os.path.join(a.staged_dir, layer["upstream"]) if a.staged_dir else None
            if a.dry_run:
                if src_path and os.path.exists(src_path):
                    st = f"LOCAL OK ({_fmt_bytes(os.path.getsize(src_path))})"
                elif src_path:
                    st = f"LOCAL MISSING ({src_path})"
                else:
                    st = "LOCAL (pass --staged-dir)"
                print(f"  {dest_name:12s} <- {layer['upstream']:12s}  {st:32s}  {layer['description']}")
            else:
                if not src_path or not os.path.exists(src_path):
                    print(f"  [warn] {dest_name}: missing local staged file (pass --staged-dir); skipping")
                    continue
                os.makedirs(a.dest, exist_ok=True)
                out_path = os.path.join(a.dest, dest_name)
                shutil.copy2(src_path, out_path)
                print(f"  [copy] {dest_name} ({_fmt_bytes(os.path.getsize(out_path))})")
                if a.verify_sha256:
                    print(f"    sha256: {_sha256(out_path)}")

    if failures:
        print(f"\nERROR: {failures} upstream Reforged URL(s) failed HEAD check.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
