#!/usr/bin/env python3
"""Family Guild Phase 5: mob scaling for the level 1-100 Overlord curve + Level 81-100 endgame areas.\n
Reads the stock creature_classlevelstats (tools/phase5/stock/creature_classlevelstats.sql,
copied from AzerothCore 2a2211cd8 data/sql/base/db_world) and the zone plan in
tools/phase5/mob_scaling_zones.py, and writes:

  sql/phase5/mob-scaling/10_mob_scaling_apply.sql        rescale creature_classlevelstats, levels 1-100
  sql/phase5/mob-scaling/90_mob_scaling_rollback.sql     restore stock creature_classlevelstats
  sql/phase5/mob-scaling/20_level81_100_zones_apply.sql  custom Level 81-100 mob packs (entries 900200-900234)
  sql/phase5/mob-scaling/91_level81_100_zones_rollback.sql
  sql/phase5/mob-scaling/mob_scaling_values.csv          every level/class, stock vs new
  docs/mob-scaling-and-endgame-zones.md                  guide for David and family

Nothing here touches a server. Re-run after changing a percentage:
    python3 tools/phase5/generate_mob_scaling.py

MOB CURVE
---------
    value at level L = stock level-1 value x (1 + rate) ^ (L - 1)

Level 1 stays exactly stock. The same value is written to all three expansion columns
(basehp0/1/2 and damage_base/exp1/exp2), and the "no data" placeholder 1 values that
stock uses for some expansion columns are replaced, so a creature gets the same stats
whatever its creature_template.exp is.
"""
import csv
import os
import sys

# ============================================================================
# SETTINGS
# ============================================================================
MAX_LEVEL = 100
MOB_HP = 0.080       # base health +8.0% per level (same as player primary stats -> player damage)
MOB_DAMAGE = 0.150   # base damage, attack power, ranged attack power +15.0% per level (same as player base health)
MOB_MANA = 0.120     # base mana +12.0% per level (same as player base mana)
MOB_ARMOR = 0.080    # base armor +8.0% per level
MOB_STATS = 0.080    # creature Strength/Agility/Stamina/Intellect/Spirit +8.0% per level (only where stock has them)
# Player curve on master (tools/phase5/generate_level100.py, Option B):
PLAYER_HP = 0.150
PLAYER_MANA = 0.120
PLAYER_STATS = 0.080
PLAYER_XP = 0.090
# Limits in AzerothCore 2a2211cd8:
#   basehp*, basemana, basearmor, attackpower, rangedattackpower: int(10) unsigned, C++ uint32 -> 4,294,967,295
#   damage_*: float
#   Strength..Spirit: int(11), C++ uint32
UINT32_MAX = 4294967295
FLOAT_SAFE = 3.0e38
# ============================================================================

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from mob_scaling_zones import BANDS, ENTRY_MIN, ENTRY_MAX, GUID_BASE, SOURCE_OFFSET, FACTION_MONSTER, RANK_MODS  # noqa

STOCK_FILE = os.path.join(HERE, "stock", "creature_classlevelstats.sql")
SQLDIR = os.path.join(ROOT, "sql", "phase5", "mob-scaling")
DOCDIR = os.path.join(ROOT, "docs")

COLS = ["level", "class", "basehp0", "basehp1", "basehp2", "basemana", "basearmor", "attackpower",
        "rangedattackpower", "damage_base", "damage_exp1", "damage_exp2",
        "Strength", "Agility", "Stamina", "Intellect", "Spirit", "comment"]
CLASSES = [1, 2, 4, 8]


def read_stock():
    rows = {}
    for line in open(STOCK_FILE, encoding="utf-8"):
        line = line.strip()
        if not line.startswith("("):
            continue
        body = line.rstrip(",;")
        vals, cur, q = [], "", False
        for ch in body[1:-1]:
            if ch == "'":
                q = not q
            if ch == "," and not q:
                vals.append(cur.strip())
                cur = ""
            else:
                cur += ch
        vals.append(cur.strip())
        assert len(vals) == len(COLS), (line, vals)
        r = dict(zip(COLS, vals))
        rows[(int(r["level"]), int(r["class"]))] = r
    return rows


def eff_hp(r, i):
    """Health AzerothCore really uses for expansion i (<=1 falls back to a lower expansion)."""
    h = [int(r["basehp0"]), int(r["basehp1"]), int(r["basehp2"])]
    if h[i] <= 1:
        for j in range(i - 1, -1, -1):
            if h[j] > 1:
                return h[j]
    return h[i]


