#!/usr/bin/env python3
r"""Family Guild Client UI & 22+ Race Stability Extensions Installer.

Pure Python stdlib installer (no external dependencies, no committed binaries).
Supports installing, staging, verifying (--dry-run), and uninstalling:

  1. DragonUI (v3.0) — Retail-inspired modular UI AddOn for WoW 3.3.5a.
     Installs DragonUI + DragonUI_Options into <WoW>/Interface/AddOns/.
     Can be turned off or back on per character from WoW's AddOns button.

  2. Awesome WotLK (0.1.4) — Client enhancement DLL + patcher (modern camera FOV,
     extended nameplate distance/sorting, Lua API / CVar upgrades).

  3. WotLK-Extensions (Sylian1337/WotLK-Extensions, new-version) — Client
     extension DLL source + patcher that fixes the 3.3.5a crash when selecting
     more than 21 playable races (extends limit to 31 races & 31 LFD classes).

Coexistence note:
  Both Awesome WotLK and WotLK-Extensions inject DLL imports into Wow.exe
  (using the same PE import-table approach) and coexist with a signature-check-
  removed Wow.exe (e.g., St0ny's patcher). This script automatically backs up
  Wow.exe before staging any binary extension.

Usage:
    # Verify all upstream download URLs return HTTP 200 without modifying files:
    python3 scripts/install_client_ui_and_extensions.py --dry-run

    # Install DragonUI AddOn only:
    python3 scripts/install_client_ui_and_extensions.py --wow-dir "C:\Games\WoW 3.3.5a" --dragonui

    # Install DragonUI + stage Awesome WotLK & WotLK-Extensions:
    python3 scripts/install_client_ui_and_extensions.py --wow-dir "C:\Games\WoW 3.3.5a" --all

    # Cleanly remove DragonUI and staged extensions:
    python3 scripts/install_client_ui_and_extensions.py --wow-dir "C:\Games\WoW 3.3.5a" --all --uninstall
"""

from __future__ import annotations

import argparse
import pathlib
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

USER_AGENT = "FamilyGuildAC-ClientInstaller/1.0"


@dataclass(frozen=True)
class ComponentSpec:
    key: str
    name: str
    version: str
    url: str
    filename: str
    kind: str  # "addon_zip" | "archive_7z" | "source_zip"
    addon_folders: Tuple[str, ...] = ()
    notes: str = ""


COMPONENTS: Dict[str, ComponentSpec] = {
    "dragonui": ComponentSpec(
        key="dragonui",
        name="DragonUI",
        version="v3.0",
        url="https://github.com/NeticSoul/DragonUI/releases/download/v3.0/DragonUI-3.0.zip",
        filename="DragonUI-3.0.zip",
        kind="addon_zip",
        addon_folders=("DragonUI", "DragonUI_Options"),
        notes="Pure AddOn (no MPQ/DBC changes). Toggle off/on per character via WoW's AddOns button.",
    ),
    "awesome_wotlk": ComponentSpec(
        key="awesome_wotlk",
        name="Awesome WotLK",
        version="0.1.4",
        url="https://github.com/FrostAtom/awesome_wotlk/releases/download/0.1.4/AwesomeWotlk.7z",
        filename="AwesomeWotlk.7z",
        kind="archive_7z",
        notes="Extract AwesomeWotlk.7z with 7-Zip into your WoW folder and run AwesomeWotlkPatch.exe on Wow.exe.",
    ),
    "wotlk_extensions": ComponentSpec(
        key="wotlk_extensions",
        name="WotLK-Extensions",
        version="new-version",
        url="https://github.com/Sylian1337/WotLK-Extensions/archive/refs/heads/new-version.zip",
        filename="WotLK-Extensions-new-version.zip",
        kind="source_zip",
        notes=(
            "Source package (no prebuilt GitHub release binary). Enable the >21 races crashfix "
            "and >12 LFD classes flags in PatchConfig.h, build WotLKExtensions.dll + Patcher.exe "
            "with CMake/MSVC (Win32 x86), and run Patcher.exe on your backed-up Wow.exe."
        ),
    ),
}


