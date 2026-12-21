#!/usr/bin/env python3
"""Build Phase 3 client/server DBCs, UI staging, Patch-B.MPQ, and spell_dbc SQL.

Reads local extracted WotLK 3.3.5a (build 12340) DBCs from --dbc-dir (never modifies
them and never commits them), applies config/{races,classes,spells}.yaml, writes
patched DBCs into <out>/stage/DBFilesClient/, copies client-ui/Interface/, emits
spell_dbc SQL, and optionally packs <out>/Patch-B.MPQ via mpqcli.
"""
import argparse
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


def patch_chr_races(dbc, races_cfg):
    added = []
    for race in races_cfg["races"]:
        rid = int(race["id"])
        src = dbc.find(int(race["clone_from_race"]))
        if src is None:
            # Synthetic test DBCs may only include stock playable races (1..8, 10, 11)
            src = dbc.find(10 if int(race["alliance"]) == 1 else 1)
        if src is None:
            raise SystemExit(f"ChrRaces.dbc: clone_from_race {race['clone_from_race']} not found")
        rec = list(src)
        rec[0] = rid
        rec[1] = int(race["flags"])
        rec[2] = int(race["faction_id"])
        rec[4] = int(race["male_display_id"])
        rec[5] = int(race["female_display_id"])
        rec[6] = dbc.add_string(race["client_prefix"])
        rec[7] = int(race["base_language"])
        rec[11] = dbc.add_string(race["client_file_string"])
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
ALL_PLAYABLE_RACES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 19, 22, 23, 24, 25, 26, 27]
ALL_PLAYABLE_CLASSES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]
STOCK_PLAYABLE_RACE_MASK = sum(1 << (r - 1) for r in STOCK_PLAYABLE_RACES)  # 1791
ALL_PLAYABLE_RACE_MASK = sum(1 << (r - 1) for r in ALL_PLAYABLE_RACES)      # 132440063 (0x07E4DFFF)

# Racial / language / racial-mount skills stay race-locked on purpose.
RACE_LOCKED_SKILLS = {
    98, 109, 111, 113, 115, 137, 313, 315, 673, 759,          # languages
    101, 124, 125, 126, 220, 733, 753, 754, 756, 760,         # racials
    148, 149, 150, 152, 533, 553, 554, 713,                   # racial mounts
    493,                                                      # Night Elf racial skill line
}


def patch_char_base_info(dbc, races_cfg, classes_cfg):
    """Any race can be any class: every (race, class) pair of the 11 x 11 grid."""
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
    """Give every (race, class, gender) a starting outfit.

    Template choice, in order:
      1. the same race with the template class (Runecaster -> Mage, since Runecaster is a cloth caster)
      2. Duskborn -> Blood Elf of that class (Duskborn uses the Blood Elf look)
      3. any race of that class, same gender
      4. same race Mage, then same race Warrior, then any Mage / Warrior
    """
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


def patch_char_sections(dbc, races_cfg):
    added = 0
    for race in races_cfg["races"]:
        rid = int(race["id"])
        src_rid = int(race["clone_from_race"])
        mode = race.get("char_sections_mode", "clone")

        if mode == "keep_playable":
            own_rows = [r for r in dbc.records if r[1] == rid]
            if own_rows:
                # Keep native 3.3.5a textures (Goblin, Naga/Lizardfolk, Skeleton, Vrykul, Taunka)
                # and clear NPC-only bit (0x8) while setting playable bit (0x1).
                for r in own_rows:
                    r[7] = (r[7] & ~0x8) | 0x1
                    added += 1
                continue
            # Fallback for synthetic test DBCs without stock NPC race rows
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
                # Unlock built-in NPC skin variants (e.g. Darkfallen / Frostborn) for character creation
                rec[7] = (rec[7] & ~0x8) | 0x1
            elif mode == "clone_unlock_dk" and (rec[7] & 0x4):
                # Unlock dark/ashen DK skins for all classes on Dark Elf
                rec[7] = (rec[7] & ~0x4) | 0x1
            dbc.records.append(rec)
            next_id += 1
            added += 1
    return added