def eff_dmg(r, i):
    return float([r["damage_base"], r["damage_exp1"], r["damage_exp2"]][i])


def rnd(x):
    return int(round(x))


def build(stock):
    new = {}
    statnames = ["Strength", "Agility", "Stamina", "Intellect", "Spirit"]
    for c in CLASSES:
        base = stock[(1, c)]
        hp1 = int(base["basehp0"])
        mana1 = int(base["basemana"])
        armor1 = int(base["basearmor"])
        ap1 = int(base["attackpower"])
        rap1 = int(base["rangedattackpower"])
        dmg1 = float(base["damage_base"])
        stats1 = {s: int(base[s]) for s in statnames}
        for L in range(1, MAX_LEVEL + 1):
            hp = max(2, rnd(hp1 * (1 + MOB_HP) ** (L - 1)))
            dmg = dmg1 * (1 + MOB_DAMAGE) ** (L - 1)
            row = {
                "level": L, "class": c,
                "basehp0": hp, "basehp1": hp, "basehp2": hp,
                "basemana": rnd(mana1 * (1 + MOB_MANA) ** (L - 1)) if mana1 else 0,
                "basearmor": max(1, rnd(armor1 * (1 + MOB_ARMOR) ** (L - 1))),
                "attackpower": rnd(ap1 * (1 + MOB_DAMAGE) ** (L - 1)),
                "rangedattackpower": rnd(rap1 * (1 + MOB_DAMAGE) ** (L - 1)),
                "damage_base": dmg, "damage_exp1": dmg, "damage_exp2": dmg,
            }
            for s, v in stats1.items():
                if v:
                    row[s] = rnd(v * (1 + MOB_STATS) ** (L - 1))
                else:
                    # stock leaves these 0 for some class/level rows; keep the stock value
                    row[s] = int(stock[(L, c)][s]) if (L, c) in stock else 0
            row["comment"] = "FamilyGuild mob scaling +%.1f%%/lvl" % (MOB_HP * 100)
            new[(L, c)] = row
    return new


def check_limits(new):
    problems = []
    for (L, c), r in sorted(new.items()):
        for k in ["basehp0", "basehp1", "basehp2", "basemana", "basearmor", "attackpower", "rangedattackpower"]:
            v = int(r[k])
            if v < 0 or v > UINT32_MAX:
                problems.append((L, c, k, v))
        for k in ["basehp0", "basehp1", "basehp2", "basearmor"]:
            if int(r[k]) < 1:
                problems.append((L, c, k, r[k]))
        for k in ["damage_base", "damage_exp1", "damage_exp2"]:
            v = float(r[k])
            if not (v > 0) or v > FLOAT_SAFE:
                problems.append((L, c, k, v))
    return problems


def fmt(v, col):
    if col.startswith("damage_"):
        return "%.4f" % float(v)
    if col == "comment":
        return "'" + str(v).replace("'", "''") + "'"
    return str(v)


def values_sql(rows):
    return ",\n".join("(" + ", ".join(fmt(rows[k][c], c) for c in COLS) + ")" for k in sorted(rows))


HEADER = "-- Generated by tools/phase5/generate_mob_scaling.py. Do not edit by hand; change the settings there and re-run.\n"


