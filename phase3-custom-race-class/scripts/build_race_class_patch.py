#!/usr/bin/env python3
"""Build Phase 3 client/server DBCs, UI staging, Patch-Z.MPQ, and spell_dbc SQL.

Reads local extracted WotLK 3.3.5a (build 12340) DBCs from --dbc-dir (never modifies
them and never commits them), optionally overlays HD base DBCs from --overlay-dbc-dir
(e.g., Project Reforged patch-A/patch-C DBCs), applies config/{races,classes,spells}.yaml,
optionally wires full-armor Cataclysm Goblin (ID 9) & Worgen (ID 27) models from
--worgoblin-dbc-dir (filtering any missing CharSections textures against
--worgoblin-assets-dir) and retail HD creature displays from --retail-creatures-config,
writes patched DBCs into <out>/stage/DBFilesClient/, copies client-ui/Interface/,
emits spell_dbc SQL, and optionally packs <out>/Patch-Z.MPQ via mpqcli.
"""
import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import yaml

from wdbc_ext import DBC, DBC_FORMATS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

SPELL_FIELDS = 234
F_STANCES_LO, F_STANCES_HI = 12, 13
F_POWER_TYPE = 41
F_MANA_COST = 42
F_REAGENT_START, F_REAGENT_END = 52, 68
F_EQUIPPED_CLASS, F_EQUIPPED_SUBCLASS, F_EQUIPPED_INV = 68, 69, 70
F_MANA_COST_PCT = 204
F_RUNE_COST_ID = 226
F_DIESIDES, F_BASEPTS = 74, 80
F_NAME, F_RANK, F_DESC, F_TIP = 136, 153, 170, 187
MIN_CUSTOM_SPELL_ID = 90000

STARTER_CLASS_SKILLS = {415, 136, 173, 228, 95, 162}
STARTER_RACE_SKILLS = {109, 98}

# Worgoblin full-armor model constants (mod-worgoblin maps Worgen to Race ID 12,
# which collides with FamilyGuild's Duskborn; we cleanly renumber Worgen 12 -> 27).
WORGOBLIN_SRC_GOBLIN_RACE = 9
WORGOBLIN_SRC_WORGEN_RACE = 12
FAMILYGUILD_GOBLIN_RACE = 9
FAMILYGUILD_WORGEN_RACE = 27
WORGOBLIN_MODEL_IDS = (831, 832, 3141, 3142)
WORGOBLIN_DISPLAY_IDS = (6894, 6895, 29422, 29423)
WORGOBLIN_RACE_MAP = {
    WORGOBLIN_SRC_GOBLIN_RACE: FAMILYGUILD_GOBLIN_RACE,
    WORGOBLIN_SRC_WORGEN_RACE: FAMILYGUILD_WORGEN_RACE,
}
WORGOBLIN_CHR_OVERRIDES = {
    FAMILYGUILD_GOBLIN_RACE: {
        "male_display_id": 6894,
        "female_display_id": 6895,
        "client_prefix": "Go",
        "client_file_string": "Goblin",
    },
    FAMILYGUILD_WORGEN_RACE: {
        "male_display_id": 29422,
        "female_display_id": 29423,
        "client_prefix": "Wo",
        "client_file_string": "Worgen",
    },
}


# Medviten/WHE-32-bit + WHE-common full-armor model constants (Goblin 9, Worgen 12->27,
# Pandaren 13->14, Void Elf 14->18, Kul Tiran 15->20, Vulpera 16->17).
# Duskborn (Race ID 12) is never touched by WHE import.
WHE_RACE_MAP = {
    9:  9,   # Goblin -> Goblin (9)
    12: 27,  # Worgen (WHE 12) -> Worgen (27)
    13: 14,  # Pandaren (WHE 13) -> Pandaren (14)
    14: 18,  # Void Elf (WHE 14) -> Void Elf (18)
    15: 20,  # Kul Tiran (WHE 15) -> Kul Tiran (20)
    16: 17,  # Vulpera (WHE 16) -> Vulpera (17)
}
WHE_MODEL_IDS = (
    40021, 40022,  # GoblinPC M/F
    3141,  3142,   # Worgen M/F
    40006, 40007,  # Pandaren M/F
    40017, 40018,  # VoidElf M/F
    40008, 40009,  # KulTiran M/F
    40004, 40005,  # Vulpera M/F
)
WHE_DISPLAY_IDS = (
    40033, 40034,  # GoblinPC M/F
    29422, 29423,  # Worgen M/F
    40017, 40018,  # Pandaren M/F
    40027, 40028,  # VoidElf M/F
    40021, 40022,  # KulTiran M/F
    40015, 40016,  # Vulpera M/F
)
WHE_CHR_OVERRIDES = {
    9:  {"male_display_id": 40033, "female_display_id": 40034, "client_prefix": "Go", "client_file_string": "Goblin"},
    27: {"male_display_id": 29422, "female_display_id": 29423, "client_prefix": "Wo", "client_file_string": "Worgen"},
    14: {"male_display_id": 40017, "female_display_id": 40018, "client_prefix": "Pa", "client_file_string": "Pandaren"},
    17: {"male_display_id": 40015, "female_display_id": 40016, "client_prefix": "Vu", "client_file_string": "Vulpera"},
    18: {"male_display_id": 40027, "female_display_id": 40028, "client_prefix": "Be", "client_file_string": "VoidElf"},
    20: {"male_display_id": 40021, "female_display_id": 40022, "client_prefix": "Kt", "client_file_string": "KulTiran"},
}

