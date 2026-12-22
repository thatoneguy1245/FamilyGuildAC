#!/usr/bin/env python3
"""Generate AzerothCore 3.3.5a server SQL files for Phase 3.

Supports all 22 playable races (10 stock + Duskborn + 11 Overlord/D&D races)
x all 15 playable classes (10 stock + Runecaster + Bard + Monk + Necromancer + Barbarian)
= 330 combinations.

Produces:
  - sql/01_playercreateinfo_duskborn_runecaster.sql  (all 26 races x 15 classes = 390 combos)
  - sql/02_player_stats_modern.sql   (player_race_stats + player_class_stats, levels 1..100 Overlord curve)
  - sql/03_player_stats_legacy.sql   (player_levelstats + player_classlevelstats)
  - sql/99_rollback_phase3.sql
"""
import argparse
import math
import os
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

OVERLORD_RATES = {
    "BaseHP":   0.150,
    "BaseMana": 0.120,
    "Stats":    0.080,
}
STAT_LIMITS = {
    "BaseHP": 4294967295,
    "BaseMana": 4294967295,
    "Stats": 65535,
}


def rint(v):
    return int(math.floor(v + 0.5))


STOCK_RACE_MODS = {
    1:  (0,  0,  0,  0,  0),
    2:  (3,  -3, 1,  -3, 2),
    3:  (5,  -4, 1,  -1, -1),
    4:  (-4, 4,  0,  0,  0),
    6:  (5,  -4, 1,  -4, 2),
    8:  (1,  2,  0,  -4, 1),
    5:  (-1, -2, 0,  -2, 5),
    7:  (-5, 2,  0,  3,  0),
    10: (-3, 2,  0,  3,  -2),
    11: (1,  -3, 0,  0,  2),
}

STOCK_CLASS_CURVES = {
    1:  ((45, 0,   23, 20, 22, 20, 20), (8121, 0,    174, 113, 160, 36,  59)),
    2:  ((42, 80,  22, 20, 22, 20, 21), (7800, 2800, 150, 100, 150, 60,  80)),
    3:  ((42, 80,  20, 23, 21, 20, 21), (7700, 2900, 80,  180, 130, 60,  80)),
    6:  ((60, 100, 24, 20, 22, 20, 20), (8500, 3200, 170, 110, 160, 40,  60)),
    7:  ((40, 110, 21, 20, 21, 21, 22), (7300, 3400, 70,  60,  110, 140, 150)),
    11: ((40, 100, 20, 20, 20, 22, 22), (7400, 3300, 70,  70,  110, 150, 150)),
    4:  ((45, 0,   21, 23, 21, 20, 20), (7604, 0,    113, 189, 105, 43,  67)),
    5:  ((32, 130, 20, 20, 20, 22, 23), (6960, 3863, 43,  51,  67,  174, 181)),
    8:  ((32, 100, 20, 20, 20, 23, 22), (6963, 3268, 36,  43,  59,  181, 174)),
    9:  ((38, 110, 20, 20, 21, 22, 22), (7164, 3856, 51,  67,  89,  159, 166)),
}


def interp_stat(v1, v80, level, power=1.35):
    if level <= 1:
        return int(v1)
    if level >= 80:
        return int(v80)
    t = (level - 1) / 79.0
    return int(round(v1 + (v80 - v1) * (t ** power)))


def interp_hp(v1, v80, level):
    if level <= 1:
        return int(v1)
    if level >= 80:
        return int(v80)
    v60 = v1 + (v80 - v1) * 0.20
    if level <= 60:
        t = (level - 1) / 59.0
        return int(round(v1 + (v60 - v1) * (t ** 1.45)))
    t = (level - 60) / 20.0
    return int(round(v60 + (v80 - v60) * (t ** 1.65)))