def verify_url(url: str, timeout: int = 20) -> Tuple[int, Optional[int], str]:
    """Verify an upstream URL is reachable and returns HTTP 200 (following redirects).

    Uses HEAD first; falls back to a 1-byte ranged GET if a CDN rejects HEAD.
    Returns (status_code, content_length_or_none, final_url).
    """
    headers = {"User-Agent": USER_AGENT}
    req = urllib.request.Request(url, method="HEAD", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            cl = resp.headers.get("Content-Length")
            return resp.status, (int(cl) if cl and cl.isdigit() else None), resp.geturl()
    except urllib.error.HTTPError as exc:
        if exc.code not in (403, 405):
            return exc.code, None, exc.geturl()
    except urllib.error.URLError:
        raise

    # Fallback: ranged GET (bytes=0-0)
    req_get = urllib.request.Request(url, method="GET", headers={**headers, "Range": "bytes=0-0"})
    with urllib.request.urlopen(req_get, timeout=timeout) as resp:
        cl = resp.headers.get("Content-Length")
        status = 200 if resp.status in (200, 206) else resp.status
        return status, (int(cl) if cl and cl.isdigit() else None), resp.geturl()


def download_file(url: str, dest: pathlib.Path, timeout: int = 120) -> int:
    """Download url to dest and return bytes written."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp, dest.open("wb") as out:
        shutil.copyfileobj(resp, out)
    return dest.stat().st_size


def backup_wow_exe(wow_dir: pathlib.Path, backup_dir: pathlib.Path) -> Optional[pathlib.Path]:
    """Back up Wow.exe once before staging any client DLL/patcher extension."""
    wow_exe = wow_dir / "Wow.exe"
    if not wow_exe.is_file():
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / "Wow.exe.pre-extensions.bak"
    if not backup_path.exists():
        shutil.copy2(wow_exe, backup_path)
    return backup_path


def extract_addon_zip(zip_path: pathlib.Path, addons_dir: pathlib.Path, expected_folders: Sequence[str]) -> List[pathlib.Path]:
    """Extract AddOn folders from a release ZIP into <WoW>/Interface/AddOns/.

    Handles both top-level AddOn folders (DragonUI/, DragonUI_Options/) and
    single-wrapper archives (DragonUI-3.0/DragonUI/, DragonUI-3.0/DragonUI_Options/).
    """
    addons_dir.mkdir(parents=True, exist_ok=True)
    installed: List[pathlib.Path] = []
    with tempfile.TemporaryDirectory(prefix="fg_addon_") as tmp:
        tmp_path = pathlib.Path(tmp)
        with zipfile.ZipFile(zip_path, "r") as zf:
            # Guard against zip-slip paths
            for member in zf.infolist():
                member_path = (tmp_path / member.filename).resolve()
                if not str(member_path).startswith(str(tmp_path.resolve())):
                    raise ValueError(f"Unsafe zip member path: {member.filename}")
            zf.extractall(tmp_path)

        for folder_name in expected_folders:
            matches = [p for p in tmp_path.rglob(folder_name) if p.is_dir()]
            if not matches:
                raise FileNotFoundError(f"Expected AddOn folder '{folder_name}' not found inside {zip_path.name}")
            src_dir = min(matches, key=lambda p: len(p.parts))
            dst_dir = addons_dir / folder_name
            if dst_dir.exists():
                shutil.rmtree(dst_dir)
            shutil.copytree(src_dir, dst_dir)
            installed.append(dst_dir)
    return installed


def extract_source_zip(zip_path: pathlib.Path, stage_dir: pathlib.Path) -> pathlib.Path:
    """Extract a GitHub source ZIP safely into stage_dir."""
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            member_path = (stage_dir / member.filename).resolve()
            if not str(member_path).startswith(str(stage_dir.resolve())):
                raise ValueError(f"Unsafe zip member path: {member.filename}")
        zf.extractall(stage_dir)
    return stage_dir


def uninstall_components(wow_dir: pathlib.Path, selected: Sequence[ComponentSpec], dry_run: bool = False) -> List[str]:
    """Remove installed DragonUI AddOn folders and/or staged extension directories."""
    actions: List[str] = []
    addons_dir = wow_dir / "Interface" / "AddOns"
    ext_root = wow_dir / "_familyguild_extensions"

    for comp in selected:
        if comp.kind == "addon_zip":
            for folder in comp.addon_folders:
                target = addons_dir / folder
                if target.exists():
                    actions.append(f"REMOVE {target}")
                    if not dry_run:
                        shutil.rmtree(target)
                else:
                    actions.append(f"SKIP (not present) {target}")
        else:
            target = ext_root / comp.key
            if target.exists():
                actions.append(f"REMOVE {target}")
                if not dry_run:
                    shutil.rmtree(target)
            else:
                actions.append(f"SKIP (not present) {target}")

    if not dry_run and ext_root.exists() and not any(ext_root.iterdir()):
        ext_root.rmdir()

    return actions


def select_components(args: argparse.Namespace) -> List[ComponentSpec]:
    keys: List[str] = []
    if args.all or not (args.dragonui or args.awesome_wotlk or args.wotlk_extensions):
        keys = ["dragonui", "awesome_wotlk", "wotlk_extensions"]
    else:
        if args.dragonui:
            keys.append("dragonui")
        if args.awesome_wotlk:
            keys.append("awesome_wotlk")
        if args.wotlk_extensions:
            keys.append("wotlk_extensions")
    return [COMPONENTS[k] for k in keys]


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Install or verify DragonUI, Awesome WotLK, and WotLK-Extensions for Family Guild WoW 3.3.5a."
    )
    parser.add_argument(
        "--wow-dir",
        type=pathlib.Path,
        default=pathlib.Path("."),
        help="Path to your WoW 3.3.5a client directory (required for actual install/uninstall)",
    )
    parser.add_argument("--dragonui", action="store_true", help="Install/uninstall DragonUI AddOn (v3.0)")
    parser.add_argument("--awesome-wotlk", action="store_true", help="Stage/uninstall Awesome WotLK (0.1.4)")
    parser.add_argument("--wotlk-extensions", action="store_true", help="Stage/uninstall WotLK-Extensions (22+ race crashfix)")
    parser.add_argument("--all", action="store_true", help="Select all three components (default if none specified)")
    parser.add_argument("--dry-run", action="store_true", help="Verify download URLs (HTTP 200) and print plan without modifying files")
    parser.add_argument("--uninstall", action="store_true", help="Remove selected components from --wow-dir")
    parser.add_argument(
        "--backup-dir",
        type=pathlib.Path,
        default=None,
        help="Directory for Wow.exe backup (default: <wow-dir>/_familyguild_backups)",
    )
    args = parser.parse_args(argv)

    selected = select_components(args)
    wow_dir = args.wow_dir.expanduser().resolve()
    backup_dir = (args.backup_dir.expanduser().resolve() if args.backup_dir else wow_dir / "_familyguild_backups")

    if args.uninstall:
        print(f"=== Uninstall Plan (dry_run={args.dry_run}) ===")
        for line in uninstall_components(wow_dir, selected, dry_run=args.dry_run):
            print(f"  {line}")
        return 0

    if args.dry_run:
        print("=== Family Guild Client UI & Extensions [DRY-RUN] ===")
        all_ok = True
        for comp in selected:
            try:
                status, size, final_url = verify_url(comp.url)
                ok = status == 200
                all_ok = all_ok and ok
                size_str = f"{size:,} bytes" if size is not None else "chunked/unknown size"
                print(f"  [{'OK' if ok else 'FAIL'}] {comp.name} ({comp.version}): HTTP {status} ({size_str})")
                print(f"        URL  : {comp.url}")
                if final_url != comp.url:
                    print(f"        Final: {final_url}")
                print(f"        Note : {comp.notes}")
            except Exception as exc:
                all_ok = False
                print(f"  [FAIL] {comp.name} ({comp.version}): {exc}")
        return 0 if all_ok else 1

    # Real install
    if not wow_dir.is_dir():
        print(f"ERROR: --wow-dir does not exist: {wow_dir}", file=sys.stderr)
        return 1

    needs_exe_backup = any(c.kind != "addon_zip" for c in selected)
    if needs_exe_backup:
        bak = backup_wow_exe(wow_dir, backup_dir)
        if bak:
            print(f"[backup] Preserved Wow.exe -> {bak}")
        else:
            print(f"[backup] Note: Wow.exe not found in {wow_dir} (skipped backup)")

    ext_root = wow_dir / "_familyguild_extensions"
    addons_dir = wow_dir / "Interface" / "AddOns"

    with tempfile.TemporaryDirectory(prefix="fg_client_dl_") as dl_tmp:
        dl_dir = pathlib.Path(dl_tmp)
        for comp in selected:
            archive = dl_dir / comp.filename
            print(f"[download] {comp.name} ({comp.version}) -> {comp.filename} ...")
            written = download_file(comp.url, archive)
            print(f"           downloaded {written:,} bytes")

            if comp.kind == "addon_zip":
                paths = extract_addon_zip(archive, addons_dir, comp.addon_folders)
                print(f"[install]  {comp.name} -> {', '.join(str(p) for p in paths)}")
            elif comp.kind == "source_zip":
                stage = extract_source_zip(archive, ext_root / comp.key)
                print(f"[stage]    {comp.name} source -> {stage}")
            elif comp.kind == "archive_7z":
                stage = ext_root / comp.key
                stage.mkdir(parents=True, exist_ok=True)
                dest = stage / comp.filename
                shutil.copy2(archive, dest)
                print(f"[stage]    {comp.name} archive -> {dest}")

            if comp.notes:
                print(f"           Note: {comp.notes}")

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