# Exact AzerothCore 2a2211cd8 spell_dbc column typing (234 columns):
SPELL_FLOAT_COLS = {
    47, 77, 78, 79, 101, 102, 103, 119, 120, 121,
    216, 217, 218, 229, 230, 231,
}
SPELL_STRING_COLS = (
    set(range(136, 152))
    | set(range(153, 169))
    | set(range(170, 186))
    | set(range(187, 203))
)
SPELL_SIGNED_COLS = (
    {0, 13, 15, 41, 224, 228}
    | set(range(52, 71))
    | {74, 75, 76, 80, 81, 82}
    | set(range(110, 116))
)


def _fmt_spell_col(idx, v, dbc):
    if idx in SPELL_STRING_COLS:
        s = dbc.get_string(v).replace("\\", "\\\\").replace("'", "''")
        return f"'{s}'"
    if idx in SPELL_FLOAT_COLS:
        fv = struct.unpack("<f", struct.pack("<I", v & 0xFFFFFFFF))[0]
        return f"{fv:.6g}"
    if idx in SPELL_SIGNED_COLS:
        return str(struct.unpack("<i", struct.pack("<I", v & 0xFFFFFFFF))[0])
    return str(v & 0xFFFFFFFF)


def _index_asset_files(assets_dir):
    """Build a lowercase backslash-normalized set of relative file paths under assets_dir."""
    files = set()
    for dp, _, fns in os.walk(assets_dir):
        for fn in fns:
            rel = os.path.relpath(os.path.join(dp, fn), assets_dir).replace("/", "\\").lower()
            files.add(rel)
    return files


def _resolve_source_dbc(fname, dbc_dir, overlay_dbc_dir=None, fallback_dbc_dir=None):
    """Resolve source DBC path in priority order: overlay -> base -> fallback."""
    for d in (overlay_dbc_dir, dbc_dir, fallback_dbc_dir):
        if d:
            p = os.path.join(d, fname)
            if os.path.exists(p):
                return p
    return None


def patch_chr_races(dbc, races_cfg, worgoblin_enabled=False, retail_creatures=None, whe_enabled=False):
    retail_by_race = {}
    if retail_creatures:
        for m in retail_creatures.get("models", []):
            rid = m.get("race_id")
            if rid is None:
                continue
            entry = retail_by_race.setdefault(int(rid), {})
            for g in m.get("genders", []):
                if g == "male":
                    entry["male_display_id"] = int(m["display_info_id"])
                elif g == "female":
                    entry["female_display_id"] = int(m["display_info_id"])

    added = []
    for race in races_cfg["races"]:
        rid = int(race["id"])
        src = dbc.find(int(race["clone_from_race"]))
        if src is None:
            # Synthetic test DBCs may only include stock playable races (1..8, 10, 11)
            src = dbc.find(10 if int(race["alliance"]) == 1 else 1)
        if src is None:
            raise SystemExit(f"ChrRaces.dbc: clone_from_race {race['clone_from_race']} not found")

        male_disp = int(race["male_display_id"])
        female_disp = int(race["female_display_id"])
        prefix = race["client_prefix"]
        file_str = race["client_file_string"]

        if whe_enabled and rid in WHE_CHR_OVERRIDES:
            ov = WHE_CHR_OVERRIDES[rid]
            male_disp = ov["male_display_id"]
            female_disp = ov["female_display_id"]
            prefix = ov["client_prefix"]
            file_str = ov["client_file_string"]
        elif worgoblin_enabled and rid in WORGOBLIN_CHR_OVERRIDES:
            ov = WORGOBLIN_CHR_OVERRIDES[rid]
            male_disp = ov["male_display_id"]
            female_disp = ov["female_display_id"]
            prefix = ov["client_prefix"]
            file_str = ov["client_file_string"]

        if rid in retail_by_race:
            if "male_display_id" in retail_by_race[rid]:
                male_disp = retail_by_race[rid]["male_display_id"]
            if "female_display_id" in retail_by_race[rid]:
                female_disp = retail_by_race[rid]["female_display_id"]

        rec = list(src)
        rec[0] = rid
        rec[1] = int(race["flags"])
        rec[2] = int(race["faction_id"])
        rec[4] = male_disp
        rec[5] = female_disp
        rec[6] = dbc.add_string(prefix)
        rec[7] = int(race["base_language"])
        rec[11] = dbc.add_string(file_str)
        rec[12] = int(race["cinematic_sequence_id"])
        rec[13] = int(race["alliance"])
        rec[14] = dbc.add_string(race["name"])
        rec[31] = dbc.add_string(race["name_female"])
        rec[48] = dbc.add_string(race["name_male"])
        rec[68] = int(race["required_expansion"])

        existing = dbc.find(rid)
        if existing is not None:
            dbc.records[dbc.records.index(existing)] = rec
        else:
            dbc.records.append(rec)
        added.append(rid)
    return added


