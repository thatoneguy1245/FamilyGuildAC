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


def patch_char_base_info(dbc, races_cfg, classes_cfg):
    existing = {(r[0], r[1]) for r in dbc.records}
    added = 0
    for race in races_cfg["races"]:
        rid = int(race["id"])
        for cid in race["playable_classes"]:
            pair = (rid, int(cid))
            if pair not in existing:
                dbc.records.append([pair[0], pair[1]])
                existing.add(pair)
                added += 1
    for cls in classes_cfg["classes"]:
        cid = int(cls["id"])
        for rid in cls["playable_races"]:
            pair = (int(rid), cid)
            if pair not in existing:
                dbc.records.append([pair[0], pair[1]])
                existing.add(pair)
                added += 1
    return added


def patch_char_start_outfit(dbc, races_cfg, classes_cfg):
    race = races_cfg["races"][0]
    cls = classes_cfg["classes"][0]
    race_id = int(race["id"])
    clone_race = int(race["clone_from_race"])
    class_id = int(cls["id"])
    clone_class = int(cls["clone_from_class"])

    existing = {(r[1], r[2], r[3]) for r in dbc.records}
    next_id = dbc.max_id(0) + 1
    added = 0

    def find_template(r_id, c_id, gender):
        for r in dbc.records:
            if r[1] == r_id and r[2] == c_id and r[3] == gender:
                return r
        for r in dbc.records:
            if r[2] == c_id and r[3] == gender:
                return r
        return None

    targets = []
    for cid in race["playable_classes"]:
        for gender in (0, 1):
            targets.append((race_id, int(cid), gender, clone_race, clone_class if int(cid) == class_id else int(cid)))
    for rid in cls["playable_races"]:
        rid = int(rid)
        if rid == race_id:
            continue
        for gender in (0, 1):
            targets.append((rid, class_id, gender, rid, clone_class))

    for (rid, cid, gender, src_r, src_c) in targets:
        if (rid, cid, gender) in existing:
            continue
        tpl = find_template(src_r, src_c, gender)
        if tpl is None:
            continue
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
        # Real 3.3.5a CharSections.dbc already contains NPC rows for Race 12 (Fel Orc);
        # replace them cleanly with clones of clone_from_race (Blood Elf) so character
        # creation textures and hairstyles match Duskborn.
        dbc.records = [r for r in dbc.records if r[1] != rid]
        next_id = dbc.max_id(0) + 1
        src_rows = [r for r in dbc.records if r[1] == src_rid]
        for sr in src_rows:
            rec = list(sr)
            rec[0] = next_id
            rec[1] = rid
            dbc.records.append(rec)
            next_id += 1
            added += 1
    return added


def patch_skill_race_class_info(dbc, races_cfg, classes_cfg):
    race_bit = 1 << (int(races_cfg["races"][0]["id"]) - 1)
    class_bit = 1 << (int(classes_cfg["classes"][0]["id"]) - 1)
    updated = 0
    for rec in dbc.records:
        skill_id = rec[1]
        if skill_id in STARTER_CLASS_SKILLS and rec[3] != 0:
            if not (rec[3] & class_bit):
                rec[3] |= class_bit
                updated += 1
        if skill_id in STARTER_RACE_SKILLS and rec[2] != 0:
            if not (rec[2] & race_bit):
                rec[2] |= race_bit
                updated += 1
    return updated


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
