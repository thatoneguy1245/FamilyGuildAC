#!/usr/bin/env python3
"""Family Guild Phase 5: level-100 smooth scaling generator (PREVIEW ONLY).

Reads the stock WotLK tables (tools/phase5/stock/*.tsv, exported from a clean
AzerothCore world DB) and writes:

  sql/phase5/level100/10_level100_apply.sql          proposed tables (levels 1-100)
  sql/phase5/level100/11_level100_smooth_1_80_optional.sql
                                                     optional smoothing of levels 1-80
  sql/phase5/level100/90_level100_rollback.sql       restores the stock tables exactly
  sql/phase5/level100/level100.compose.snippet.yml   AC_MAX_PLAYER_LEVEL="100"
  docs/level-100-preview.md                          milestone tables for David to review

Nothing here touches a server. Apply only to a COPY of the world database.

Design
------
XP (player_xp_for_level, row L = XP needed to go from L to L+1):
  * Levels 1-79 keep the stock WotLK values.
  * Levels 80-99 continue the stock curve: the per-level growth in log space
    starts at the stock 78->79 growth rate and rises gently and linearly
    (a log-quadratic continuation), so there is no jump at 80 and the curve
    slowly becomes more exponential toward 100.
  * Optional: a shape-preserving (PCHIP) interpolation in log space bridges the
    two stock expansion jumps (levels 60 and 70) between level 55 and level 75,
    so levels 56-74 stop bouncing. Levels 1-55 and 75-79 stay stock.

Stats (player_class_stats; AzerothCore merged the old player_levelstats and
player_classlevelstats tables into this one in 2023):
  * Levels 1-80 keep the stock values.
  * Levels 81-100: base health and base mana continue each class's own
    exponential growth rate measured over stock levels 75-80.
  * Primary stats continue each class's own growth: for stats that keep growing
    (about +1.5%/level or more at 80) the exponential rate over levels 70-80 is
    continued; for stats that have flattened (under +1.5%/level, e.g. a
    warrior's Intellect) the average gain per level over 70-80 is continued,
    which avoids compounding rounding noise.
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
STOCK = os.path.join(HERE, "stock")
SQLDIR = os.path.join(ROOT, "sql", "phase5", "level100")
DOCDIR = os.path.join(ROOT, "docs")

MAX_LEVEL = 100
XP_CURVATURE = 0.0015          # how fast the XP growth rate speeds up after 79
SMOOTH_FROM, SMOOTH_TO = 55, 75  # optional 1-80 smoothing bridge
STATS = ["Strength", "Agility", "Stamina", "Intellect", "Spirit"]
FLAT_RATE = 0.015              # per-level log growth below this = "flattened" stat
MILESTONES = [1, 10, 20, 40, 60, 80, 85, 90, 95, 100]
CLASS_NAMES = {1: "Warrior", 2: "Paladin", 3: "Hunter", 4: "Rogue", 5: "Priest",
               6: "Death Knight", 7: "Shaman", 8: "Mage", 9: "Warlock", 11: "Druid"}


def read_tsv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def load_stock():
    xp = {int(r["Level"]): int(r["Experience"]) for r in read_tsv(os.path.join(STOCK, "player_xp_for_level.tsv"))}
    cls = {}
    for r in read_tsv(os.path.join(STOCK, "player_class_stats.tsv")):
        cls.setdefault(int(r["Class"]), {})[int(r["Level"])] = {
            k: int(r[k]) for k in ["BaseHP", "BaseMana"] + STATS}
    return xp, cls


def round100(v):
    return int(math.floor(v / 100.0 + 0.5)) * 100


# ---------------------------------------------------------------- XP
def build_xp(stock):
    xp = dict(stock)
    g79 = math.log(stock[79] / stock[78])
    a = g79 - XP_CURVATURE
    for L in range(80, MAX_LEVEL):
        d = L - 79
        xp[L] = round100(stock[79] * math.exp(a * d + XP_CURVATURE * d * d))
    return xp


def pchip_log(anchors, vals):
    """Shape-preserving cubic Hermite interpolation (Fritsch-Carlson), pure Python."""
    n = len(anchors)
    h = [anchors[i + 1] - anchors[i] for i in range(n - 1)]
    delta = [(vals[i + 1] - vals[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = delta[0], delta[-1]
    for i in range(1, n - 1):
        if delta[i - 1] * delta[i] <= 0:
            m[i] = 0.0
        else:
            w1 = 2 * h[i] + h[i - 1]
            w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])

    def f(x):
        for i in range(n - 1):
            if anchors[i] <= x <= anchors[i + 1]:
                t = (x - anchors[i]) / h[i]
                h00 = 2 * t ** 3 - 3 * t ** 2 + 1
                h10 = t ** 3 - 2 * t ** 2 + t
                h01 = -2 * t ** 3 + 3 * t ** 2
                h11 = t ** 3 - t ** 2
                return (h00 * vals[i] + h10 * h[i] * m[i]
                        + h01 * vals[i + 1] + h11 * h[i] * m[i + 1])
        raise ValueError(x)
    return f


def build_xp_smoothed(stock, extended):
    xp = dict(extended)
    anchors = [l for l in sorted(stock) if l <= SMOOTH_FROM or l >= SMOOTH_TO]
    f = pchip_log(anchors, [math.log(stock[l]) for l in anchors])
    for L in range(SMOOTH_FROM + 1, SMOOTH_TO):
        xp[L] = round100(math.exp(f(L)))
    return xp


# ---------------------------------------------------------------- stats
def build_stats(cls):
    out = {c: dict(levels) for c, levels in cls.items()}
    notes = {}
    for c, levels in cls.items():
        top = max(levels)
        assert top == 80, (c, top)
        rule = {}
        for key in ["BaseHP", "BaseMana"]:
            v80, v75 = levels[80][key], levels[75][key]
            rule[key] = ("none", 0.0) if v80 == 0 else ("exp", math.log(v80 / v75) / 5.0)
        for key in STATS:
            v80, v70 = levels[80][key], levels[70][key]
            rate = math.log(v80 / v70) / 10.0
            if rate >= FLAT_RATE:
                rule[key] = ("exp", rate)
            else:
                rule[key] = ("lin", (v80 - v70) / 10.0)
        notes[c] = rule
        for L in range(81, MAX_LEVEL + 1):
            d = L - 80
            row = {}
            prevrow = out[c][L - 1]
            for key, (mode, r) in rule.items():
                base = levels[80][key]
                if mode == "none":
                    v = 0
                elif mode == "exp":
                    v = int(math.floor(base * math.exp(r * d) + 0.5))
                else:
                    v = int(math.floor(base + r * d + 0.5))
                row[key] = max(v, prevrow[key])
            out[c][L] = row
    return out, notes


# ---------------------------------------------------------------- SQL
HEADER = ("-- Family Guild Phase 5: level-100 tables. PREVIEW ONLY.\n"
          "-- Generated by tools/phase5/generate_level100.py. Do not edit by hand.\n"
          "-- Apply ONLY to a COPY of the world database, after David reviews docs/level-100-preview.md.\n"
          "-- Never apply to the live database without David's explicit OK.\n")


def sql_apply(xp, stats):
    s = [HEADER, "-- Backs up both tables first (only if no backup exists yet), then writes the proposal.\n",
         "SET NAMES utf8mb4;\n",
         "CREATE TABLE IF NOT EXISTS `fg_bak_level100_player_xp_for_level` LIKE `player_xp_for_level`;",
         "INSERT INTO `fg_bak_level100_player_xp_for_level` SELECT * FROM `player_xp_for_level`",
         "  WHERE (SELECT COUNT(*) FROM `fg_bak_level100_player_xp_for_level`) = 0;",
         "CREATE TABLE IF NOT EXISTS `fg_bak_level100_player_class_stats` LIKE `player_class_stats`;",
         "INSERT INTO `fg_bak_level100_player_class_stats` SELECT * FROM `player_class_stats`",
         "  WHERE (SELECT COUNT(*) FROM `fg_bak_level100_player_class_stats`) = 0;\n",
         "-- XP needed to go from Level to Level+1. Levels 1-79 are the stock values; 80-99 are new.",
         "DELETE FROM `player_xp_for_level` WHERE `Level` BETWEEN 1 AND 99;",
         "INSERT INTO `player_xp_for_level` (`Level`, `Experience`) VALUES"]
    s.append(",\n".join(f"({L},{xp[L]})" for L in range(1, MAX_LEVEL)) + ";\n")
    s.append("-- Class base health, mana and primary stats for levels 81-100 (1-80 stay stock).")
    s.append("DELETE FROM `player_class_stats` WHERE `Level` BETWEEN 81 AND 100;")
    s.append("INSERT INTO `player_class_stats` (`Class`, `Level`, `BaseHP`, `BaseMana`, `Strength`, `Agility`, `Stamina`, `Intellect`, `Spirit`) VALUES")
    rows = []
    for c in sorted(stats):
        for L in range(81, MAX_LEVEL + 1):
            r = stats[c][L]
            rows.append(f"({c},{L},{r['BaseHP']},{r['BaseMana']}," + ",".join(str(r[k]) for k in STATS) + ")")
    s.append(",\n".join(rows) + ";\n")
    s.append('-- Then set AC_MAX_PLAYER_LEVEL="100" (see level100.compose.snippet.yml) and restart the worldserver.\n')
    return "\n".join(s)


def sql_optional(xp_smooth, stock_xp):
    changed = [L for L in range(1, 80) if xp_smooth[L] != stock_xp[L]]
    s = [HEADER,
         "-- OPTIONAL. Smooths the stock XP jumps at levels 60 and 70 (levels %d-%d change).\n"
         "-- Run AFTER 10_level100_apply.sql, and only if David picks the smoothed 1-80 curve.\n" % (changed[0], changed[-1]),
         "SET NAMES utf8mb4;",
         "UPDATE `player_xp_for_level` SET `Experience` = CASE `Level`"]
    for L in changed:
        s.append(f"  WHEN {L} THEN {xp_smooth[L]}")
    s.append(f"  ELSE `Experience` END WHERE `Level` BETWEEN {changed[0]} AND {changed[-1]};\n")
    s.append("-- To undo only this option, re-run 10_level100_apply.sql.\n")
    return "\n".join(s)


def sql_rollback():
    return "\n".join([
        "-- Family Guild Phase 5: undo the level-100 preview and restore the stock WotLK tables.",
        "-- Uses the backups made by 10_level100_apply.sql. Also set AC_MAX_PLAYER_LEVEL back to \"80\".",
        "SET NAMES utf8mb4;",
        "DELETE FROM `player_xp_for_level`;",
        "INSERT INTO `player_xp_for_level` SELECT * FROM `fg_bak_level100_player_xp_for_level`;",
        "DELETE FROM `player_class_stats`;",
        "INSERT INTO `player_class_stats` SELECT * FROM `fg_bak_level100_player_class_stats`;",
        "-- Drop the backups only after checking the restored tables:",
        "-- DROP TABLE `fg_bak_level100_player_xp_for_level`;",
        "-- DROP TABLE `fg_bak_level100_player_class_stats`;",
        ""])


COMPOSE = """# Family Guild Phase 5 level-100 preview (TEST COPY ONLY).
# Add this line under ac-worldserver -> environment in
# build/docker-compose.override.familyguild.yml on the test copy, then:
#   docker compose up -d --no-deps ac-worldserver
# Do NOT add it to the live server until David approves the preview.
services:
  ac-worldserver:
    environment:
      AC_MAX_PLAYER_LEVEL: "100"