STOCK_PLAYABLE_RACES = [1, 2, 3, 4, 5, 6, 7, 8, 10, 11]
ALL_PLAYABLE_RACES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27]
ALL_PLAYABLE_CLASSES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]
ALL_PLAYABLE_RACE_MASK = sum(1 << (r - 1) for r in ALL_PLAYABLE_RACES)  # 133169151 (0x07EFFDFF)

STOCK_COMBOS = {
    1: [1, 2, 4, 5, 6, 8, 9],
    2: [1, 3, 4, 6, 7, 9],
    3: [1, 2, 3, 4, 5, 6],
    4: [1, 3, 4, 5, 6, 11],
    5: [1, 4, 5, 6, 8, 9],
    6: [1, 3, 6, 7, 11],
    7: [1, 4, 6, 8, 9],
    8: [1, 3, 4, 5, 6, 7, 8],
    10: [2, 3, 4, 5, 6, 8, 9],
    11: [1, 2, 3, 5, 6, 7, 8],
}

DK_STARTS = {
    1:  (2355.84, -5664.77, 426.028, 3.65997),
    2:  (2358.44, -5666.9,  426.023, 3.65997),
    3:  (2358.44, -5666.9,  426.023, 3.65997),
    4:  (2356.21, -5662.21, 426.026, 3.65997),
    5:  (2356.21, -5662.21, 426.026, 3.65997),
    6:  (2358.17, -5663.21, 426.027, 3.65997),
    7:  (2355.05, -5661.7,  426.026, 3.65997),
    8:  (2355.05, -5661.7,  426.026, 3.65997),
    9:  (2358.44, -5666.9,  426.023, 3.65997),
    10: (2355.84, -5664.77, 426.028, 3.65997),
    11: (2358.17, -5663.21, 426.027, 3.65997),
    12: (2355.84, -5664.77, 426.028, 3.65997),
    13: (2358.17, -5663.21, 426.027, 3.65997),
    15: (2356.21, -5662.21, 426.026, 3.65997),
    16: (2355.84, -5664.77, 426.028, 3.65997),
    19: (2358.17, -5663.21, 426.027, 3.65997),
    22: (2355.84, -5664.77, 426.028, 3.65997),
    23: (2358.17, -5663.21, 426.027, 3.65997),
    24: (2356.21, -5662.21, 426.026, 3.65997),
    25: (2358.44, -5666.9,  426.023, 3.65997),
    26: (2355.05, -5661.7,  426.026, 3.65997),
    14: (2355.84, -5664.77, 426.028, 3.65997),
    17: (2358.44, -5666.9,  426.023, 3.65997),
    18: (2355.84, -5664.77, 426.028, 3.65997),
    20: (2355.84, -5664.77, 426.028, 3.65997),
    27: (2355.84, -5664.77, 426.028, 3.65997),
}

RACIAL_ACTION_SPELLS = [
    59752, 20572, 20594, 2481, 58984, 20577, 20549, 26297, 28730, 25046,
    28880, 59542, 59543, 59544, 59545, 59547, 59548, 50613, 20589,
]

RACE_LIMITED_CLASS_SKILLS = [
    (4, 46, 36),
    (4, 45, 650),
    (4, 226, 1024),
    (1293, 173, 735),
    (3, 160, 1061),
]


def newly_unlocked_stock_combos(custom_race_ids, custom_class_ids):
    out = []
    for rid in ALL_PLAYABLE_RACES:
        if rid in custom_race_ids:
            continue
        for cid in ALL_PLAYABLE_CLASSES:
            if cid in custom_class_ids:
                continue
            if cid not in STOCK_COMBOS.get(rid, []):
                out.append((rid, cid))
    return out