def patch_chr_classes(dbc, classes_cfg):
    added = []
    for cls in classes_cfg["classes"]:
        cid = int(cls["id"])
        src = dbc.find(int(cls["clone_from_class"]))
        if src is None:
            raise SystemExit(f"ChrClasses.dbc: clone_from_class {cls['clone_from_class']} not found")
        rec = list(src)
        rec[0] = cid
        rec[2] = int(cls["power_type"])
        rec[4] = dbc.add_string(cls["name"])
        rec[21] = dbc.add_string(cls["name_female"])
        rec[38] = dbc.add_string(cls["name_male"])
        rec[55] = dbc.add_string(cls["filename"])
        rec[56] = int(cls["spell_class_set"])
        rec[59] = int(cls["required_expansion"])

        existing = dbc.find(cid)
        if existing is not None:
            dbc.records[dbc.records.index(existing)] = rec
        else:
            dbc.records.append(rec)
        added.append(cid)
    return added


STOCK_PLAYABLE_RACES = [1, 2, 3, 4, 5, 6, 7, 8, 10, 11]
ALL_PLAYABLE_RACES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27]
ALL_PLAYABLE_CLASSES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]
STOCK_PLAYABLE_RACE_MASK = sum(1 << (r - 1) for r in STOCK_PLAYABLE_RACES)  # 1791
ALL_PLAYABLE_RACE_MASK = sum(1 << (r - 1) for r in ALL_PLAYABLE_RACES)      # 133169151 (0x07EFFDFF)

# Racial / language / racial-mount skills stay race-locked on purpose.
RACE_LOCKED_SKILLS = {
    98, 109, 111, 113, 115, 137, 313, 315, 673, 759,          # languages
    101, 124, 125, 126, 220, 733, 753, 754, 756, 760,         # racials
    148, 149, 150, 152, 533, 553, 554, 713,                   # racial mounts
    493,                                                      # Night Elf racial skill line
}


def patch_char_base_info(dbc, races_cfg, classes_cfg):
    """Any race can be any class: every (race, class) pair of the 26 x 15 grid."""
    existing = {(r[0], r[1]) for r in dbc.records}
    added = 0
    for rid in ALL_PLAYABLE_RACES:
        for cid in ALL_PLAYABLE_CLASSES:
            if (rid, cid) not in existing:
                dbc.records.append([rid, cid])
                existing.add((rid, cid))
                added += 1
    return added


def patch_char_start_outfit(dbc, races_cfg, classes_cfg):
    """Give every (race, class, gender) a starting outfit."""
    custom_race_clone = {int(r["id"]): int(r["clone_from_race"]) for r in races_cfg["races"]}
    custom_clone = {int(c["id"]): int(c["clone_from_class"]) for c in classes_cfg["classes"]}

    existing = {(r[1], r[2], r[3]) for r in dbc.records}
    next_id = dbc.max_id(0) + 1
    added = 0
    snapshot = [list(r) for r in dbc.records]

    def find(r_id, c_id, gender):
        for r in snapshot:
            if r[1] == r_id and r[2] == c_id and r[3] == gender:
                return r
        return None

    def find_any_race(c_id, gender):
        for r in snapshot:
            if r[2] == c_id and r[3] == gender and r[1] in ALL_PLAYABLE_RACES:
                return r
        return None

    for rid in ALL_PLAYABLE_RACES:
        for cid in ALL_PLAYABLE_CLASSES:
            for gender in (0, 1):
                if (rid, cid, gender) in existing:
                    continue
                tpl_class = custom_clone.get(cid, cid)
                tpl = find(rid, tpl_class, gender)
                if tpl is None and rid in custom_race_clone:
                    cr = custom_race_clone[rid]
                    if cr != rid:
                        tpl = find(cr, tpl_class, gender)
                if tpl is None:
                    tpl = find_any_race(tpl_class, gender)
                for fb in (8, 1):
                    if tpl is None:
                        tpl = find(rid, fb, gender) or find_any_race(fb, gender)
                if tpl is None:
                    raise SystemExit(f"CharStartOutfit.dbc: no template for race {rid} class {cid} gender {gender}")
                rec = list(tpl)
                rec[0] = next_id
                rec[1] = rid
                rec[2] = cid
                rec[3] = gender
                dbc.records.append(rec)
                existing.add((rid, cid, gender))
                next_id += 1
                added += 1
    return added