def write_mob_sql(new):
    cols = ", ".join("`%s`" % c for c in COLS)
    apply = HEADER + f"""-- Family Guild Phase 5: mob scaling for levels 1-100 (matches the level-100 player curve on master).\n-- Mob health and armor grow +{MOB_HP*100:.1f}% every level; damage and attack power +{MOB_DAMAGE*100:.1f}%; mana +{MOB_MANA*100:.1f}%.
-- Safe to run more than once. Backs up the table once, before the first change.
SET NAMES utf8mb4;

-- 1) Keep a copy of creature_classlevelstats before the first apply.
CREATE TABLE IF NOT EXISTS `fg_bak_mob_scaling_creature_classlevelstats` LIKE `creature_classlevelstats`;
INSERT INTO `fg_bak_mob_scaling_creature_classlevelstats`
SELECT * FROM `creature_classlevelstats`
WHERE (SELECT COUNT(*) FROM `fg_bak_mob_scaling_creature_classlevelstats`) = 0;

-- 2) Write the new curve for levels 1-100, classes 1, 2, 4 and 8.
START TRANSACTION;
DELETE FROM `creature_classlevelstats` WHERE `level` BETWEEN 1 AND {MAX_LEVEL};
INSERT INTO `creature_classlevelstats` ({cols}) VALUES
{values_sql(new)};
COMMIT;
"""
    rollback = HEADER + """-- Family Guild Phase 5: undo mob scaling. Puts back the creature_classlevelstats rows saved\n-- by 10_mob_scaling_apply.sql. Does NOT remove the Level 81-100 zones; run
-- 91_level81_100_zones_rollback.sql as well if you want those gone.
SET NAMES utf8mb4;
START TRANSACTION;
DELETE FROM `creature_classlevelstats` WHERE `level` BETWEEN 1 AND 100;
INSERT INTO `creature_classlevelstats` SELECT * FROM `fg_bak_mob_scaling_creature_classlevelstats`;
COMMIT;
-- Drop the backup only after checking the restored table:
-- DROP TABLE `fg_bak_mob_scaling_creature_classlevelstats`;
"""
    open(os.path.join(SQLDIR, "10_mob_scaling_apply.sql"), "w").write(apply)
    open(os.path.join(SQLDIR, "90_mob_scaling_rollback.sql"), "w").write(rollback)


# The creature table column that holds the template entry is `id1` in AzerothCore 2a2211cd8
# (id1/id2/id3) but `id` in older schemas. Detect it so the scripts work on both.
IDCOL = """SET @fg_ms_idcol = IF((SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = DATABASE()
    AND table_name = 'creature' AND column_name = 'id1') > 0, 'id1', 'id');"""


def del_by_entry(extra=""):
    nl = chr(10)
    return (IDCOL + nl + "SET @fg_ms_q = CONCAT('DELETE FROM `creature` WHERE " + extra + "`', @fg_ms_idcol, '` BETWEEN %d AND %d');" % (ENTRY_MIN, ENTRY_MAX)
            + nl + "PREPARE fg_ms_s FROM @fg_ms_q; EXECUTE fg_ms_s; DEALLOCATE PREPARE fg_ms_s;")


def all_entries():
    return [m[0] for b in BANDS for m in b["mobs"]]


def zone_rows():
    templates, spawns = [], []
    guid = GUID_BASE
    for b in BANDS:
        for (entry, name, sub, mn, mx, rank, uc, typ, fam, model, src) in b["mobs"]:
            templates.append(dict(entry=entry, name=name, sub=sub, mn=mn, mx=mx, rank=rank, uc=uc, typ=typ,
                                  fam=fam, model=model, src=src, band=b["band"]))
        for entry in sorted(b["spawns"]):
            for (x, y, z, sg, sname) in b["spawns"][entry]:
                guid += 1
                spawns.append(dict(guid=guid, entry=entry, x=round(x + SOURCE_OFFSET, 3), y=round(y + SOURCE_OFFSET, 3),
                                   z=z, src=(x, y, z, sname), band=b["band"]))
    return templates, spawns