def build_playercreateinfo_sql(races_cfg, classes_cfg):
    custom_races = races_cfg["races"]
    custom_classes = classes_cfg["classes"]
    custom_race_ids = [int(r["id"]) for r in custom_races]
    custom_race_set = set(custom_race_ids)
    custom_race_by_id = {int(r["id"]): r for r in custom_races}
    custom_class_ids = [int(c["id"]) for c in custom_classes]
    custom_class_set = set(custom_class_ids)
    race_masks = [1 << (rid - 1) for rid in custom_race_ids]
    class_masks = [1 << (cid - 1) for cid in custom_class_ids]
    race_id_in = ", ".join(str(rid) for rid in custom_race_ids)
    race_mask_in = ", ".join(str(rm) for rm in race_masks)
    class_id_in = ", ".join(str(cid) for cid in custom_class_ids)
    class_mask_in = ", ".join(str(cm) for cm in class_masks)
    sp = custom_races[0]["start_point"]
    mulgore = f"{sp['map']}, {sp['zone']}, {sp['position_x']}, {sp['position_y']}, {sp['position_z']}, {sp['orientation']}"

    extra = newly_unlocked_stock_combos(custom_race_set, custom_class_set)
    lines = [
        "-- Family Guild Phase 3: 12 Custom/Unlocked Races (Duskborn + 11 Overlord & D&D Races)",
        "-- + 5 Custom Classes (Runecaster 10, Bard 12, Monk 13, Necromancer 14, Barbarian 15)",
        f"-- + ANY RACE CAN BE ANY CLASS ({len(ALL_PLAYABLE_RACES)} races x {len(ALL_PLAYABLE_CLASSES)} classes = {len(ALL_PLAYABLE_RACES) * len(ALL_PLAYABLE_CLASSES)} combinations).",
        "-- Generated by phase3-custom-race-class/scripts/generate_sql.py",
        "-- Non-DK characters start at Family Guild's shared Mulgore start; Death Knights keep the stock Acherus start.",
        "",
        "-- 1. playercreateinfo (spawn point for every race/class combination)",
        f"DELETE FROM `playercreateinfo` WHERE `race` IN ({race_id_in}) OR `class` IN ({class_id_in});",
        "DELETE FROM `playercreateinfo` WHERE (`race`, `class`) IN (" + ", ".join(f"({r}, {c})" for r, c in extra) + ");",
        "INSERT INTO `playercreateinfo` (`race`, `class`, `map`, `zone`, `position_x`, `position_y`, `position_z`, `orientation`) VALUES",
    ]
    rows = []
    for rid in ALL_PLAYABLE_RACES:
        for cid in ALL_PLAYABLE_CLASSES:
            if rid not in custom_race_set and cid not in custom_class_set and cid in STOCK_COMBOS.get(rid, []):
                continue
            if cid == 6:
                x, y, z, o = DK_STARTS[rid]
                rows.append(f"({rid}, {cid}, 609, 4298, {x}, {y}, {z}, {o})")
            else:
                rows.append(f"({rid}, {cid}, {mulgore})")
    for i, r in enumerate(rows):
        lines.append(r + (";" if i == len(rows) - 1 else ","))

    lines += [
        "",
        "-- 2. playercreateinfo_spell_custom (All 12 custom race racials + custom class starter spells)",
        f"DELETE FROM `playercreateinfo_spell_custom` WHERE `racemask` IN ({race_mask_in}) OR `classmask` IN ({class_mask_in});",
        "INSERT INTO `playercreateinfo_spell_custom` (`racemask`, `classmask`, `Spell`, `Note`) VALUES",
    ]
    spell_rows = []
    for race in custom_races:
        rid = int(race["id"])
        rm = 1 << (rid - 1)
        rname = race["name"].replace("'", "''")
        for sid in race["racial_spells"]:
            spell_rows.append((rm, 0, int(sid), f"{rname} racial spell {sid}"))
    for cls in custom_classes:
        cm = 1 << (int(cls["id"]) - 1)
        for s in cls["starter_spells"]:
            spell_rows.append((0, cm, int(s["id"]), s["note"].replace("'", "''")))
    for i, (rm, cm, sid, note) in enumerate(spell_rows):
        sep = ";" if i == len(spell_rows) - 1 else ","
        lines.append(f"({rm}, {cm}, {sid}, '{note}'){sep}")

    lines += [
        "",
        "-- 3. playercreateinfo_item (Custom class starter gear & consumables, all 26 races)",
        f"DELETE FROM `playercreateinfo_item` WHERE `class` IN ({class_id_in});",
        "INSERT INTO `playercreateinfo_item` (`race`, `class`, `itemid`, `amount`, `Note`) VALUES",
    ]
    item_rows = []
    for cls in custom_classes:
        cid = int(cls["id"])
        for rid in ALL_PLAYABLE_RACES:
            for it in cls["starter_items"]:
                item_rows.append((rid, cid, int(it["itemid"]), int(it["amount"]), it["note"].replace("'", "''")))
    for i, (rid, cid, iid, amt, note) in enumerate(item_rows):
        sep = ";" if i == len(item_rows) - 1 else ","
        lines.append(f"({rid}, {cid}, {iid}, {amt}, '{note}'){sep}")

    lines += [
        "",
        "-- 4a. playercreateinfo_action (Custom class starter action bars, all 26 races)",
        f"DELETE FROM `playercreateinfo_action` WHERE `class` IN ({class_id_in});",
        "INSERT INTO `playercreateinfo_action` (`race`, `class`, `button`, `action`, `type`) VALUES",
    ]
    active_racial_by_race = {
        int(r["id"]): int(r["racial_spells"][1])
        for r in custom_races
        if len(r.get("racial_spells", [])) >= 2
    }
    act_rows = []
    for cls in custom_classes:
        cid = int(cls["id"])
        for rid in ALL_PLAYABLE_RACES:
            used_buttons = set()
            for a in cls["starter_actions"]:
                act_id = int(a["action"])
                btn = int(a["button"])
                if act_id == 90102 and rid != 12:
                    continue
                act_rows.append((rid, cid, btn, act_id, int(a["type"])))
                used_buttons.add(btn)
            if rid in active_racial_by_race and rid != 12:
                btn = 11 if 11 not in used_buttons else max(used_buttons) + 1
                act_rows.append((rid, cid, btn, active_racial_by_race[rid], 0))
    for i, (rid, cid, btn, act, typ) in enumerate(act_rows):
        sep = ";" if i == len(act_rows) - 1 else ","
        lines.append(f"({rid}, {cid}, {btn}, {act}, {typ}){sep}")

    lines += [
        "",
        "-- 4b. Action bars for newly unlocked stock race/class pairs and custom-race stock classes:",
        "--     copy the bar of a stock race that already has that class, stripping stock racials.",
        f"DELETE FROM `playercreateinfo_action` WHERE `race` IN ({race_id_in}) AND `class` NOT IN ({class_id_in});",
        "DELETE FROM `playercreateinfo_action` WHERE (`race`, `class`) IN (" + ", ".join(f"({r}, {c})" for r, c in extra) + ");",
    ]
    racial_list = ", ".join(str(x) for x in RACIAL_ACTION_SPELLS)
    targets = list(extra) + [
        (rid, c)
        for rid in custom_race_ids
        for c in ALL_PLAYABLE_CLASSES
        if c not in custom_class_set
    ]
    for rid, cid in targets:
        if rid in custom_race_by_id:
            pref = int(custom_race_by_id[rid]["clone_from_race"])
            donors = ([pref] if pref in STOCK_PLAYABLE_RACES else []) + [
                d for d in STOCK_PLAYABLE_RACES if d != pref
            ]
        else:
            donors = list(STOCK_PLAYABLE_RACES)
        donor = next(d for d in donors if cid in STOCK_COMBOS.get(d, []))
        lines.append(
            f"INSERT INTO `playercreateinfo_action` (`race`, `class`, `button`, `action`, `type`) "
            f"SELECT {rid}, {cid}, `button`, `action`, `type` FROM `playercreateinfo_action` "
            f"WHERE `race` = {donor} AND `class` = {cid} AND NOT (`type` = 0 AND `action` IN ({racial_list}));"
        )
    lines.append("-- Active racial on every custom race's stock-class action bars (button 11 if free)")
    for rid, active_spell in active_racial_by_race.items():
        lines.append(
            f"INSERT INTO `playercreateinfo_action` (`race`, `class`, `button`, `action`, `type`) "
            f"SELECT {rid}, c.class, 11, {active_spell}, 0 FROM (SELECT DISTINCT `class` FROM `playercreateinfo` WHERE `race` = {rid} AND `class` NOT IN ({class_id_in})) c "
            f"WHERE NOT EXISTS (SELECT 1 FROM `playercreateinfo_action` a WHERE a.`race` = {rid} AND a.`class` = c.class AND a.`button` = 11);"
        )

    lines += [
        "",
        "-- 5. playercreateinfo_skills (All 12 custom race languages + custom class proficiencies)",
        f"DELETE FROM `playercreateinfo_skills` WHERE `raceMask` IN ({race_mask_in}) OR `classMask` IN ({class_mask_in});",
        "INSERT INTO `playercreateinfo_skills` (`raceMask`, `classMask`, `skill`, `rank`, `comment`) VALUES",
    ]
    sk_rows = []
    for race in custom_races:
        rm = 1 << (int(race["id"]) - 1)
        for sk in race["skills"]:
            sk_rows.append((rm, 0, int(sk["skill"]), int(sk["rank"]), sk["comment"].replace("'", "''")))
    for cls in custom_classes:
        cm = 1 << (int(cls["id"]) - 1)
        for sk in cls["starter_skills"]:
            sk_rows.append((0, cm, int(sk["skill"]), int(sk["rank"]), sk["comment"].replace("'", "''")))
    for i, (rm, cm, sid, rnk, cmt) in enumerate(sk_rows):
        sep = ";" if i == len(sk_rows) - 1 else ","
        lines.append(f"({rm}, {cm}, {sid}, {rnk}, '{cmt}'){sep}")

    lines += [
        "",
        "-- 6. Let every race start with the class weapon skills that used to be race-limited.",
        "--    Original masks are saved in fg_phase3_skill_backup so rollback can restore them.",
        "CREATE TABLE IF NOT EXISTS `fg_phase3_skill_backup` (`raceMask` int unsigned NOT NULL, `classMask` int unsigned NOT NULL, `skill` smallint unsigned NOT NULL, PRIMARY KEY (`classMask`, `skill`));",
    ]
    for cm, sk, rm in RACE_LIMITED_CLASS_SKILLS:
        lines.append(
            f"INSERT IGNORE INTO `fg_phase3_skill_backup` (`raceMask`, `classMask`, `skill`) "
            f"SELECT `raceMask`, `classMask`, `skill` FROM `playercreateinfo_skills` WHERE `classMask` = {cm} AND `skill` = {sk} AND `raceMask` <> 0;"
        )
        lines.append(
            f"UPDATE `playercreateinfo_skills` SET `raceMask` = `raceMask` | {ALL_PLAYABLE_RACE_MASK} WHERE `classMask` = {cm} AND `skill` = {sk} AND `raceMask` <> 0;"
        )
    lines.append("")
    return "\n".join(lines)