def patch_char_sections(dbc, races_cfg, worgoblin_cs=None, asset_files=None, whe_cs=None, whe_asset_files=None):
    """Patch CharSections.dbc for all custom races.

    When worgoblin_cs (loaded from --worgoblin-dbc-dir) is provided, Goblin (9) and
    Worgen (renumbered 12 -> 27) are imported from worgoblin_cs instead of stock/cloned
    rows. If asset_files (from --worgoblin-assets-dir) is provided, every non-empty
    texture path in columns 4, 5, 6 is strictly verified against asset_files and rows
    referencing missing BLP files are dropped so character creation never renders blank
    or green textures. Duskborn (12) is never touched by Worgoblin import.
    """
    added = 0
    filtered = 0
    whe_targets = set(WHE_RACE_MAP.values()) if whe_cs is not None else set()
    worgoblin_targets = (set(WORGOBLIN_RACE_MAP.values()) - whe_targets) if worgoblin_cs is not None else set()

    for race in races_cfg["races"]:
        rid = int(race["id"])
        if rid in whe_targets or rid in worgoblin_targets:
            continue
        src_rid = int(race["clone_from_race"])
        mode = race.get("char_sections_mode", "clone")

        if mode == "keep_playable":
            own_rows = [r for r in dbc.records if r[1] == rid]
            if own_rows:
                for r in own_rows:
                    r[7] = (r[7] & ~0x8) | 0x1
                    added += 1
                continue
            src_rid = 10 if int(race["alliance"]) == 1 else 1

        # Replace existing rows for rid (e.g., Fel Orc on Race 12) with clones of src_rid
        dbc.records = [r for r in dbc.records if r[1] != rid]
        next_id = dbc.max_id(0) + 1
        src_rows = [r for r in dbc.records if r[1] == src_rid]
        for sr in src_rows:
            rec = list(sr)
            rec[0] = next_id
            rec[1] = rid
            if mode == "clone_unlock_npc" and (rec[7] & 0x8):
                rec[7] = (rec[7] & ~0x8) | 0x1
            elif mode == "clone_unlock_dk" and (rec[7] & 0x4):
                rec[7] = (rec[7] & ~0x4) | 0x1
            dbc.records.append(rec)
            next_id += 1
            added += 1

    if whe_cs is not None:
        # Remove existing rows ONLY for the 6 WHE races (9, 14, 17, 18, 20, 27) — Duskborn (12) stays intact!
        dbc.records = [r for r in dbc.records if r[1] not in whe_targets]
        next_id = dbc.max_id(0) + 1
        for src_rid, dst_rid in WHE_RACE_MAP.items():
            for sr in whe_cs.records:
                if sr[1] != src_rid:
                    continue
                texs = [whe_cs.get_string(sr[c]) for c in (4, 5, 6)]
                if whe_asset_files is not None:
                    if not all((not t) or (t.lower().replace("/", "\\") in whe_asset_files) for t in texs):
                        filtered += 1
                        continue
                rec = list(sr)
                rec[0] = next_id
                rec[1] = dst_rid
                rec[4] = dbc.add_string(texs[0])
                rec[5] = dbc.add_string(texs[1])
                rec[6] = dbc.add_string(texs[2])
                dbc.records.append(rec)
                next_id += 1
                added += 1

    if worgoblin_cs is not None and worgoblin_targets:
        # Remove existing rows ONLY for Worgoblin targets not already covered by WHE
        dbc.records = [r for r in dbc.records if r[1] not in worgoblin_targets]
        next_id = dbc.max_id(0) + 1
        for src_rid, dst_rid in WORGOBLIN_RACE_MAP.items():
            if dst_rid not in worgoblin_targets:
                continue
            for sr in worgoblin_cs.records:
                if sr[1] != src_rid:
                    continue
                texs = [worgoblin_cs.get_string(sr[c]) for c in (4, 5, 6)]
                if asset_files is not None:
                    if not all((not t) or (t.lower() in asset_files) for t in texs):
                        filtered += 1
                        continue
                rec = list(sr)
                rec[0] = next_id
                rec[1] = dst_rid
                rec[4] = dbc.add_string(texs[0])
                rec[5] = dbc.add_string(texs[1])
                rec[6] = dbc.add_string(texs[2])
                dbc.records.append(rec)
                next_id += 1
                added += 1

    return added, filtered


def patch_creature_model_data(dbc, worgoblin_cmd=None, retail_creatures=None, whe_cmd=None):
    """Import Worgoblin full-armor models (831/832/3141/3142) and optional retail HD models."""
    updated = 0
    if worgoblin_cmd is not None:
        for mid in WORGOBLIN_MODEL_IDS:
            sr = worgoblin_cmd.find(mid)
            if sr is None:
                raise SystemExit(f"Worgoblin CreatureModelData.dbc missing ModelID {mid}")
            rec = list(sr)
            rec[2] = dbc.add_string(worgoblin_cmd.get_string(sr[2]))
            existing = dbc.find(mid)
            if existing is not None:
                dbc.records[dbc.records.index(existing)] = rec
            else:
                dbc.records.append(rec)
            updated += 1

    if whe_cmd is not None:
        for mid in WHE_MODEL_IDS:
            sr = whe_cmd.find(mid)
            if sr is None:
                raise SystemExit(f"WHE CreatureModelData.dbc missing ModelID {mid}")
            rec = list(sr)
            rec[2] = dbc.add_string(whe_cmd.get_string(sr[2]))
            existing = dbc.find(mid)
            if existing is not None:
                dbc.records[dbc.records.index(existing)] = rec
            else:
                dbc.records.append(rec)
            updated += 1

    if retail_creatures is not None:
        for m in retail_creatures.get("models", []):
            mid = int(m["model_data_id"])
            clone_id = int(m["clone_from_model_id"])
            src = dbc.find(clone_id)
            if src is None:
                src = dbc.records[0] if dbc.records else [0] * dbc.fields
            rec = list(src)
            rec[0] = mid
            rec[2] = dbc.add_string(m["model_path"])
            existing = dbc.find(mid)
            if existing is not None:
                dbc.records[dbc.records.index(existing)] = rec
            else:
                dbc.records.append(rec)
            updated += 1
    return updated