def write_zone_sql():
    templates, spawns = zone_rows()
    guids = ", ".join(str(s["guid"]) for s in spawns)
    lines = [HEADER + f"""-- Family Guild Phase 5: Level 81-100 endgame leveling areas (custom Overlord-themed mob packs).\n-- creature_template entries {min(all_entries())}-{max(all_entries())} (reserved 900200-900299), spawn guids {spawns[0]['guid']}-{spawns[-1]['guid']}.
-- Each template is copied from a stock Northrend creature, then renamed, re-levelled and
-- stripped of SmartAI/scripts/loot so it only fights with normal melee.
-- Safe to run more than once.
SET NAMES utf8mb4;
START TRANSACTION;
"""]
    lines.append(f"DELETE FROM `creature` WHERE `guid` IN ({guids});")
    lines.append(del_by_entry())
    lines.append(f"DELETE FROM `creature_template_model` WHERE `CreatureID` BETWEEN {ENTRY_MIN} AND {ENTRY_MAX};")
    lines.append(f"DELETE FROM `creature_template` WHERE `entry` BETWEEN {ENTRY_MIN} AND {ENTRY_MAX};")
    lines.append("")
    for t in templates:
        hm, dm, xm = RANK_MODS[t["rank"]]
        sub = "'" + t["sub"].replace("'", "''") + "'"
        lines.append(f"-- {t['band']}: {t['name']} (copied from stock creature_template {t['src']})")
        lines.append(f"CREATE TEMPORARY TABLE `fg_ms_ct` SELECT * FROM `creature_template` WHERE `entry` = {t['src']};")
        lines.append(
            "UPDATE `fg_ms_ct` SET `entry` = {e}, `name` = '{n}', `subname` = {s}, `minlevel` = {mn}, `maxlevel` = {mx}, "
            "`exp` = 2, `faction` = {f}, `npcflag` = 0, `rank` = {r}, `unit_class` = {uc}, `type` = {ty}, `family` = {fa}, "
            "`HealthModifier` = {hm}, `DamageModifier` = {dm}, `ManaModifier` = 1, `ArmorModifier` = 1, "
            "`ExperienceModifier` = {xm}, `AIName` = '', `ScriptName` = '', `lootid` = 0, `pickpocketloot` = 0, "
            "`skinloot` = 0, `mingold` = 0, `maxgold` = 0, `gossip_menu_id` = 0, `VehicleId` = 0, `unit_flags` = 0, "
            "`dynamicflags` = 0, `RegenHealth` = 1, `MovementType` = 1, `difficulty_entry_1` = 0, `difficulty_entry_2` = 0, "
            "`difficulty_entry_3` = 0, `KillCredit1` = 0, `KillCredit2` = 0, `flags_extra` = 0, `VerifiedBuild` = 0;".format(
                e=t["entry"], n=t["name"].replace("'", "''"), s=sub, mn=t["mn"], mx=t["mx"], f=FACTION_MONSTER,
                r=t["rank"], uc=t["uc"], ty=t["typ"], fa=t["fam"], hm=hm, dm=dm, xm=xm))
        lines.append("INSERT INTO `creature_template` SELECT * FROM `fg_ms_ct`;")
        lines.append("DROP TEMPORARY TABLE `fg_ms_ct`;")
        lines.append("INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) "
                     f"VALUES ({t['entry']}, 0, {t['model']}, 1, 1, 0);")
        lines.append("")
    lines.append(IDCOL)
    vals = []
    for s in spawns:
        sx, sy, sz, sname = s["src"]
        vals.append(f"({s['guid']}, {s['entry']}, 571, 0, 0, 1, 1, 0, {s['x']}, {s['y']}, {s['z']}, 0, 300, 5, 1, "
                    f"'FamilyGuild {s['band']}: {SOURCE_OFFSET:.0f} yd from stock spawn of {sname} at {sx} {sy} {sz}')")
    rows_sql = (",\n".join(vals) + ";").replace(chr(39), chr(39) * 2)
    lines.append("SET @fg_ms_rows = " + chr(39) + rows_sql + chr(39) + ";")
    lines.append("SET @fg_ms_ins = CONCAT(" + chr(39) + "INSERT INTO `creature` (`guid`, `" + chr(39) + ", @fg_ms_idcol, " + chr(39) + "`, `map`, `zoneId`, `areaId`, `spawnMask`, `phaseMask`, `equipment_id`, `position_x`, `position_y`, `position_z`, `orientation`, `spawntimesecs`, `wander_distance`, `MovementType`, `Comment`) VALUES " + chr(39) + ", @fg_ms_rows);")
    lines.append("SET @fg_ms_ins = REPLACE(@fg_ms_ins, " + chr(39) + "@fg_ms_rows" + chr(39) + ", @fg_ms_rows);")
    lines.append("PREPARE fg_ms_s FROM @fg_ms_ins; EXECUTE fg_ms_s; DEALLOCATE PREPARE fg_ms_s;")
    lines.append("COMMIT;")
    open(os.path.join(SQLDIR, "20_level81_100_zones_apply.sql"), "w").write("\n".join(lines) + "\n")

    rb = HEADER + f"""-- Family Guild Phase 5: remove the Level 81-100 endgame mob packs. Stock creatures are not touched.\nSET NAMES utf8mb4;
START TRANSACTION;
DELETE FROM `creature` WHERE `guid` IN ({guids});
""" + del_by_entry() + f"""
DELETE FROM `creature_template_model` WHERE `CreatureID` BETWEEN {ENTRY_MIN} AND {ENTRY_MAX};
DELETE FROM `creature_template` WHERE `entry` BETWEEN {ENTRY_MIN} AND {ENTRY_MAX};
COMMIT;
"""
    open(os.path.join(SQLDIR, "91_level81_100_zones_rollback.sql"), "w").write(rb)
    return templates, spawns