def build_modern_stats_sql(races_cfg, classes_cfg):
    custom_races = races_cfg["races"]
    custom_classes = classes_cfg["classes"]
    race_id_in = ", ".join(str(int(r["id"])) for r in custom_races)
    class_id_in = ", ".join(str(int(c["id"])) for c in custom_classes)

    lines = [
        "-- Family Guild Phase 3: Modern AzerothCore Stats Tables",
        "-- Applies to AzerothCore builds using player_race_stats + player_class_stats.",
        "-- Levels 1..100 use the Family Guild Overlord smooth exponential curve:",
        "--   BaseHP +15.0%/lvl, BaseMana +12.0%/lvl, Primary Stats +8.0%/lvl (matches PR #13).",
        "",
        f"DELETE FROM `player_race_stats` WHERE `Race` IN ({race_id_in});",
        "INSERT INTO `player_race_stats` (`Race`, `Strength`, `Agility`, `Stamina`, `Intellect`, `Spirit`) VALUES",
    ]
    race_stat_rows = []
    for race in custom_races:
        rid = int(race["id"])
        rm = race["stat_modifiers"]
        race_stat_rows.append(
            f"({rid}, {rm['strength']}, {rm['agility']}, {rm['stamina']}, {rm['intellect']}, {rm['spirit']})"
        )
    for i, r in enumerate(race_stat_rows):
        lines.append(r + (";" if i == len(race_stat_rows) - 1 else ","))

    lines += [
        "",
        f"DELETE FROM `player_class_stats` WHERE `Class` IN ({class_id_in});",
        "INSERT INTO `player_class_stats` (`Class`, `Level`, `BaseHP`, `BaseMana`, `Strength`, `Agility`, `Stamina`, `Intellect`, `Spirit`) VALUES",
    ]
    rows = []
    for cls in custom_classes:
        cid = int(cls["id"])
        l1 = cls["stats_curve"]["level_1"]
        for lvl in range(1, 101):
            k = lvl - 1
            hp = rint(l1["base_hp"] * ((1.0 + OVERLORD_RATES["BaseHP"]) ** k))
            mana = 0 if l1["base_mana"] == 0 else rint(l1["base_mana"] * ((1.0 + OVERLORD_RATES["BaseMana"]) ** k))
            s = rint(l1["strength"] * ((1.0 + OVERLORD_RATES["Stats"]) ** k))
            a = rint(l1["agility"] * ((1.0 + OVERLORD_RATES["Stats"]) ** k))
            st = rint(l1["stamina"] * ((1.0 + OVERLORD_RATES["Stats"]) ** k))
            it = rint(l1["intellect"] * ((1.0 + OVERLORD_RATES["Stats"]) ** k))
            sp = rint(l1["spirit"] * ((1.0 + OVERLORD_RATES["Stats"]) ** k))
            assert hp <= STAT_LIMITS["BaseHP"], f"Class {cid} lvl {lvl} BaseHP overflow: {hp}"
            assert mana <= STAT_LIMITS["BaseMana"], f"Class {cid} lvl {lvl} BaseMana overflow: {mana}"
            for stat_name, val in (("Str", s), ("Agi", a), ("Sta", st), ("Int", it), ("Spi", sp)):
                assert val <= STAT_LIMITS["Stats"], f"Class {cid} lvl {lvl} {stat_name} overflow: {val}"
            rows.append(f"({cid}, {lvl}, {hp}, {mana}, {s}, {a}, {st}, {it}, {sp})")

    for i, r in enumerate(rows):
        sep = ";" if i == len(rows) - 1 else ","
        lines.append(r + sep)

    lines.append("")
    return "\n".join(lines)