def patch_creature_display_info(dbc, worgoblin_cdi=None, retail_creatures=None, whe_cdi=None):
    """Import Worgoblin displays (6894/6895/29422/29423) and optional retail HD displays."""
    updated = 0
    if worgoblin_cdi is not None:
        for did in WORGOBLIN_DISPLAY_IDS:
            sr = worgoblin_cdi.find(did)
            if sr is None:
                raise SystemExit(f"Worgoblin CreatureDisplayInfo.dbc missing DisplayID {did}")
            rec = list(sr)
            rec[3] = 0  # ExtendedDisplayInfoID = 0 for full-armor playable models
            for col in (6, 7, 8, 11):
                rec[col] = dbc.add_string(worgoblin_cdi.get_string(sr[col]))
            existing = dbc.find(did)
            if existing is not None:
                dbc.records[dbc.records.index(existing)] = rec
            else:
                dbc.records.append(rec)
            updated += 1

    if whe_cdi is not None:
        for did in WHE_DISPLAY_IDS:
            sr = whe_cdi.find(did)
            if sr is None:
                raise SystemExit(f"WHE CreatureDisplayInfo.dbc missing DisplayID {did}")
            rec = list(sr)
            for sc in (6, 7, 8, 11):
                rec[sc] = dbc.add_string(whe_cdi.get_string(sr[sc]))
            existing = dbc.find(did)
            if existing is not None:
                dbc.records[dbc.records.index(existing)] = rec
            else:
                dbc.records.append(rec)
            updated += 1

    if retail_creatures is not None:
        for m in retail_creatures.get("models", []):
            did = int(m["display_info_id"])
            clone_id = int(m["clone_from_display_id"])
            src = dbc.find(clone_id)
            if src is None:
                src = dbc.records[0] if dbc.records else [0] * dbc.fields
            rec = list(src)
            rec[0] = did
            rec[1] = int(m["model_data_id"])
            rec[3] = 0  # ExtendedDisplayInfoID = 0
            slots = list(m.get("slot_textures", ["", "", ""])) + ["", "", ""]
            rec[6] = dbc.add_string(slots[0])
            rec[7] = dbc.add_string(slots[1])
            rec[8] = dbc.add_string(slots[2])
            rec[11] = dbc.add_string("")
            existing = dbc.find(did)
            if existing is not None:
                dbc.records[dbc.records.index(existing)] = rec
            else:
                dbc.records.append(rec)
            updated += 1
    return updated


def patch_remapped_race_table(dbc, src_dbc, race_map, race_col, id_col=0, string_cols=()):
    """Import remapped race rows from src_dbc into a customization DBC.

    Only replaces rows whose race_col is in race_map.values(); never touches Duskborn (12).
    """
    target_races = set(race_map.values())
    dbc.records = [r for r in dbc.records if r[race_col] not in target_races]
    next_id = (dbc.max_id(id_col) + 1) if id_col is not None else None
    added = 0
    for src_rid, dst_rid in race_map.items():
        for sr in src_dbc.records:
            if sr[race_col] != src_rid:
                continue
            rec = list(sr)
            if id_col is not None:
                rec[id_col] = next_id
                next_id += 1
            rec[race_col] = dst_rid
            for sc in string_cols:
                rec[sc] = dbc.add_string(src_dbc.get_string(sr[sc]))
            dbc.records.append(rec)
            added += 1
    return added


def patch_worgoblin_race_table(dbc, worgoblin_dbc, race_col, id_col=0, string_cols=()):
    """Backwards-compatible wrapper importing Goblin (9) and Worgen (12 -> 27)."""
    return patch_remapped_race_table(dbc, worgoblin_dbc, WORGOBLIN_RACE_MAP, race_col, id_col=id_col, string_cols=string_cols)


def patch_skill_race_class_info(dbc, races_cfg, classes_cfg):
    """Open class, weapon, armor and profession skills to all 26 races and 15 classes."""
    warrior_bit = 1 << (1 - 1)
    mage_bit = 1 << (8 - 1)
    custom_ids = {int(c["id"]) for c in classes_cfg["classes"]}
    runecaster_bit = (1 << (10 - 1)) if 10 in custom_ids else 0
    bard_bit = (1 << (12 - 1)) if 12 in custom_ids else 0
    monk_bit = (1 << (13 - 1)) if 13 in custom_ids else 0
    necro_bit = (1 << (14 - 1)) if 14 in custom_ids else 0
    barb_bit = (1 << (15 - 1)) if 15 in custom_ids else 0
    mage_trees = {6, 8, 237}
    bard_skills = {415, 414, 43, 173, 54, 45, 226, 228, 136, 95, 162, 762}
    monk_skills = {415, 414, 162, 473, 136, 43, 54, 44, 229, 95, 762}
    necro_skills = {415, 136, 173, 43, 228, 95, 162, 762}
    barb_skills = {415, 414, 413, 44, 172, 54, 160, 43, 55, 229, 176, 45, 95, 162, 762}
    stock_mask = STOCK_PLAYABLE_RACE_MASK
    changed = 0
    for rec in dbc.records:
        before = (rec[2], rec[3])
        skill_id = rec[1]
        is_shared_prof = bool((rec[3] & mage_bit) and (rec[3] & warrior_bit))
        if skill_id not in RACE_LOCKED_SKILLS and rec[2] != 0 and (rec[2] & stock_mask):
            rec[2] |= ALL_PLAYABLE_RACE_MASK
        if runecaster_bit and rec[3] != 0 and (rec[3] & mage_bit) and skill_id not in mage_trees:
            rec[3] |= runecaster_bit
        if bard_bit and rec[3] != 0 and (skill_id in bard_skills or is_shared_prof):
            rec[3] |= bard_bit
        if monk_bit and rec[3] != 0 and (skill_id in monk_skills or is_shared_prof):
            rec[3] |= monk_bit
        if necro_bit and rec[3] != 0 and (skill_id in necro_skills or is_shared_prof):
            rec[3] |= necro_bit
        if barb_bit and rec[3] != 0 and (skill_id in barb_skills or is_shared_prof):
            rec[3] |= barb_bit
        if (rec[2], rec[3]) != before:
            changed += 1
    return changed