"""


# ---------------------------------------------------------------- report
def fmt(n):
    return f"{n:,}"


def growth(a, b):
    return f"{(b / a - 1) * 100:.1f}%" if a else "-"


def report(stock_xp, xp, xp_s, stats, notes):
    o = []
    w = o.append
    w("# Level 100 preview: smooth scaling tables (Phase 5)\n")
    w("**Status: preview only. Nothing has been applied to Tower or the live database.**\n")
    w("This shows the exact numbers that `sql/phase5/level100/10_level100_apply.sql` would write, "
      "so David can review them before they go on a test copy.\n")
    w("## How to read this\n")
    w("- **XP to next level** is the experience needed to go from that level to the next one. "
      "Row 80 is new: it is the XP to go from 80 to 81.")
    w("- **Total XP from level 1** adds up every level before it, so you can see the whole climb.")
    w("- Health and mana are the *base* values from the class table. Stamina, Intellect and gear add more on top in game.")
    w("- Primary stats are class values before the race bonus (AzerothCore adds each race's small bonus on top, the same at every level).\n")
    w("## What changes\n")
    w("| Part | Levels 1-80 | Levels 81-100 |")
    w("|---|---|---|")
    w("| XP per level | unchanged (stock WotLK) | new, continues the level 71-79 trend and slowly speeds up |")
    w("| Base health / mana | unchanged (stock) | new, each class keeps its own level 75-80 growth rate |")
    w("| Primary stats | unchanged (stock) | new, each class keeps its own level 70-80 growth |\n")
    w("An optional file, `11_level100_smooth_1_80_optional.sql`, smooths the two big stock XP jumps at "
      "levels 60 and 70. It is separate so David can decide on it by itself.\n")
    w("Note on table names: older AzerothCore used `player_levelstats` and `player_classlevelstats`. "
      "Current AzerothCore (including the Family Guild build) stores both in `player_class_stats`, "
      "with race bonuses in `player_race_stats`, so the SQL targets `player_class_stats`.\n")

    def total(table, L):
        return sum(table[l] for l in range(1, L) if l in table)
    w("## XP milestones\n")
    w("| Level | Stock XP to next | Proposed XP to next | Change vs stock | Proposed total XP from level 1 | Optional smoothed XP to next |")
    w("|---:|---:|---:|---:|---:|---:|")
    for L in MILESTONES:
        st = stock_xp.get(L)
        pr = xp.get(L)
        sm = xp_s.get(L)
        if L >= MAX_LEVEL:
            w(f"| {L} | - | - (level cap) | - | {fmt(total(xp, L))} | - |")
            continue
        ch = "-" if st is None else ("same" if st == pr else f"{(pr / st - 1) * 100:+.1f}%")
        w(f"| {L} | {fmt(st) if st else '- (was level cap)'} | {fmt(pr)} | {ch} | {fmt(total(xp, L))} | {fmt(sm)} |")
    w("")
    w("Proposed XP to next level, every level from 78 to 99:\n")
    rng = list(range(78, 100))
    w("| Level | " + " | ".join(str(l) for l in rng) + " |")
    w("|---|" + "---:|" * len(rng))
    w("| XP | " + " | ".join(fmt(xp[l]) for l in rng) + " |")
    w("| Growth vs previous level | " + " | ".join(growth(xp[l - 1], xp[l]) for l in rng) + " |\n")
    w("Why smoothing 1-80 is optional: the stock curve jumps at level 60 (XP x%.2f vs level 59) and level 70 "
      "(x%.2f vs level 69), then barely grows from 71 to 79 (about +1%% per level). The optional file replaces "
      "levels %d-%d with a smooth bridge.\n" % (
          stock_xp[60] / stock_xp[59], stock_xp[70] / stock_xp[69], SMOOTH_FROM + 1, SMOOTH_TO - 1))
    rng = list(range(55, 80))
    w("| Level | " + " | ".join(str(l) for l in rng) + " |")
    w("|---|" + "---:|" * len(rng))
    w("| Stock | " + " | ".join(fmt(stock_xp[l]) for l in rng) + " |")
    w("| Optional smoothed | " + " | ".join(fmt(xp_s[l]) for l in rng) + " |\n")

    w("## Base health and mana milestones\n")
    for key, label in [("BaseHP", "Base health"), ("BaseMana", "Base mana")]:
        w(f"### {label}\n")
        w("| Class | " + " | ".join(str(m) for m in MILESTONES) + " | 80 to 100 |")
        w("|---|" + "---:|" * (len(MILESTONES) + 1))
        for c in sorted(stats):
            vals = [stats[c][m][key] if m in stats[c] else None for m in MILESTONES]
            ratio = f"x{stats[c][100][key] / stats[c][80][key]:.2f}" if stats[c][80][key] else "-"
            w(f"| {CLASS_NAMES[c]} | " + " | ".join(fmt(v) if v else "-" for v in vals) + f" | {ratio} |")
        w("")

    w("## Primary stat milestones\n")
    for c in sorted(stats):
        w(f"### {CLASS_NAMES[c]}\n")
        w("| Stat | " + " | ".join(str(m) for m in MILESTONES) + " |")
        w("|---|" + "---:|" * len(MILESTONES))
        for key in STATS:
            w(f"| {key} | " + " | ".join(str(stats[c][m][key]) if m in stats[c] else "-" for m in MILESTONES) + " |")
        modes = ", ".join(f"{k}: {'exponential' if notes[c][k][0] == 'exp' else 'steady gain per level'}" for k in STATS)
        w(f"\nContinuation used for {CLASS_NAMES[c]}: {modes}.\n")

    w("## Known limits to check on the test copy\n")
    w("- The 3.3.5a client was built for level 80. The server core allows up to 100 (`MaxPlayerLevel`), but the "
      "client's XP bar, talent frame and level-up messages above 80 need an in-game test, and may need a client patch.")
    w("- Quest XP rewards come from a client data table indexed by quest level; quests above level 80 may give no XP "
      "until that table is extended. Kill XP uses the XP table above.")
    w("- Talent points keep growing by one per level (level - 9), so level 100 has 91 points.")
    w("- Playerbots and dungeon balance above 80 have not been tested.\n")
    w("## Files\n")
    w("- `tools/phase5/generate_level100.py`: regenerates everything in this report.")
    w("- `sql/phase5/level100/10_level100_apply.sql`: the proposal (backs up the stock tables first).")
    w("- `sql/phase5/level100/11_level100_smooth_1_80_optional.sql`: optional 1-80 XP smoothing.")
    w("- `sql/phase5/level100/90_level100_rollback.sql`: restores the stock tables.")
    w("- `sql/phase5/level100/level100.compose.snippet.yml`: `AC_MAX_PLAYER_LEVEL: \"100\"`.\n")
    return "\n".join(o)


def main():
    stock_xp, cls = load_stock()
    xp = build_xp(stock_xp)
    xp_s = build_xp_smoothed(stock_xp, xp)
    stats, notes = build_stats(cls)
    os.makedirs(SQLDIR, exist_ok=True)
    os.makedirs(DOCDIR, exist_ok=True)
    files = {
        os.path.join(SQLDIR, "10_level100_apply.sql"): sql_apply(xp, stats),
        os.path.join(SQLDIR, "11_level100_smooth_1_80_optional.sql"): sql_optional(xp_s, stock_xp),
        os.path.join(SQLDIR, "90_level100_rollback.sql"): sql_rollback(),
        os.path.join(SQLDIR, "level100.compose.snippet.yml"): COMPOSE,
        os.path.join(DOCDIR, "level-100-preview.md"): report(stock_xp, xp, xp_s, stats, notes),
    }
    for p, content in files.items():
        with open(p, "w") as f:
            f.write(content)
        print("wrote", os.path.relpath(p, ROOT))
    with open(os.path.join(SQLDIR, "level100_values.csv"), "w") as f:
        f.write("level,xp_proposed,xp_smoothed,xp_stock\n")
        for L in range(1, 100):
            f.write(f"{L},{xp[L]},{xp_s[L]},{stock_xp.get(L, '')}\n")


if __name__ == "__main__":
    sys.exit(main())