def build_legacy_stats_sql(races_cfg, classes_cfg):
    custom_races = races_cfg["races"]
    custom_classes = classes_cfg["classes"]
    custom_race_ids = [int(r["id"]) for r in custom_races]
    custom_class_ids = [int(c["id"]) for c in custom_classes]
    custom_class_set = set(custom_class_ids)
    race_id_in = ", ".join(str(rid) for rid in custom_race_ids)
    class_id_in = ", ".join(str(cid) for cid in custom_class_ids)

    all_race_mods = dict(STOCK_RACE_MODS)
    for race in custom_races:
        rm = race["stat_modifiers"]
        all_race_mods[int(race["id"])] = (
            rm["strength"], rm["agility"], rm["stamina"], rm["intellect"], rm["spirit"]
        )

    lines = [
        "-- Family Guild Phase 3: Legacy AzerothCore Stats Tables",
        "-- Use ONLY if your server uses player_levelstats + player_classlevelstats",
        "-- instead of player_race_stats + player_class_stats.",
        "",
        f"DELETE FROM `player_classlevelstats` WHERE `class` IN ({class_id_in});",
        "INSERT INTO `player_classlevelstats` (`class`, `level`, `basehp`, `basemana`) VALUES",
    ]
    cls_rows = []
    for cls in custom_classes:
        cid = int(cls["id"])
        l1 = cls["stats_curve"]["level_1"]
        l80 = cls["stats_curve"]["level_80"]
        for lvl in range(1, 81):
            hp = interp_hp(l1["base_hp"], l80["base_hp"], lvl)
            mana = interp_stat(l1["base_mana"], l80["base_mana"], lvl, 1.30)
            cls_rows.append(f"({cid}, {lvl}, {hp}, {mana})")
    for i, r in enumerate(cls_rows):
        lines.append(r + (";" if i == len(cls_rows) - 1 else ","))

    lines += [
        "",
        f"DELETE FROM `player_levelstats` WHERE `race` IN ({race_id_in}) OR `class` IN ({class_id_in});",
        "INSERT INTO `player_levelstats` (`race`, `class`, `level`, `str`, `agi`, `sta`, `inte`, `spi`) VALUES",
    ]
    rows = []
    for cls in custom_classes:
        cid = int(cls["id"])
        l1 = cls["stats_curve"]["level_1"]
        l80 = cls["stats_curve"]["level_80"]
        for rid in cls["playable_races"]:
            rid = int(rid)
            mod = all_race_mods[rid]
            for lvl in range(1, 81):
                s = max(1, interp_stat(l1["strength"], l80["strength"], lvl, 1.20) + mod[0])
                a = max(1, interp_stat(l1["agility"], l80["agility"], lvl, 1.20) + mod[1])
                st = max(1, interp_stat(l1["stamina"], l80["stamina"], lvl, 1.25) + mod[2])
                it = max(1, interp_stat(l1["intellect"], l80["intellect"], lvl, 1.35) + mod[3])
                sp = max(1, interp_stat(l1["spirit"], l80["spirit"], lvl, 1.35) + mod[4])
                rows.append((rid, cid, lvl, s, a, st, it, sp))

    for race in custom_races:
        rid = int(race["id"])
        mod = all_race_mods[rid]
        for cid in race["playable_classes"]:
            cid = int(cid)
            if cid in custom_class_set:
                continue
            c1, c80 = STOCK_CLASS_CURVES[cid]
            for lvl in range(1, 81):
                s = max(1, interp_stat(c1[2], c80[2], lvl, 1.25) + mod[0])
                a = max(1, interp_stat(c1[3], c80[3], lvl, 1.25) + mod[1])
                st = max(1, interp_stat(c1[4], c80[4], lvl, 1.25) + mod[2])
                it = max(1, interp_stat(c1[5], c80[5], lvl, 1.30) + mod[3])
                sp = max(1, interp_stat(c1[6], c80[6], lvl, 1.30) + mod[4])
                rows.append((rid, cid, lvl, s, a, st, it, sp))

    for i, r in enumerate(rows):
        sep = ";" if i == len(rows) - 1 else ","
        lines.append(f"({r[0]}, {r[1]}, {r[2]}, {r[3]}, {r[4]}, {r[5]}, {r[6]}, {r[7]}){sep}")

    lines.append("")
    return "\n".join(lines)


