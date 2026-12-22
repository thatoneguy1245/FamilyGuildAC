#!/usr/bin/env python3
r"""Family Guild Wow.exe patcher: 4 GB Large Address Aware + GlueXML signature unlock.

Pure Python stdlib (runs on Windows with Python 3.8+ and on Linux/macOS for checks).
Targets the 32-bit WotLK 3.3.5a build 12340 client executable.

What it does
  * --status   : report PE type, Large Address Aware flag and GlueXML patch state (read-only).
  * --apply    : back up the current Wow.exe first, then set the LAA flag and/or apply the
                 GlueXML unlock (default: both). Idempotent: already-applied patches are skipped.
  * --restore  : put the backup back.

Safety
  * The original is saved as Wow.exe.familyguild-original before the first change and is never
    overwritten afterwards. The immediately previous Wow.exe is saved as Wow.exe.familyguild-prev.
  * GlueXML byte patches are only written when every site holds the known original bytes (stock
    build 12340) or is already patched. If the exe was patched by another tool in a way we do not
    recognise, the GlueXML step is refused and nothing is written (use the status output).
  * Only the Family Guild client copy should be patched, never the main WoW client.

GlueXML / LAA byte offsets are the file offsets used by the MIT-licensed
St0nys-AIO-WoW-EXE-Patcher (Raz0r1337/St0nys-AIO-WoW-EXE-Patcher, patches "laa" and "glue").

Usage (Windows, from the folder that holds this script):
    py scripts\patch_wow_exe.py --wow-dir "C:\Games\WOW-FamilyGuild" --status
    py scripts\patch_wow_exe.py --wow-dir "C:\Games\WOW-FamilyGuild" --apply
    py scripts\patch_wow_exe.py --wow-dir "C:\Games\WOW-FamilyGuild" --restore
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import os
import shutil
import struct
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

STOCK_12340_SHA256 = "AA63A5750D60EF16746C686B3D5E26876D98953EAB08B1C026CD0FAF78E88CB8"
BACKUP_SUFFIX = ".familyguild-original"
PREV_SUFFIX = ".familyguild-prev"

IMAGE_FILE_MACHINE_I386 = 0x014C
IMAGE_FILE_LARGE_ADDRESS_AWARE = 0x0020
PE32_MAGIC = 0x010B

# (file offset, original bytes, patched bytes)
GLUE_PATCHES: List[Tuple[int, bytes, bytes]] = [
    (0x1F41BF, bytes.fromhex("74"), bytes.fromhex("EB")),
    (0x415A27, bytes.fromhex("5E8BE55DC3"), bytes.fromhex("B0035EC9C3")),
    (0x415A3F, bytes.fromhex("01"), bytes.fromhex("03")),
    (0x415A95, bytes.fromhex("01"), bytes.fromhex("03")),
    (0x415B46, bytes.fromhex("7F"), bytes.fromhex("EB")),
    (0x415B5F, bytes.fromhex("83C0035E8BE55D"), bytes.fromhex("B803000000EBED")),
]


class PatchError(Exception):
    pass


@dataclass
class PEInfo:
    machine: int
    characteristics_offset: int
    characteristics: int
    optional_magic: int

    @property
    def is_32bit(self) -> bool:
        return self.machine == IMAGE_FILE_MACHINE_I386 and self.optional_magic == PE32_MAGIC

    @property
    def laa(self) -> bool:
        return bool(self.characteristics & IMAGE_FILE_LARGE_ADDRESS_AWARE)


def parse_pe(data: bytes) -> PEInfo:
    if len(data) < 0x40 or data[:2] != b"MZ":
        raise PatchError("Not a Windows executable (missing MZ header).")
    (pe_off,) = struct.unpack_from("<I", data, 0x3C)
    if pe_off + 24 > len(data) or data[pe_off:pe_off + 4] != b"PE\0\0":
        raise PatchError("Not a PE executable (missing PE signature).")
    machine = struct.unpack_from("<H", data, pe_off + 4)[0]
    characteristics = struct.unpack_from("<H", data, pe_off + 22)[0]
    optional_magic = struct.unpack_from("<H", data, pe_off + 24)[0]
    return PEInfo(machine, pe_off + 22, characteristics, optional_magic)


def glue_state(data: bytes) -> str:
    """'patched', 'original', or 'unknown'."""
    states = set()
    for off, orig, patched in GLUE_PATCHES:
        chunk = data[off:off + len(orig)]
        if len(chunk) != len(orig):
            return "unknown"
        if chunk == patched:
            states.add("patched")
        elif chunk == orig:
            states.add("original")
        else:
            states.add("unknown")
    if states == {"patched"}:
        return "patched"
    if states == {"original"}:
        return "original"
    if "unknown" in states:
        return "unknown"
    return "partial"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def find_exe(wow_dir: Optional[str], exe: Optional[str]) -> str:
    if exe:
        return exe
    if not wow_dir:
        raise PatchError("Give --wow-dir <client folder> or --exe <path to Wow.exe>.")
    for name in ("Wow.exe", "wow.exe", "WOW.exe"):
        p = os.path.join(wow_dir, name)
        if os.path.isfile(p):
            return p
    raise PatchError(f"No Wow.exe found in {wow_dir}")


def status(path: str) -> Dict[str, object]:
    with open(path, "rb") as f:
        data = f.read()
    pe = parse_pe(data)
    digest = sha256_bytes(data)
    backup = path + BACKUP_SUFFIX
    return {
        "path": path,
        "size": len(data),
        "sha256": digest,
        "stock_12340": digest == STOCK_12340_SHA256,
        "is_32bit": pe.is_32bit,
        "laa": pe.laa,
        "glue": glue_state(data),
        "backup": backup if os.path.isfile(backup) else None,
    }


def print_status(st: Dict[str, object]) -> None:
    print(f"File:              {st['path']}")
    print(f"Size:              {st['size']} bytes")
    print(f"SHA-256:           {st['sha256']}" + ("  (stock 3.3.5a 12340)" if st["stock_12340"] else ""))
    print(f"32-bit PE:         {'yes' if st['is_32bit'] else 'NO'}")
    print(f"4 GB (LAA) flag:   {'ON' if st['laa'] else 'off'}")
    glue = {"patched": "unlocked", "original": "locked (stock)", "partial": "partly patched", "unknown": "unknown / other patcher"}
    print(f"GlueXML:           {glue.get(str(st['glue']), st['glue'])}")
    print(f"Original backup:   {st['backup'] or '(none yet)'}")


def _backup(path: str, dry_run: bool) -> List[str]:
    msgs = []
    original = path + BACKUP_SUFFIX
    if not os.path.exists(original):
        msgs.append(f"Backed up original as {os.path.basename(original)}")
        if not dry_run:
            shutil.copy2(path, original)
    else:
        msgs.append(f"Original backup already exists ({os.path.basename(original)}); kept unchanged")
    msgs.append(f"Saved previous Wow.exe as {os.path.basename(path + PREV_SUFFIX)}")
    if not dry_run:
        shutil.copy2(path, path + PREV_SUFFIX)
    return msgs


def apply(path: str, laa: bool = True, glue: bool = True, dry_run: bool = False,
          allow_unknown_glue: bool = False) -> List[str]:
    with open(path, "rb") as f:
        data = bytearray(f.read())
    pe = parse_pe(bytes(data))
    if not pe.is_32bit:
        raise PatchError("Wow.exe is not a 32-bit PE executable; refusing to patch.")
    msgs: List[str] = []
    changed = False

    glue_now = glue_state(bytes(data))
    if glue:
        if glue_now == "patched":
            msgs.append("GlueXML unlock: already applied")
        elif glue_now in ("original", "partial") or allow_unknown_glue:
            if glue_now == "unknown" and not allow_unknown_glue:
                raise PatchError("GlueXML bytes are unrecognised.")
            for off, orig, patched in GLUE_PATCHES:
                cur = bytes(data[off:off + len(orig)])
                if cur == patched:
                    continue
                if cur != orig and not allow_unknown_glue:
                    raise PatchError(f"Unexpected bytes at 0x{off:X}; refusing GlueXML patch.")
                data[off:off + len(patched)] = patched
                changed = True
            msgs.append("GlueXML unlock: applied")
        else:
            raise PatchError(
                "GlueXML signature bytes do not match stock 3.3.5a 12340 or this patch. "
                "The exe may have been modified by another patcher. Nothing was written. "
                "Run --status and patch GlueXML with the tool that modified it, or use --laa-only.")

    if laa:
        if pe.laa:
            msgs.append("4 GB (LAA) flag: already ON")
        else:
            new = pe.characteristics | IMAGE_FILE_LARGE_ADDRESS_AWARE
            struct.pack_into("<H", data, pe.characteristics_offset, new)
            changed = True
            msgs.append("4 GB (LAA) flag: turned ON")

    if not changed:
        msgs.append("Nothing to change.")
        return msgs

    msgs = _backup(path, dry_run) + msgs
    if dry_run:
        msgs.append("Dry run: Wow.exe was not modified.")
        return msgs
    tmp = path + ".familyguild-tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
    msgs.append("Wrote patched " + os.path.basename(path))
    return msgs


def restore(path: str, dry_run: bool = False) -> List[str]:
    original = path + BACKUP_SUFFIX
    if not os.path.isfile(original):
        raise PatchError(f"No backup found at {original}")
    if dry_run:
        return [f"Dry run: would restore {os.path.basename(original)} -> {os.path.basename(path)}"]
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(path, path + f".familyguild-before-restore-{stamp}")
    shutil.copy2(original, path)
    return [f"Restored original Wow.exe from {os.path.basename(original)}"]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Family Guild Wow.exe 4 GB LAA + GlueXML unlock patcher")
    ap.add_argument("--wow-dir", help="Family Guild client folder that contains Wow.exe")
    ap.add_argument("--exe", help="direct path to Wow.exe")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--status", action="store_true", help="show current state (default)")
    g.add_argument("--apply", action="store_true", help="back up, then apply LAA + GlueXML unlock")
    g.add_argument("--restore", action="store_true", help="restore the original backup")
    ap.add_argument("--laa-only", action="store_true", help="with --apply: only set the 4 GB flag")
    ap.add_argument("--glue-only", action="store_true", help="with --apply: only unlock GlueXML")
    ap.add_argument("--dry-run", action="store_true", help="show what would change without writing")
    args = ap.parse_args(argv)
    try:
        path = find_exe(args.wow_dir, args.exe)
        if not os.path.isfile(path):
            raise PatchError(f"File not found: {path}")
        if args.apply:
            laa = not args.glue_only
            glue = not args.laa_only
            for m in apply(path, laa=laa, glue=glue, dry_run=args.dry_run):
                print(m)
            print()
        elif args.restore:
            for m in restore(path, dry_run=args.dry_run):
                print(m)
            print()
        print_status(status(path))
        return 0
    except PatchError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