def patch_skill_race_class_info(dbc, races_cfg, classes_cfg):
    """Open class, weapon, armor and profession skills to all 11 races and custom classes.

    - RaceMask: for every row that is not a racial/language/racial-mount skill and that
      allows at least one stock playable race, add all 11 playable race bits (incl. Duskborn 2048).
    - ClassMask:
      - Runecaster (ID 10, bit 512): rows that include Mage (bit 128), except Mage talent trees
        (Arcane 237, Fire 8, Frost 6).
      - Bard (ID 12, bit 2048): Bard weapon/armor/riding/defense skills (Cloth 415, Leather 414,
        Swords 43, Daggers 173, Maces 54, Bows 45, Crossbows 226, Wands 228, Staves 136,
        Defense 95, Unarmed 162, Riding 762) plus shared profession/secondary skills (rows allowing both
        Warrior and Mage).
    Returns the number of rows changed.
    """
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
    out = ["-- Generated by phase3-custom-race-class/scripts/build_race_class_patch.py"]
    for rec, dbc in new_rows:
        vals = [_fmt_spell_col(idx, v, dbc) for idx, v in enumerate(rec)]
        out.append(f"DELETE FROM `spell_dbc` WHERE `ID` = {rec[0]};")
        out.append(f"INSERT INTO `spell_dbc` VALUES ({', '.join(vals)});")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build Phase 3 custom race/class DBCs and Patch-B.MPQ")
    ap.add_argument("--dbc-dir", required=True, help="Directory containing extracted 3.3.5a source DBCs")
    ap.add_argument("--config-dir", default=os.path.join(ROOT, "config"))
    ap.add_argument("--out", default=os.path.join(ROOT, "build"))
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

    stage_dbc = os.path.join(a.out, "stage", "DBFilesClient")
    os.makedirs(stage_dbc, exist_ok=True)

    summary = {}
    handlers = [
        ("ChrRaces.dbc", lambda d: patch_chr_races(d, races_cfg)),
        ("ChrClasses.dbc", lambda d: patch_chr_classes(d, classes_cfg)),
        ("CharBaseInfo.dbc", lambda d: patch_char_base_info(d, races_cfg, classes_cfg)),
        ("CharStartOutfit.dbc", lambda d: patch_char_start_outfit(d, races_cfg, classes_cfg)),
        ("CharSections.dbc", lambda d: patch_char_sections(d, races_cfg)),
        ("SkillRaceClassInfo.dbc", lambda d: patch_skill_race_class_info(d, races_cfg, classes_cfg)),
        ("Spell.dbc", lambda d: patch_spells(d, spells_cfg)),
    ]

    spell_rows = []
    for fname, fn in handlers:
        src_path = os.path.join(a.dbc_dir, fname)
        if not os.path.exists(src_path):
            if a.allow_partial:
                summary[fname] = "SKIPPED (not in --dbc-dir)"
                continue
            raise SystemExit(f"Missing required source DBC: {src_path}")
        fmt, _ = DBC_FORMATS[fname]
        dbc = DBC.load(src_path, fmt=fmt)
        res = fn(dbc)
        dbc.save(os.path.join(stage_dbc, fname))
        if fname == "Spell.dbc":
            spell_rows = res
            summary[fname] = f"+{len(res)} spells"
        elif isinstance(res, list):
            summary[fname] = f"IDs {res}"
        else:
            summary[fname] = f"+{res} rows/updates"

    os.makedirs(os.path.dirname(os.path.abspath(a.sql_out)), exist_ok=True)
    with open(a.sql_out, "w", encoding="utf-8") as fh:
        fh.write(spell_sql_for(spell_rows))

    ui_src = os.path.join(ROOT, "client-ui", "Interface")
    ui_dst = os.path.join(a.out, "stage", "Interface")
    if os.path.isdir(ui_src):
        if os.path.exists(ui_dst):
            shutil.rmtree(ui_dst)
        shutil.copytree(ui_src, ui_dst)

    if not a.no_mpq:
        mpq_path = os.path.join(a.out, "Patch-B.MPQ")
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


if __name__ == "__main__":
    sys.exit(main())