# ---------------------------------------------------------------- numbers for the guide
def player_warrior(L):
    hp = rnd(20 * (1 + PLAYER_HP) ** (L - 1))
    sta = rnd(22 * (1 + PLAYER_STATS) ** (L - 1))
    st = rnd(23 * (1 + PLAYER_STATS) ** (L - 1))
    total = hp + max(sta - 20, 0) * 10 + min(sta, 20)
    ap = L * 3 + st * 2 - 20
    return hp, total, ap


def xp_to_next(L):
    return rnd(400 * (1 + PLAYER_XP) ** (L - 1))


def kill_xp(pl, mob):
    """Acore::XP::BaseGain for Northrend (CONTENT_71_80, nBaseExp 580)."""
    n = 580
    if mob >= pl:
        d = min(mob - pl, 4)
        return ((pl * 5 + n) * (20 + d) // 10 + 1) // 2
    gray = 0 if pl <= 5 else (pl - 5 - pl // 10 if pl <= 39 else (pl - 1 - pl // 5 if pl <= 59 else pl - 9))
    if mob > gray:
        zd = 17 if pl >= 60 else 12
        return (pl * 5 + n) * (zd + mob - pl) // zd
    return 0


def mob_swing(r):
    """Average melee swing: ((min + max) / 2 + AP / 14) x 1.25 variance, min = damage, max = 1.5 x damage."""
    return (1.25 * float(r["damage_exp2"]) + int(r["attackpower"]) / 14.0) * 1.25


def armor_reduction(armor, attacker_level):
    return min(armor / (armor + 400 + 85 * attacker_level), 0.75)


def milestones(stock, new):
    rows = []
    for L in [1, 20, 50, 80, 90, 100]:
        php, ptot, ap = player_warrior(L)
        n = new[(L, 1)]
        mhp = int(n["basehp2"])
        s = stock[(L, 1)]
        shp = eff_hp(s, 2)
        pdps = ap / 14.0
        ttk = mhp / (1 - armor_reduction(int(n["basearmor"]), L)) / pdps
        rows.append(dict(L=L, php=php, ptot=ptot, ap=ap, mhp=mhp, msw=mob_swing(n), shp=shp,
                         ratio=mhp / ptot, ttk=ttk, armor=int(n["basearmor"])))
    return rows


def write_csv(stock, new):
    with open(os.path.join(SQLDIR, "mob_scaling_values.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["level", "class", "stock_hp_wotlk_effective", "new_hp", "stock_damage_wotlk", "new_damage",
                    "new_attackpower", "new_armor", "new_mana", "hp_growth_vs_prev_level_pct"])
        for L in range(1, MAX_LEVEL + 1):
            for c in CLASSES:
                s = stock.get((L, c))
                n = new[(L, c)]
                prev = new.get((L - 1, c))
                g = "" if not prev else "%.2f" % ((n["basehp2"] / prev["basehp2"] - 1) * 100)
                w.writerow([L, c, eff_hp(s, 2) if s else "", n["basehp2"],
                            "%.4f" % eff_dmg(s, 2) if s else "", "%.4f" % n["damage_exp2"],
                            n["attackpower"], n["basearmor"], n["basemana"], g])


def write_doc(stock, new, templates, spawns):
    ms = milestones(stock, new)
    f = lambda x: "{:,}".format(int(round(x)))
    d = []
    A = d.append
    A("# Mob scaling and Level 81-100 endgame areas (Phase 5)\n")
    A("**Status: prepared for review.** Nothing in this branch has been merged or applied to Tower.\n")
    A("David asked for mobs to be rescaled to match the new level 1-100 player curve, and for areas with "
      "level 81-100 mobs so players can actually reach 100. This branch does both.\n")
    A("## 1. The mob curve\n")
    A("Every mob level from 1 to 100 follows one rule: **each level is the level before it plus the same percentage.** "
      "Level 1 stays exactly stock.\n")
    A("| Mob value | Growth every level | 5 levels higher | 10 levels higher |")
    A("|---|---:|---:|---:|")
    for name, r in [("Health", MOB_HP), ("Melee damage, attack power", MOB_DAMAGE), ("Armor", MOB_ARMOR), ("Mana", MOB_MANA)]:
        A(f"| {name} | **+{r*100:.1f}%** | x{(1+r)**5:.2f} | x{(1+r)**10:.2f} |")
    A("")
    A("For comparison, the player curve on master: base health +15.0%, base mana +12.0%, primary stats +8.0% per level. "
      "Player damage comes mostly from primary stats (attack power), so player damage grows about +8% per level.\n")
    A("**Why these two rates:**\n")
    A("- **Mob health +8%**, the same as player damage growth, so a same-level normal mob takes about the same time to kill at every level. "
      "If mob health grew +15% per level while player damage grows about +8%, same-level fights would get about 6.5% longer every level "
      "and take many minutes at high levels.")
    A("- **Mob damage +15%**, the same as player health growth, so a same-level mob stays about as dangerous to the player at every level. "
      "If mob damage grew only +8%, same-level mobs would become less and less dangerous as levels rise, because player health grows +15%.\n")
    A("### Level gaps\n")
    A("| Gap | Mob health vs same-level mob | Mob damage vs same-level mob | Time to kill the mob | How hard the mob hits, relative to player health | Overall |")
    A("|---|---:|---:|---:|---:|---|")
    A("| Mob 5 levels lower | x0.68 | x0.50 | about 2.2x faster | about 4.0x less | easy |")
    A("| Mob 10 levels lower | x0.46 | x0.25 | about 4.7x faster | about 16x less | trivial |")
    A("| Mob 5 levels higher | x1.47 | x2.01 | about 2.2x longer | about 4.0x more | dangerous |")
    A("| Mob 10 levels higher | x2.16 | x4.05 | about 4.7x longer | about 16x more | nearly impossible alone |")
    A("")
    A("How the numbers work: a player 5 levels higher has x1.47 damage and x2.01 health. A mob 5 levels lower has x0.68 health "
      "and x0.50 damage. So the lower mob dies 1.47 / 0.68 = 2.2x faster, and the player's health advantage (x2.01) together with "
      "the mob's lower damage (x0.50) means the mob is about 4.0x less dangerous. At 10 levels the same sums give 4.7x and about 16x. "
      "A mob 10 levels higher hits about 16x harder relative to the player's health, well past the Overlord-style gap David wanted. "
      "Kill times change less with the gap (about 2.2x per 5 levels) because mob health follows the slower +8% rate.\n")
    A("If David wants mobs 5 levels lower to be only 2-3x weaker, mob damage could grow at +8% instead, but then same-level mobs "
      "would hit softer and softer compared with player health as levels rise.\n")
    A("### Milestones: Warrior-class mob vs Warrior player (no gear)\n")
    A("\"Player HP with Stamina\" is base health plus health from Stamina, without gear. \"Mob HP\" is the WotLK value "
      "(`basehp2`) for a normal creature with HealthModifier 1. \"Mob swing\" is the average melee hit. "
      "\"Est. seconds to kill\" = mob health, increased for its armor, divided by player damage per second from attack power.\n")
    A("| Level | Player base HP | Player HP with Stamina | Player attack power | Stock mob HP | New mob HP | New mob swing | New mob armor | Mob HP / player HP | Est. seconds to kill same-level mob |")
    A("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for m in ms:
        A(f"| {m['L']} | {f(m['php'])} | {f(m['ptot'])} | {f(m['ap'])} | {f(m['shp'])} | {f(m['mhp'])} | {f(m['msw'])} | {f(m['armor'])} | {m['ratio']:.2f} | {m['ttk']:.0f} |")
    A("")
    A("The seconds are an estimate without gear, talents, spells or crits, so real fights are usually shorter. "
      "Gear adds health and damage on top.\n")
    A("### Growth is constant every level\n")
    A("| Level | " + " | ".join(str(x) for x in range(80, 87)) + " |")
    A("|---|" + "---:|" * 7)
    A("| Warrior-class mob HP | " + " | ".join(f(new[(x, 1)]["basehp2"]) for x in range(80, 87)) + " |")
    A("| Growth | - | " + " | ".join("%.2f%%" % ((new[(x, 1)]["basehp2"] / new[(x - 1, 1)]["basehp2"] - 1) * 100) for x in range(81, 87)) + " |")
    A("")
    A("Small whole numbers at low levels can round a step a little off, but every stored value is the exact curve rounded "
      "to the nearest whole number. `sql/phase5/mob-scaling/mob_scaling_values.csv` lists every level.\n")
    A("### What changed compared with stock\n")
    A("- Levels 1-80: stock mob health grew unevenly and jumped with the expansion steps. Now it grows +8.0% every level.")
    A("- Levels 81-100: stock AzerothCore already has rows for levels 81-100, but from level 84 up most values are placeholders "
      "(health 1, damage 0), so a level 84+ creature would have 1 health and do no damage. They are now filled with the curve.")
    A("- Stock uses `1` (health) as \"no data\" for some expansion columns, and the server then copies the lower expansion's value. "
      "The new rows put the real value in all three expansion columns, so Classic, TBC and WotLK creatures of the same level are equal.")
    A("- Creature templates keep their own `HealthModifier` / `DamageModifier`, so elites and bosses stay tougher than normal mobs.\n")
    A("### Server limits (AzerothCore 2a2211cd8)\n")
    mx = {k: max(float(r[k]) for r in new.values()) for k in ["basehp0", "basemana", "basearmor", "attackpower", "rangedattackpower", "damage_exp2"]}
    A("| Column | Database type | Server type | Limit | Largest value | OK? |")
    A("|---|---|---|---:|---:|---|")
    for k in ["basehp0", "basemana", "basearmor", "attackpower", "rangedattackpower"]:
        A(f"| `{k}`{' (and basehp1, basehp2)' if k == 'basehp0' else ''} | int unsigned | uint32 | 4,294,967,295 | {f(mx[k])} | yes |")
    A(f"| `damage_base`, `damage_exp1`, `damage_exp2` | float | float | ~3e38 | {mx['damage_exp2']:,.1f} | yes |")
    A("")
    A("Creature health in game is `basehp x HealthModifier x rank rate`, stored as uint32, so even a boss with a large "
      "HealthModifier stays far below 4.29 billion. The server drops creature damage if it is negative or above 1,000,000,000; "
      "the largest value here is far below that.\n")
    A("## 2. XP for killing level 81-100 mobs\n")
    A("Checked in AzerothCore 2a2211cd8 `src/server/game/Miscellaneous/Formulas.cpp` (`Acore::XP::BaseGain`), `Formulas.h` "
      "and `DBCStores.cpp` (`GetContentLevelsForMapAndZone`):\n")
    A("- Kill XP depends on the **player's** level, the level difference, and the map's expansion. Northrend maps count as WotLK, "
      "so the base is `player level x 5 + 580`. It does **not** read `creature_classlevelstats`, and `creature_template` has no XP column "
      "(`exp` is the expansion, `ExperienceModifier` is a multiplier).")
    A(f"- So XP keeps growing past 80 automatically: a same-level kill gives about {kill_xp(80, 80):,} XP at level 80, "
      f"{kill_xp(90, 90):,} at 90 and {kill_xp(99, 99):,} at 99 (before `Rate.XP.Kill`).")
    A("- Gray level for players 60+: player level - 9. A level 90 player gets no XP from mobs of level 81 or lower, "
      "so players must keep moving up through the bands.")
    A("- `ObjectMgr::GetBaseXP` is only used for exploration XP, not kills.\n")
    A("| Player level | XP to next level | XP per same-level kill (Northrend) | Kills needed (normal mobs) |")
    A("|---:|---:|---:|---:|")
    for L in [80, 85, 90, 95, 99]:
        x = xp_to_next(L)
        k = kill_xp(L, L)
        A(f"| {L} | {x:,} | {k:,} | {int(-(-x // k)):,} |")
    A("")
    A("Because player XP needed grows +9% per level while kill XP grows only slowly, each level from 80 to 100 takes more kills "
      "than the one before. If that feels too slow, raise `Rate.XP.Kill` in worldserver.conf rather than changing mobs. "
      "Elite mobs give double kill XP.\n")
    A("## 3. Level 81-100 leveling path\n")
    A("Four custom Overlord-themed mob packs (\"Nazarick\" vanguard) are placed in outdoor Northrend areas. "
      "Stock creatures, quests, Dalaran and the Adventurers' Guild Dalaran Lounge are not changed. "
      "Each spawn is placed 3 yards from an existing stock creature spawn on map 571, so the ground height is known to be valid, "
      "and all source spawns are in the default phase (phaseMask 1).\n")
    A("| Band | Zone | Where | Go there with | Mobs |")
    A("|---|---|---|---|---|")
    for b in BANDS:
        n = sum(len(v) for v in b["spawns"].values())
        A(f"| {b['band']} | {b['zone']} | {b['spot']} | `{b['tele']}` | {n} spawns |")
    A("")
    for b in BANDS:
        A(f"### Levels {b['band']}: {b['zone']}\n")
        cx, cy, cz = b["center"]
        A(f"Go to: `{b['tele']}` (map 571, near {cx:.0f}, {cy:.0f}, {cz:.0f}). {b['spot'][0].upper() + b['spot'][1:]}.\n")
        A("| Entry | Name | Levels | Type | Spawns |")
        A("|---:|---|---|---|---:|")
        for (entry, name, sub, mn, mx2, rank, uc, typ, fam, model, src) in b["mobs"]:
            kind = {0: "normal", 4: "rare (2x health)", 1: "elite (4x health)"}[rank]
            lv = str(mn) if mn == mx2 else f"{mn}-{mx2}"
            A(f"| {entry} | {name} | {lv} | {kind} | {len(b['spawns'][entry])} |")
        A("")
    A("All custom mobs use faction 14 (stock \"Monster\", hostile to players), `exp` 2 (WotLK stats), no SmartAI or scripts, "
      "and no loot or gold. Rare and elite bosses have more health and damage through `HealthModifier` and `DamageModifier`.\n")
    A("## 4. Apply and undo\n")
    A("Apply to the world database, then restart worldserver:\n")
    A("1. `sql/phase5/mob-scaling/10_mob_scaling_apply.sql`")
    A("2. `sql/phase5/mob-scaling/20_level81_100_zones_apply.sql`\n")
    A("Undo:\n")
    A("- `sql/phase5/mob-scaling/91_level81_100_zones_rollback.sql` removes the custom mobs and spawns.")
    A("- `sql/phase5/mob-scaling/90_mob_scaling_rollback.sql` restores the `creature_classlevelstats` saved before the first apply.\n")
    A("The level-100 player tables (`sql/phase5/level100/`) must be applied for levels 81-100 to exist.\n")
    A("## Things to know\n")
    A("- Existing stock mobs of every level 1-80 change too, so low-level zones get the same smooth curve.")
    A("- Pets, guardians and some special creatures use the same table, so they scale as well.")
    A("- Quest XP for quests above level 80 may still be missing (client quest XP table), as noted in the level-100 preview.")
    A("- Gear above item level 80 is not added; player power from 81 to 100 comes from the base stats curve and talents.\n")
    A("## Files\n")
    for p in ["tools/phase5/generate_mob_scaling.py", "tools/phase5/mob_scaling_zones.py", "tools/phase5/stock/creature_classlevelstats.sql",
              "sql/phase5/mob-scaling/10_mob_scaling_apply.sql", "sql/phase5/mob-scaling/90_mob_scaling_rollback.sql",
              "sql/phase5/mob-scaling/20_level81_100_zones_apply.sql", "sql/phase5/mob-scaling/91_level81_100_zones_rollback.sql",
              "sql/phase5/mob-scaling/mob_scaling_values.csv", "tools/phase5/verify_mob_scaling.sh"]:
        A(f"- `{p}`")
    open(os.path.join(DOCDIR, "mob-scaling-and-endgame-zones.md"), "w").write("\n".join(d) + "\n")


def main():
    os.makedirs(SQLDIR, exist_ok=True)
    stock = read_stock()
    assert len(stock) == 400, len(stock)
    new = build(stock)
    probs = check_limits(new)
    if probs:
        print("LIMIT PROBLEMS:", probs)
        sys.exit(1)
    write_mob_sql(new)
    templates, spawns = write_zone_sql()
    write_csv(stock, new)
    write_doc(stock, new, templates, spawns)
    print("stock rows", len(stock), "new rows", len(new), "templates", len(templates), "spawns", len(spawns))
    for m in milestones(stock, new):
        print(m["L"], "playerHP", m["ptot"], "mobHP", m["mhp"], "stockmobHP", m["shp"], "swing", round(m["msw"]), "armor", m["armor"], "ttk", round(m["ttk"], 1))


if __name__ == "__main__":
    main()