def patch_spells(dbc, spells_cfg):
    if dbc.fields != SPELL_FIELDS:
        raise SystemExit(f"Spell.dbc has {dbc.fields} fields, expected {SPELL_FIELDS}")
    new_rows = []
    for s in spells_cfg["spells"]:
        sid = int(s["id"])
        if sid < MIN_CUSTOM_SPELL_ID:
            raise SystemExit(f"Spell ID {sid} is below custom range {MIN_CUSTOM_SPELL_ID}")
        if dbc.find(sid) is not None:
            raise SystemExit(f"Spell ID {sid} already exists in Spell.dbc")
        src = dbc.find(int(s["clone_from"]))
        if src is None:
            raise SystemExit(f"Spell.dbc: clone_from {s['clone_from']} not found")
        rec = list(src)
        rec[0] = sid
        for field, key in ((F_NAME, "name"), (F_RANK, "rank"), (F_DESC, "description"), (F_TIP, "tooltip")):
            if key in s:
                rec[field] = dbc.add_string(s[key])
        if "power_type" in s:
            rec[F_POWER_TYPE] = int(s["power_type"]) & 0xFFFFFFFF
        if "power_cost" in s:
            rec[F_MANA_COST] = int(s["power_cost"]) & 0xFFFFFFFF
            if "power_cost_pct" not in s:
                rec[F_MANA_COST_PCT] = 0
        if "power_cost_pct" in s:
            rec[F_MANA_COST_PCT] = int(s["power_cost_pct"]) & 0xFFFFFFFF
            if "power_cost" not in s:
                rec[F_MANA_COST] = 0
        if s.get("clear_reagents"):
            for ridx in range(F_REAGENT_START, F_REAGENT_END):
                rec[ridx] = 0
        if s.get("clear_stances"):
            rec[F_STANCES_LO] = 0
            rec[F_STANCES_HI] = 0
        if s.get("clear_equipped_item"):
            rec[F_EQUIPPED_CLASS] = 0xFFFFFFFF
            rec[F_EQUIPPED_SUBCLASS] = 0
            rec[F_EQUIPPED_INV] = 0
        if s.get("clear_rune_cost"):
            rec[F_RUNE_COST_ID] = 0
        for eff in s.get("effects", []):
            i = int(eff["index"])
            if "base_points" in eff:
                rec[F_BASEPTS + i] = int(eff["base_points"]) & 0xFFFFFFFF
            if "die_sides" in eff:
                rec[F_DIESIDES + i] = int(eff["die_sides"]) & 0xFFFFFFFF
        dbc.records.append(rec)
        new_rows.append((rec, dbc))
    return new_rows