def build_rollback_sql(races_cfg, classes_cfg, spells_cfg):
    custom_races = races_cfg["races"]
    custom_classes = classes_cfg["classes"]
    custom_race_ids = [int(r["id"]) for r in custom_races]
    custom_race_set = set(custom_race_ids)
    custom_class_ids = [int(c["id"]) for c in custom_classes]
    custom_class_set = set(custom_class_ids)
    race_masks = [1 << (rid - 1) for rid in custom_race_ids]
    class_masks = [1 << (cid - 1) for cid in custom_class_ids]
    race_id_in = ", ".join(str(rid) for rid in custom_race_ids)
    race_mask_in = ", ".join(str(rm) for rm in race_masks)
    class_id_in = ", ".join(str(cid) for cid in custom_class_ids)
    class_mask_in = ", ".join(str(cm) for cm in class_masks)
    spell_ids = ", ".join(str(int(s["id"])) for s in spells_cfg["spells"])
    extra = newly_unlocked_stock_combos(custom_race_set, custom_class_set)
    extra_in = ", ".join(f"({r}, {c})" for r, c in extra)

    return "\n".join([
        "-- Family Guild Phase 3 Rollback (safe, targeted deletes only)",
        f"DELETE FROM `playercreateinfo` WHERE `race` IN ({race_id_in}) OR `class` IN ({class_id_in});",
        f"DELETE FROM `playercreateinfo` WHERE (`race`, `class`) IN ({extra_in});",
        f"DELETE FROM `playercreateinfo_spell_custom` WHERE `racemask` IN ({race_mask_in}) OR `classmask` IN ({class_mask_in});",
        f"DELETE FROM `playercreateinfo_item` WHERE `class` IN ({class_id_in});",
        f"DELETE FROM `playercreateinfo_action` WHERE `race` IN ({race_id_in}) OR `class` IN ({class_id_in});",
        f"DELETE FROM `playercreateinfo_action` WHERE (`race`, `class`) IN ({extra_in});",
        f"DELETE FROM `playercreateinfo_skills` WHERE `raceMask` IN ({race_mask_in}) OR `classMask` IN ({class_mask_in});",
        f"DELETE FROM `spell_dbc` WHERE `ID` IN ({spell_ids});",
        "",
        "-- Modern AzerothCore (comment out if your server uses legacy tables):",
        f"DELETE FROM `player_race_stats` WHERE `Race` IN ({race_id_in});",
        f"DELETE FROM `player_class_stats` WHERE `Class` IN ({class_id_in});",
        "",
        "-- Restore race-limited class weapon skill masks (only if the backup table exists):",
        "UPDATE `playercreateinfo_skills` s JOIN `fg_phase3_skill_backup` b ON s.`classMask` = b.`classMask` AND s.`skill` = b.`skill` SET s.`raceMask` = b.`raceMask`;",
        "DROP TABLE IF EXISTS `fg_phase3_skill_backup`;",
        "",
        "-- Legacy AzerothCore (uncomment if your server uses player_levelstats/player_classlevelstats):",
        f"-- DELETE FROM `player_levelstats` WHERE `race` IN ({race_id_in}) OR `class` IN ({class_id_in});",
        f"-- DELETE FROM `player_classlevelstats` WHERE `class` IN ({class_id_in});",
        "",
    ])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config-dir", default=os.path.join(ROOT, "config"))
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "sql"))
    a = ap.parse_args(argv)

    with open(os.path.join(a.config_dir, "races.yaml")) as fh:
        races_cfg = yaml.safe_load(fh)
    with open(os.path.join(a.config_dir, "classes.yaml")) as fh:
        classes_cfg = yaml.safe_load(fh)
    with open(os.path.join(a.config_dir, "spells.yaml")) as fh:
        spells_cfg = yaml.safe_load(fh)

    os.makedirs(a.out_dir, exist_ok=True)
    files = {
        "01_playercreateinfo_duskborn_runecaster.sql": build_playercreateinfo_sql(races_cfg, classes_cfg),
        "02_player_stats_modern.sql": build_modern_stats_sql(races_cfg, classes_cfg),
        "03_player_stats_legacy.sql": build_legacy_stats_sql(races_cfg, classes_cfg),
        "99_rollback_phase3.sql": build_rollback_sql(races_cfg, classes_cfg, spells_cfg),
    }
    for name, content in files.items():
        path = os.path.join(a.out_dir, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        print(f"wrote {path} ({len(content)} bytes)")


if __name__ == "__main__":
    main()
