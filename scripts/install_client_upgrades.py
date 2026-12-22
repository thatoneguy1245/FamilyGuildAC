#!/usr/bin/env python3
r"""Family Guild client upgrades installer: AIO client addon, DXVK, modern UI (DragonUI).

Pure Python stdlib. Downloads pinned upstream releases into a staging folder OUTSIDE git,
verifies SHA-256 where pinned, and installs into a Family Guild client copy.
Never touches the main WoW client: the folder must look like a WoW client and, unless
--allow-unsafe-client-folder is given, must not be the known main-client folder name.

Components
  aio      client-addons/AIO_Client from this repo -> <WoW>/Interface/AddOns/AIO_Client
  dragonui DragonUI v3.0 (NeticSoul/DragonUI, MIT) -> <WoW>/Interface/AddOns/DragonUI(+_Options)
  dxvk     DXVK 3.2.1 (doitsujin/dxvk, zlib), 32-bit d3d9.dll -> <WoW>/d3d9.dll (+ optional dxvk.conf)

Usage
  python3 scripts/install_client_upgrades.py --stage /workspace/fg-work/client-upgrades/staged/pack
  python3 scripts/install_client_upgrades.py --wow-dir "C:\Games\WOW-FamilyGuild" --all --dry-run
  python3 scripts/install_client_upgrades.py --wow-dir "C:\Games\WOW-FamilyGuild" --all
  python3 scripts/install_client_upgrades.py --wow-dir "C:\Games\WOW-FamilyGuild" --dxvk --uninstall
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from typing import Dict, List, Optional

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DOWNLOADS: Dict[str, Dict[str, str]] = {
    "dxvk": {
        "url": "https://github.com/doitsujin/dxvk/releases/download/v3.2.1/dxvk-3.2.1.tar.gz",
        "sha256": "18798917339c189a6b310f7f72a52fb85bbffc3b2c947b7934b5d271e522405c",
        "file": "dxvk-3.2.1.tar.gz",
    },
    "dragonui": {
        "url": "https://github.com/NeticSoul/DragonUI/releases/download/v3.0/DragonUI-3.0.zip",
        "sha256": "2f795999ea7a104ff79a2cf157eca9cf0da65a848f142793068b970649b0f5b3",
        "file": "DragonUI-3.0.zip",
    },
}

DXVK_CONF = """# Family Guild DXVK settings for WoW 3.3.5a (optional).
# Show FPS in the corner while testing; remove the line (or set to none) for normal play.
# dxvk.hud = fps
# Limit latency for smoother input on modern GPUs.
d3d9.maxFrameLatency = 1
"""

MAIN_CLIENT_MARKERS = ("downloads\\wow", "downloads/wow")


class InstallError(Exception):
    pass


def sha256_file(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(key: str, stage: str) -> str:
    info = DOWNLOADS[key]
    os.makedirs(stage, exist_ok=True)
    dest = os.path.join(stage, info["file"])
    if not os.path.isfile(dest):
        print(f"Downloading {info['url']}")
        urllib.request.urlretrieve(info["url"], dest)
    digest = sha256_file(dest)
    if info["sha256"] and digest != info["sha256"]:
        raise InstallError(f"{info['file']} SHA-256 mismatch: {digest}")
    print(f"{info['file']}: sha256 {digest}")
    return dest


def check_client_folder(wow_dir: str, allow_unsafe: bool) -> None:
    low = os.path.normpath(wow_dir).lower()
    if not allow_unsafe and any(low.endswith(m) or (m + os.sep) in low + os.sep for m in MAIN_CLIENT_MARKERS):
        raise InstallError(f"{wow_dir} looks like the main WoW client. Use the Family Guild client copy.")
    if not (os.path.isfile(os.path.join(wow_dir, "Wow.exe")) or os.path.isdir(os.path.join(wow_dir, "Data"))):
        raise InstallError(f"{wow_dir} does not look like a WoW client folder (no Wow.exe / Data).")


def _copy_tree(src: str, dst: str, dry: bool, log: List[str]) -> None:
    log.append(f"{'would install' if dry else 'install'} {dst}")
    if dry:
        return
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def install_aio(wow_dir: str, dry: bool, log: List[str]) -> None:
    src = os.path.join(REPO_ROOT, "client-addons", "AIO_Client")
    if not os.path.isfile(os.path.join(src, "AIO_Client.toc")):
        raise InstallError("client-addons/AIO_Client missing from repo checkout")
    addons = os.path.join(wow_dir, "Interface", "AddOns")
    _copy_tree(src, os.path.join(addons, "AIO_Client"), dry, log)


def install_dragonui(wow_dir: str, stage: str, dry: bool, log: List[str]) -> None:
    z = fetch("dragonui", stage)
    addons = os.path.join(wow_dir, "Interface", "AddOns")
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                if n.startswith("/") or ".." in n.split("/"):
                    raise InstallError(f"unsafe path in zip: {n}")
            zf.extractall(td)
        tops = [d for d in os.listdir(td) if os.path.isdir(os.path.join(td, d))]
        if not any(d.startswith("DragonUI") for d in tops):
            raise InstallError("DragonUI zip layout unexpected")
        for d in tops:
            if d.startswith("DragonUI"):
                _copy_tree(os.path.join(td, d), os.path.join(addons, d), dry, log)


def install_dxvk(wow_dir: str, stage: str, dry: bool, log: List[str], write_conf: bool = True) -> None:
    t = fetch("dxvk", stage)
    with tarfile.open(t, "r:gz") as tf:
        member = next((m for m in tf.getmembers() if m.name.endswith("/x32/d3d9.dll")), None)
        if member is None:
            raise InstallError("DXVK archive has no x32/d3d9.dll")
        dst = os.path.join(wow_dir, "d3d9.dll")
        if os.path.isfile(dst):
            with open(dst, "rb") as f:
                existing = f.read()
            src = tf.extractfile(member).read()
            if existing != src:
                log.append(f"{'would back up' if dry else 'backed up'} existing d3d9.dll -> d3d9.dll.familyguild-prev")
                if not dry:
                    shutil.copy2(dst, dst + ".familyguild-prev")
        log.append(f"{'would install' if dry else 'install'} {dst} (DXVK 3.2.1 x32)")
        if not dry:
            with open(dst, "wb") as f:
                f.write(tf.extractfile(member).read())
    conf = os.path.join(wow_dir, "dxvk.conf")
    if write_conf and not os.path.exists(conf):
        log.append(f"{'would write' if dry else 'write'} {conf}")
        if not dry:
            with open(conf, "w") as f:
                f.write(DXVK_CONF)


def uninstall(wow_dir: str, comps: List[str], dry: bool, log: List[str]) -> None:
    targets = []
    if "aio" in comps:
        targets.append(os.path.join(wow_dir, "Interface", "AddOns", "AIO_Client"))
    if "dragonui" in comps:
        for d in ("DragonUI", "DragonUI_Options"):
            targets.append(os.path.join(wow_dir, "Interface", "AddOns", d))
    for t in targets:
        if os.path.isdir(t):
            log.append(f"{'would remove' if dry else 'remove'} {t}")
            if not dry:
                shutil.rmtree(t)
    if "dxvk" in comps:
        dst = os.path.join(wow_dir, "d3d9.dll")
        if os.path.isfile(dst):
            log.append(f"{'would remove' if dry else 'remove'} {dst}")
            if not dry:
                os.remove(dst)
            prev = dst + ".familyguild-prev"
            if os.path.isfile(prev):
                log.append(f"{'would restore' if dry else 'restore'} {prev}")
                if not dry:
                    shutil.move(prev, dst)


def stage_pack(stage: str) -> None:
    """Download everything and build a ready-to-copy client pack folder (outside git)."""
    pack = os.path.join(stage, "FamilyGuild-ClientUpgrades")
    os.makedirs(pack, exist_ok=True)
    aio_src = os.path.join(REPO_ROOT, "client-addons", "AIO_Client")
    dst = os.path.join(pack, "Interface", "AddOns", "AIO_Client")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(aio_src, dst)
    z = fetch("dragonui", stage)
    with zipfile.ZipFile(z) as zf:
        zf.extractall(os.path.join(pack, "Interface", "AddOns"))
    t = fetch("dxvk", stage)
    with tarfile.open(t, "r:gz") as tf:
        member = next(m for m in tf.getmembers() if m.name.endswith("/x32/d3d9.dll"))
        with open(os.path.join(pack, "d3d9.dll"), "wb") as f:
            f.write(tf.extractfile(member).read())
    with open(os.path.join(pack, "dxvk.conf"), "w") as f:
        f.write(DXVK_CONF)
    for s in ("patch_wow_exe.py", "patch_wow_exe.bat"):
        shutil.copy2(os.path.join(REPO_ROOT, "scripts", s), pack)
    lines = []
    for root, _, files in os.walk(pack):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            lines.append(f"{sha256_file(p)}  {os.path.relpath(p, pack)}")
    with open(os.path.join(pack, "SHA256SUMS.txt"), "w") as f:
        f.write("\n".join(sorted(lines, key=lambda l: l.split("  ", 1)[1])) + "\n")
    print(f"Staged pack: {pack} ({len(lines)} files)")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wow-dir")
    ap.add_argument("--stage", help="download/staging folder outside git")
    ap.add_argument("--stage-pack", action="store_true", help="download and build the staged client pack, then exit")
    ap.add_argument("--aio", action="store_true")
    ap.add_argument("--dragonui", action="store_true")
    ap.add_argument("--dxvk", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--allow-unsafe-client-folder", action="store_true")
    a = ap.parse_args(argv)
    stage = a.stage or os.path.join(tempfile.gettempdir(), "familyguild-client-upgrades")
    try:
        if a.stage_pack:
            stage_pack(stage)
            return 0
        if not a.wow_dir:
            raise InstallError("--wow-dir is required")
        check_client_folder(a.wow_dir, a.allow_unsafe_client_folder)
        comps = ["aio", "dragonui", "dxvk"] if a.all else [c for c in ("aio", "dragonui", "dxvk") if getattr(a, c)]
        if not comps:
            raise InstallError("choose --aio, --dragonui, --dxvk or --all")
        log: List[str] = []
        if a.uninstall:
            uninstall(a.wow_dir, comps, a.dry_run, log)
        else:
            if "aio" in comps:
                install_aio(a.wow_dir, a.dry_run, log)
            if "dragonui" in comps:
                install_dragonui(a.wow_dir, stage, a.dry_run, log)
            if "dxvk" in comps:
                install_dxvk(a.wow_dir, stage, a.dry_run, log)
        print("\n".join(log))
        return 0
    except InstallError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