def spell_sql_for(new_rows):
    bt = chr(96)
    out = ["-- Generated by phase3-custom-race-class/scripts/build_race_class_patch.py"]
    for rec, dbc in new_rows:
        vals = [_fmt_spell_col(idx, v, dbc) for idx, v in enumerate(rec)]
        out.append(f"DELETE FROM {bt}spell_dbc{bt} WHERE {bt}ID{bt} = {rec[0]};")
        out.append(f"INSERT INTO {bt}spell_dbc{bt} VALUES ({', '.join(vals)});")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build Phase 3 custom race/class DBCs and Patch-Z.MPQ")
    ap.add_argument("--dbc-dir", required=True, help="Directory containing extracted 3.3.5a source DBCs")
    ap.add_argument(
        "--overlay-dbc-dir",
        default=None,
        help="Optional HD base DBC directory (e.g. Project Reforged patch-A/patch-C DBCs) layered over --dbc-dir before FamilyGuild patches",
    )
    ap.add_argument(
        "--worgoblin-dbc-dir",
        default=None,
        help="Optional mod-worgoblin DBFilesClient dir to wire full-armor Goblin (ID 9) & Worgen (ID 27) models",
    )
    ap.add_argument(
        "--worgoblin-assets-dir",
        default=None,
        help="Optional staged DBC-free Worgoblin assets dir used to strictly filter missing CharSections BLP textures",
    )
    ap.add_argument(
        "--whe-dbc-dir",
        default=None,
        help="Optional Medviten/WHE-32-bit exported DBC dir to wire full-armor Goblin (9), Worgen (27), Pandaren (14), Vulpera (17), Void Elf (18), and Kul Tiran (20) models",
    )
    ap.add_argument(
        "--whe-assets-dir",
        default=None,
        help="Optional staged WHE-common assets dir used to strictly filter missing CharSections BLP textures",
    )
    ap.add_argument(
        "--enable-retail-creatures",
        action="store_true",
        help="Wire Patch-R.MPQ retail HD creature displays for Murloc (26), Skeleton (15), Vrykul (16), and Lizardfolk (13)",
    )
    ap.add_argument(
        "--retail-creatures-config",
        default=None,
        help="Path to retail_creatures.json (defaults to <config-dir>/retail_creatures.json when --enable-retail-creatures is set)",
    )
    ap.add_argument("--config-dir", default=os.path.join(ROOT, "config"))
    ap.add_argument("--out", default=os.path.join(ROOT, "build"))
    ap.add_argument("--patch-name", default="Patch-Z.MPQ", help="Output MPQ filename inside --out (default Patch-Z.MPQ)")
    ap.add_argument("--output", default=None, help="Explicit output MPQ path (overrides --out/--patch-name)")
    ap.add_argument("--sql-out", default=os.path.join(ROOT, "build", "04_spell_dbc_phase3.sql"))
    ap.add_argument("--mpqcli", default=shutil.which("mpqcli") or os.path.join(ROOT, "tools", "mpqcli"))
    ap.add_argument("--no-mpq", action="store_true", help="Skip MPQ packing (stage files only)")
    ap.add_argument("--allow-partial", action="store_true", help="Skip missing source DBCs instead of failing (for testing partial DBC sets)")
    a = ap.parse_args(argv)

    with open(os.path.join(a.config_dir, "races.yaml")) as fh:
        races_cfg = yaml.safe_load(fh)
    with open(os.path.join(a.config_dir, "classes.yaml")) as fh:
        classes_cfg = yaml.safe_load(fh)
    with open(os.path.join(a.config_dir, "spells.yaml")) as fh:
        spells_cfg = yaml.safe_load(fh)

    worgoblin_enabled = bool(a.worgoblin_dbc_dir)
    whe_enabled = bool(a.whe_dbc_dir)
    asset_files = _index_asset_files(a.worgoblin_assets_dir) if a.worgoblin_assets_dir else None
    whe_asset_files = _index_asset_files(a.whe_assets_dir) if a.whe_assets_dir else None

    retail_creatures = None
    if a.enable_retail_creatures or a.retail_creatures_config:
        rc_path = a.retail_creatures_config or os.path.join(a.config_dir, "retail_creatures.json")
        with open(rc_path, encoding="utf-8") as fh:
            retail_creatures = json.load(fh)

    stage_dbc = os.path.join(a.out, "stage", "DBFilesClient")
    os.makedirs(stage_dbc, exist_ok=True)

    summary = {}
    worg_cs = None
    if worgoblin_enabled:
        wcs_path = os.path.join(a.worgoblin_dbc_dir, "CharSections.dbc")
        if os.path.exists(wcs_path):
            worg_cs = DBC.load(wcs_path, fmt=DBC_FORMATS["CharSections.dbc"][0])

    whe_cs = None
    if whe_enabled:
        whecs_path = os.path.join(a.whe_dbc_dir, "CharSections.dbc")
        if os.path.exists(whecs_path):
            whe_cs = DBC.load(whecs_path, fmt=DBC_FORMATS["CharSections.dbc"][0])

    def _run_char_sections(d):
        added, filtered = patch_char_sections(
            d, races_cfg,
            worgoblin_cs=worg_cs, asset_files=asset_files,
            whe_cs=whe_cs, whe_asset_files=whe_asset_files,
        )
        if filtered:
            return f"+{added} rows (filtered {filtered} missing-texture rows)"
        return f"+{added} rows/updates"

    handlers = [
        ("ChrRaces.dbc", lambda d: patch_chr_races(d, races_cfg, worgoblin_enabled=worgoblin_enabled, retail_creatures=retail_creatures, whe_enabled=whe_enabled)),
        ("ChrClasses.dbc", lambda d: patch_chr_classes(d, classes_cfg)),
        ("CharBaseInfo.dbc", lambda d: patch_char_base_info(d, races_cfg, classes_cfg)),
        ("CharStartOutfit.dbc", lambda d: patch_char_start_outfit(d, races_cfg, classes_cfg)),
        ("CharSections.dbc", _run_char_sections),
        ("SkillRaceClassInfo.dbc", lambda d: patch_skill_race_class_info(d, races_cfg, classes_cfg)),
        ("Spell.dbc", lambda d: patch_spells(d, spells_cfg)),
    ]

    spell_rows = []
    for fname, fn in handlers:
        src_path = _resolve_source_dbc(fname, a.dbc_dir, overlay_dbc_dir=a.overlay_dbc_dir)
        if src_path is None:
            if a.allow_partial:
                summary[fname] = "SKIPPED (not in --dbc-dir)"
                continue
            raise SystemExit(f"Missing required source DBC: {os.path.join(a.dbc_dir, fname)}")
        fmt, _ = DBC_FORMATS[fname]
        dbc = DBC.load(src_path, fmt=fmt)
        res = fn(dbc)
        dbc.save(os.path.join(stage_dbc, fname))
        if fname == "Spell.dbc":
            spell_rows = res
            summary[fname] = f"+{len(res)} spells"
        elif isinstance(res, list):
            summary[fname] = f"IDs {res}"
        elif isinstance(res, str):
            summary[fname] = res
        else:
            summary[fname] = f"+{res} rows/updates"

    # Extra model-pack DBCs (CreatureModelData, CreatureDisplayInfo, and WHE/Worgoblin customization tables)
    if worgoblin_enabled or whe_enabled or retail_creatures is not None:
        worg_cmd = None
        worg_cdi = None
        if worgoblin_enabled:
            p_cmd = os.path.join(a.worgoblin_dbc_dir, "CreatureModelData.dbc")
            p_cdi = os.path.join(a.worgoblin_dbc_dir, "CreatureDisplayInfo.dbc")
            if os.path.exists(p_cmd):
                worg_cmd = DBC.load(p_cmd, fmt=DBC_FORMATS["CreatureModelData.dbc"][0])
            if os.path.exists(p_cdi):
                worg_cdi = DBC.load(p_cdi, fmt=DBC_FORMATS["CreatureDisplayInfo.dbc"][0])

        whe_cmd = None
        whe_cdi = None
        if whe_enabled:
            p_cmd = os.path.join(a.whe_dbc_dir, "CreatureModelData.dbc")
            p_cdi = os.path.join(a.whe_dbc_dir, "CreatureDisplayInfo.dbc")
            if os.path.exists(p_cmd):
                whe_cmd = DBC.load(p_cmd, fmt=DBC_FORMATS["CreatureModelData.dbc"][0])
            if os.path.exists(p_cdi):
                whe_cdi = DBC.load(p_cdi, fmt=DBC_FORMATS["CreatureDisplayInfo.dbc"][0])

        fallback_dir = a.whe_dbc_dir or a.worgoblin_dbc_dir
        for fname, patch_fn in (
            ("CreatureModelData.dbc", lambda d: patch_creature_model_data(d, worgoblin_cmd=worg_cmd, retail_creatures=retail_creatures, whe_cmd=whe_cmd)),
            ("CreatureDisplayInfo.dbc", lambda d: patch_creature_display_info(d, worgoblin_cdi=worg_cdi, retail_creatures=retail_creatures, whe_cdi=whe_cdi)),
        ):
            src_path = _resolve_source_dbc(fname, a.dbc_dir, overlay_dbc_dir=a.overlay_dbc_dir, fallback_dbc_dir=fallback_dir)
            if src_path is None:
                if a.allow_partial:
                    summary[fname] = "SKIPPED (not found)"
                    continue
                raise SystemExit(f"Missing required model-pack DBC: {fname}")
            dbc = DBC.load(src_path, fmt=DBC_FORMATS[fname][0])
            cnt = patch_fn(dbc)
            dbc.save(os.path.join(stage_dbc, fname))
            summary[fname] = f"+{cnt} model/display updates"

    if whe_enabled or worgoblin_enabled:
        barber_str_cols = tuple(range(2, 18)) + tuple(range(19, 35))
        custom_tables = [
            ("CharHairGeosets.dbc", 1, 0, ()),
            ("CharHairTextures.dbc", 1, 0, ()),
            ("CharacterFacialHairStyles.dbc", 0, None, ()),
            ("BarberShopStyle.dbc", 37, 0, barber_str_cols),
        ]
        for fname, race_col, id_col, str_cols in custom_tables:
            src_dir = a.whe_dbc_dir if whe_enabled else a.worgoblin_dbc_dir
            race_map = WHE_RACE_MAP if whe_enabled else WORGOBLIN_RACE_MAP
            label = "WHE 6-race rows (Goblin/Worgen/Pandaren/Vulpera/VoidElf/KulTiran)" if whe_enabled else "Goblin/Worgen rows (Worgen 12->27)"
            wpath = os.path.join(src_dir, fname)
            if not os.path.exists(wpath):
                summary[fname] = f"SKIPPED (not in {src_dir})"
                continue
            src_path = _resolve_source_dbc(fname, a.dbc_dir, overlay_dbc_dir=a.overlay_dbc_dir, fallback_dbc_dir=src_dir)
            fmt = DBC_FORMATS[fname][0]
            dbc = DBC.load(src_path, fmt=fmt)
            wdbc = DBC.load(wpath, fmt=fmt)
            cnt = patch_remapped_race_table(dbc, wdbc, race_map, race_col=race_col, id_col=id_col, string_cols=str_cols)
            dbc.save(os.path.join(stage_dbc, fname))
            summary[fname] = f"+{cnt} {label}"

    os.makedirs(os.path.dirname(os.path.abspath(a.sql_out)), exist_ok=True)
    with open(a.sql_out, "w", encoding="utf-8") as fh:
        fh.write(spell_sql_for(spell_rows))

    ui_src = os.path.join(ROOT, "client-ui", "Interface")
    ui_dst = os.path.join(a.out, "stage", "Interface")
    if os.path.isdir(ui_src):
        if os.path.exists(ui_dst):
            shutil.rmtree(ui_dst)
        shutil.copytree(ui_src, ui_dst)

    mpq_path = a.output or os.path.join(a.out, a.patch_name)
    if not a.no_mpq:
        os.makedirs(os.path.dirname(os.path.abspath(mpq_path)), exist_ok=True)
        if os.path.exists(mpq_path):
            os.remove(mpq_path)
        subprocess.run(
            [a.mpqcli, "create", "-g", "wow-wotlk", mpq_path, os.path.join(a.out, "stage")],
            check=True,
        )

    print("Phase 3 build complete:")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print(f"  spell_dbc SQL: {a.sql_out}")
    print(f"  staged dir:    {os.path.join(a.out, 'stage')}")
    if not a.no_mpq:
        print(f"  output MPQ:    {mpq_path}")


if __name__ == "__main__":
    sys.exit(main())
