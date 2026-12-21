#!/usr/bin/env python3
"""Patch a stock WoW 3.3.5a AreaTable.dbc to enable flying in the Old World.

Sets AREA_FLAG_FLYING (0x00000400) and AREA_FLAG_EnableFlightBoundsonMap
(0x00004000) on all non-zero-flag AreaTable records belonging to the selected
continents (default: 0 = Eastern Kingdoms, 1 = Kalimdor, 530 = Outland +
Burning Crusade starter zones / Isle of Quel'Danas).

Pure Python stdlib (no external dependencies). Preserves the WDBC header,
non-flag columns, zero-flag sentinel rows, and string block byte-for-byte.

Usage:
    python3 scripts/patch_areatable_flying.py \
        --input /path/to/stock/AreaTable.dbc \
        --output /path/to/patched/AreaTable.dbc

    python3 scripts/patch_areatable_flying.py \
        --input /path/to/stock/AreaTable.dbc --dry-run
"""

from __future__ import annotations

import argparse
import pathlib
import struct
import sys
from dataclasses import dataclass
from typing import Dict, Iterable, List, Set, Tuple

WDBC_MAGIC = b"WDBC"
HEADER_STRUCT = struct.Struct("<4s4I")

# AreaTable.dbc (WoW 3.3.5a build 12340) field indices:
#   0: ID (uint32)
#   1: ContinentID / MapID (uint32)
#   2: ParentAreaID (uint32)
#   3: AreaBit (uint32)
#   4: Flags (uint32)
FIELD_ID = 0
FIELD_CONTINENT_ID = 1
FIELD_FLAGS = 4

AREA_FLAG_FLYING = 0x00000400
AREA_FLAG_ENABLE_FLIGHT_BOUNDS_ON_MAP = 0x00004000
FLYING_FLAGS_MASK = AREA_FLAG_FLYING | AREA_FLAG_ENABLE_FLIGHT_BOUNDS_ON_MAP

DEFAULT_CONTINENTS = (0, 1, 530)

CONTINENT_NAMES = {
    0: "Eastern Kingdoms",
    1: "Kalimdor",
    530: "Outland + BC Starter Zones",
    571: "Northrend",
}


@dataclass
class PatchStats:
    total_records: int
    field_count: int
    record_size: int
    string_block_size: int
    continents_targeted: Tuple[int, ...]
    continent_totals: Dict[int, int]
    continent_nonzero_flags: Dict[int, int]
    continent_patched: Dict[int, int]
    continent_already_flyable: Dict[int, int]
    total_patched: int


def parse_wdbc(raw: bytes) -> Tuple[int, int, int, bytearray, bytes]:
    """Validate and split a WDBC binary into header counts, record buffer, and string block."""
    if len(raw) < HEADER_STRUCT.size:
        raise ValueError(f"File too short to be a WDBC ({len(raw)} bytes)")
    magic, record_count, field_count, record_size, string_block_size = HEADER_STRUCT.unpack_from(raw, 0)
    if magic != WDBC_MAGIC:
        raise ValueError(f"Invalid WDBC magic: {magic!r} (expected {WDBC_MAGIC!r})")
    if field_count <= FIELD_FLAGS:
        raise ValueError(f"AreaTable.dbc field_count={field_count} is too small (need > {FIELD_FLAGS})")
    if record_size != field_count * 4:
        raise ValueError(
            f"Unsupported record_size={record_size} for field_count={field_count} (expected {field_count * 4})"
        )
    records_end = HEADER_STRUCT.size + record_count * record_size
    expected_total = records_end + string_block_size
    if len(raw) != expected_total:
        raise ValueError(
            f"WDBC length mismatch: got {len(raw)} bytes, header implies {expected_total} bytes"
        )
    records_buf = bytearray(raw[HEADER_STRUCT.size:records_end])
    string_block = raw[records_end:expected_total]
    return record_count, field_count, record_size, records_buf, string_block


def patch_areatable_bytes(
    raw: bytes,
    continents: Iterable[int] = DEFAULT_CONTINENTS,
    flags_mask: int = FLYING_FLAGS_MASK,
) -> Tuple[bytes, PatchStats]:
    """Return (patched_bytes, PatchStats) with flying flags OR'd on target continents."""
    target_set: Set[int] = set(continents)
    record_count, field_count, record_size, records_buf, string_block = parse_wdbc(raw)

    continent_totals: Dict[int, int] = {c: 0 for c in target_set}
    continent_nonzero: Dict[int, int] = {c: 0 for c in target_set}
    continent_patched: Dict[int, int] = {c: 0 for c in target_set}
    continent_already: Dict[int, int] = {c: 0 for c in target_set}
    total_patched = 0

    for idx in range(record_count):
        base = idx * record_size
        continent_id = struct.unpack_from("<I", records_buf, base + FIELD_CONTINENT_ID * 4)[0]
        if continent_id not in target_set:
            continue

        continent_totals[continent_id] += 1
        flags_offset = base + FIELD_FLAGS * 4
        flags = struct.unpack_from("<I", records_buf, flags_offset)[0]
        if flags == 0:
            continue

        continent_nonzero[continent_id] += 1
        new_flags = flags | flags_mask
        if new_flags != flags:
            struct.pack_into("<I", records_buf, flags_offset, new_flags)
            continent_patched[continent_id] += 1
            total_patched += 1
        else:
            continent_already[continent_id] += 1

    header = HEADER_STRUCT.pack(
        WDBC_MAGIC, record_count, field_count, record_size, len(string_block)
    )
    out_bytes = header + bytes(records_buf) + string_block
    stats = PatchStats(
        total_records=record_count,
        field_count=field_count,
        record_size=record_size,
        string_block_size=len(string_block),
        continents_targeted=tuple(sorted(target_set)),
        continent_totals=continent_totals,
        continent_nonzero_flags=continent_nonzero,
        continent_patched=continent_patched,
        continent_already_flyable=continent_already,
        total_patched=total_patched,
    )
    return out_bytes, stats


def format_stats(stats: PatchStats, dry_run: bool = False) -> str:
    mode = "DRY-RUN" if dry_run else "PATCHED"
    lines: List[str] = [
        f"AreaTable.dbc [{mode}]",
        f"  Records : {stats.total_records} ({stats.field_count} fields, {stats.record_size} B/rec, {stats.string_block_size} B strings)",
        f"  Flags   : 0x{AREA_FLAG_FLYING:08X} (AREA_FLAG_FLYING) | 0x{AREA_FLAG_ENABLE_FLIGHT_BOUNDS_ON_MAP:08X} (EnableFlightBoundsonMap)",
    ]
    for cid in stats.continents_targeted:
        cname = CONTINENT_NAMES.get(cid, f"Map {cid}")
        lines.append(
            f"  Continent {cid:>3} ({cname}): "
            f"total={stats.continent_totals[cid]}, "
            f"nonzero_flags={stats.continent_nonzero_flags[cid]}, "
            f"patched={stats.continent_patched[cid]}, "
            f"already_flyable={stats.continent_already_flyable[cid]}"
        )
    lines.append(f"  Total rows updated: {stats.total_patched}")
    return "\n".join(lines)


def parse_continents(value: str) -> Tuple[int, ...]:
    parts = [p.strip() for p in value.split(",") if p.strip()]
    if not parts:
        raise argparse.ArgumentTypeError("At least one continent ID is required")
    return tuple(int(p) for p in parts)


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Patch WoW 3.3.5a AreaTable.dbc to enable flying in Eastern Kingdoms, Kalimdor, and BC starter zones."
    )
    parser.add_argument("--input", "-i", required=True, type=pathlib.Path, help="Input stock AreaTable.dbc")
    parser.add_argument("--output", "-o", type=pathlib.Path, help="Output patched AreaTable.dbc (required unless --dry-run)")
    parser.add_argument(
        "--continents",
        default="0,1,530",
        type=parse_continents,
        help="Comma-separated ContinentIDs to patch (default: 0,1,530)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Inspect and report changes without writing an output file")
    args = parser.parse_args(argv)

    if not args.dry_run and args.output is None:
        parser.error("--output is required unless --dry-run is specified")

    if not args.input.is_file():
        print(f"ERROR: input file not found: {args.input}", file=sys.stderr)
        return 1

    raw = args.input.read_bytes()
    patched, stats = patch_areatable_bytes(raw, continents=args.continents)
    print(format_stats(stats, dry_run=args.dry_run))

    if not args.dry_run and args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(patched)
        print(f"Wrote {len(patched)} bytes -> {args.output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
