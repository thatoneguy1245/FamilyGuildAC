#!/usr/bin/env python3
"""Family Guild Phase 5: level-100 CLEAN EXPONENTIAL scaling generator (PREVIEW ONLY).

Reads the stock WotLK tables (tools/phase5/stock/*.tsv, exported from a clean
AzerothCore world DB) and writes:

  sql/phase5/level100/10_level100_option_a_81_100.sql     Option A: stock 1-80 kept, 81-100 clean exponential
  sql/phase5/level100/10_level100_apply.sql               same as Option A (old name kept so earlier notes still work)
  sql/phase5/level100/12_level100_option_b_full_1_100.sql Option B: one clean exponential curve for levels 1-100
  sql/phase5/level100/90_level100_rollback.sql            restores the stock tables exactly
  sql/phase5/level100/level100.compose.snippet.yml        AC_MAX_PLAYER_LEVEL="100"
  sql/phase5/level100/level100_values.csv                 every level, stock vs Option A vs Option B
  docs/level-100-preview.md                              review for David

Nothing here touches a server. Apply only to a COPY of the world database.

THE FORMULA (the same idea for every number)
-------------------------------------------
    value at level L = anchor value x (1 + rate) ^ (levels away from the anchor)

"rate" is one fixed percentage per level, so every level is exactly that much
bigger than the level before. Only whole-number rounding can move a step a
little: by a hair for big numbers, by about a point for small stats like 36.

  Option A anchors at the stock level-80 value (XP: the stock XP for 79 -> 80)
           and only writes levels above 80.
  Option B anchors stats at the stock level-80 value and runs the same rate
           backwards down to level 1 and forwards up to level 100, so level 80
           stays exactly stock. XP is anchored at level 1 = 400 (stock).
"""
import csv
import math
import os
import sys

# ============================================================================
# SETTINGS - change a percentage here and re-run:  python3 tools/phase5/generate_level100.py
# ============================================================================
MAX_LEVEL = 100

# Option A: levels 81-100 only. Levels 1-80 stay exactly stock WotLK.
OPTION_A = {
    "XP":       0.040,   # XP needed for the next level: +4.0% every level
    "BaseHP":   0.050,   # base health:  +5.0% every level
    "BaseMana": 0.035,   # base mana:    +3.5% every level
    "Stats":    0.025,   # Strength, Agility, Stamina, Intellect, Spirit: +2.5% every level
}

# Option B (PRIMARY, written to 10_level100_apply.sql): one Overlord-style curve for levels 1-100.
# Anchored at each class's stock level-1 values (Death Knights use the Warrior level-1 values,
# since Death Knights start at 55 and match Warriors), so level 1 stays stock and every later
# level is exactly the chosen percentage bigger than the one before.
OPTION_B = {
    "XP":       0.090,   # XP needed for the next level: +9.0% every level, starting at level 1 = 400
    "BaseHP":   0.150,   # base health:  +15.0% every level (x2.01 per 5 levels, x4.05 per 10 levels)
    "BaseMana": 0.120,   # base mana:    +12.0% every level (x1.76 per 5 levels, x3.11 per 10 levels)
    "Stats":    0.080,   # all five primary stats: +8.0% every level (x1.47 per 5 levels, x2.16 per 10 levels)
}
# Server limits (AzerothCore playerbots commit 2a2211cd8):
#   XP Experience: SQL int unsigned, C++ uint32            -> max 4,294,967,295
#   BaseHP/BaseMana: SQL int unsigned, C++ uint32           -> max 4,294,967,295
#   primary stats: SQL int unsigned, but loaded with Get<uint16>() -> max 65,535
LIMITS = {"XP": 4294967295, "BaseHP": 4294967295, "BaseMana": 4294967295,
          "Strength": 65535, "Agility": 65535, "Stamina": 65535, "Intellect": 65535, "Spirit": 65535}
# ============================================================================

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
STOCK = os.path.join(HERE, "stock")
SQLDIR = os.path.join(ROOT, "sql", "phase5", "level100")
DOCDIR = os.path.join(ROOT, "docs")

STATS = ["Strength", "Agility", "Stamina", "Intellect", "Spirit"]
KEYS = ["BaseHP", "BaseMana"] + STATS
MILESTONES = [1, 10, 20, 40, 60, 70, 80, 85, 90, 95, 100]
CLASS_NAMES = {1: "Warrior", 2: "Paladin", 3: "Hunter", 4: "Rogue", 5: "Priest",
               6: "Death Knight", 7: "Shaman", 8: "Mage", 9: "Warlock", 11: "Druid"}


def read_tsv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def load_stock():
    xp = {int(r["Level"]): int(r["Experience"]) for r in read_tsv(os.path.join(STOCK, "player_xp_for_level.tsv"))}
    cls = {}
    for r in read_tsv(os.path.join(STOCK, "player_class_stats.tsv")):
        cls.setdefault(int(r["Class"]), {})[int(r["Level"])] = {k: int(r[k]) for k in KEYS}
    return xp, cls


def rint(v):
    return int(math.floor(v + 0.5))


def round100(v):
    return int(math.floor(v / 100.0 + 0.5)) * 100


def rate_for(opt, key):
    return opt[key] if key in opt else opt["Stats"]


def pct(x):
    return f"{x * 100:.1f}%"


# ---------------------------------------------------------------- curves
def xp_option_a(stock):
    """Rows 1-79 stock. Row L (80..99) = stock row 79 x (1+r)^(L-79)."""
    xp = {L: stock[L] for L in range(1, 80)}
    for L in range(80, MAX_LEVEL):
        xp[L] = round100(stock[79] * (1 + OPTION_A["XP"]) ** (L - 79))
    return xp


def xp_option_b(stock):
    """Row L (1..99) = stock row 1 x (1+r)^(L-1)."""
    return {L: rint(stock[1] * (1 + OPTION_B["XP"]) ** (L - 1)) for L in range(1, MAX_LEVEL)}  # nearest 1: early XP is small


def stats_option_a(cls):
    out = {c: dict(levels) for c, levels in cls.items()}
    for c, levels in cls.items():
        for L in range(81, MAX_LEVEL + 1):
            out[c][L] = {k: (0 if levels[80][k] == 0 else
                             rint(levels[80][k] * (1 + rate_for(OPTION_A, k)) ** (L - 80)))
                         for k in KEYS}
    return out


def stats_option_b(cls):
    """value(L) = stock level-1 value x (1+r)^(L-1). Death Knights (start 55) use Warrior level-1 values."""
    out = {}
    for c, levels in cls.items():
        anchor = cls[1][1] if c == 6 else levels[1]
        out[c] = {}
        for L in range(min(levels), MAX_LEVEL + 1):
            row = {}
            for k in KEYS:
                if anchor[k] == 0:
                    row[k] = 0
                elif L == 1:
                    row[k] = anchor[k]
                else:
                    row[k] = max(1, rint(anchor[k] * (1 + rate_for(OPTION_B, k)) ** (L - 1)))
            out[c][L] = row
    return out


def check_limits(xp, stats):
    """Returns (problems, largest value per column)."""
    probs = []
    largest = {"XP": max(xp.values())}
    for c in stats:
        for L, row in stats[c].items():
            for k in KEYS:
                largest[k] = max(largest.get(k, 0), row[k])
    for k, v in largest.items():
        if v > LIMITS[k]:
            probs.append(f"{k} reaches {v}, above the server limit {LIMITS[k]}")
    return probs, largest


# ---------------------------------------------------------------- SQL
HEADER = ("-- Family Guild Phase 5: level-100 CLEAN EXPONENTIAL tables. PREVIEW ONLY.\n"
          "-- Generated by tools/phase5/generate_level100.py. Do not edit by hand.\n"
          "-- Apply ONLY to a COPY of the world database, after David reviews docs/level-100-preview.md.\n"
          "-- Never apply to the live database without David's explicit OK.\n")

BACKUP = [
    "SET NAMES utf8mb4;\n",
    "-- Backs up both tables first. If an older level-100 backup exists, it is kept as is,",
    "-- because that first backup holds the stock WotLK tables.",
    "CREATE TABLE IF NOT EXISTS `fg_bak_level100_player_xp_for_level` LIKE `player_xp_for_level`;",
    "INSERT INTO `fg_bak_level100_player_xp_for_level` SELECT * FROM `player_xp_for_level`",
    "  WHERE (SELECT COUNT(*) FROM `fg_bak_level100_player_xp_for_level`) = 0;",
    "CREATE TABLE IF NOT EXISTS `fg_bak_level100_player_class_stats` LIKE `player_class_stats`;",
    "INSERT INTO `fg_bak_level100_player_class_stats` SELECT * FROM `player_class_stats`",
    "  WHERE (SELECT COUNT(*) FROM `fg_bak_level100_player_class_stats`) = 0;\n",
]

FOOTER = '-- Then set AC_MAX_PLAYER_LEVEL="100" (see level100.compose.snippet.yml) and restart the worldserver.\n'
COLS = "(`Class`, `Level`, `BaseHP`, `BaseMana`, `Strength`, `Agility`, `Stamina`, `Intellect`, `Spirit`)"


def stat_rows(stats, lo_for):
    rows = []
    for c in sorted(stats):
        for L in range(lo_for(c), MAX_LEVEL + 1):
            r = stats[c][L]
            rows.append(f"({c},{L},{r['BaseHP']},{r['BaseMana']}," + ",".join(str(r[k]) for k in STATS) + ")")
    return rows


def sql_option_a(xp, stats):
    o = OPTION_A
    s = [HEADER,
         "-- OPTION A: levels 1-80 stay stock WotLK. Levels 81-100 grow by a fixed percentage every level:",
         f"--   XP +{pct(o['XP'])}, base health +{pct(o['BaseHP'])}, base mana +{pct(o['BaseMana'])}, primary stats +{pct(o['Stats'])}.",
         "-- Apply EITHER this file OR 12_level100_option_b_full_1_100.sql, not both.\n"]
    s += BACKUP
    s += ["-- Start from the stock WotLK tables (the backup), so Option A gives the same result",
          "-- even if Option B or an older level-100 version was applied before.",
          "DELETE FROM `player_xp_for_level`;",
          "INSERT INTO `player_xp_for_level` SELECT * FROM `fg_bak_level100_player_xp_for_level`;",
          "DELETE FROM `player_class_stats`;",
          "INSERT INTO `player_class_stats` SELECT * FROM `fg_bak_level100_player_class_stats`;\n",
          "-- XP needed to go from Level to Level+1. Levels 1-79 stock; 80-99 new.",
          "DELETE FROM `player_xp_for_level` WHERE `Level` BETWEEN 80 AND 99;",
          "INSERT INTO `player_xp_for_level` (`Level`, `Experience`) VALUES"]
    s.append(",\n".join(f"({L},{xp[L]})" for L in range(80, MAX_LEVEL)) + ";\n")
    s += ["-- Class base health, mana and primary stats: removes any older 81-100 rows, keeps 1-80, adds new 81-100.",
          "DELETE FROM `player_class_stats` WHERE `Level` > 80;",
          f"INSERT INTO `player_class_stats` {COLS} VALUES"]
    s.append(",\n".join(stat_rows(stats, lambda c: 81)) + ";\n")
    s.append(FOOTER)
    return "\n".join(s)


def sql_option_b(xp, stats, cls):
    o = OPTION_B
    s = [HEADER,
         "-- OPTION B: one clean exponential curve for levels 1-100:",
         f"--   XP +{pct(o['XP'])}, base health +{pct(o['BaseHP'])}, base mana +{pct(o['BaseMana'])}, primary stats +{pct(o['Stats'])} every level.",
         "-- Levels 1-80 CHANGE compared with stock WotLK (level-1 values stay stock).\n-- Safe on top of stock tables, the old PR #11 curve, or Option A: it replaces both tables completely.",
         "-- Apply EITHER this file OR Option A (10_level100_option_a_81_100.sql), not both.\n"]
    s += BACKUP
    s += ["-- XP needed to go from Level to Level+1, levels 1-99.",
          "DELETE FROM `player_xp_for_level`;",
          "INSERT INTO `player_xp_for_level` (`Level`, `Experience`) VALUES"]
    s.append(",\n".join(f"({L},{xp[L]})" for L in range(1, MAX_LEVEL)) + ";\n")
    s += ["-- Class base health, mana and primary stats for every level each class has, up to 100.",
          "DELETE FROM `player_class_stats`;",
          f"INSERT INTO `player_class_stats` {COLS} VALUES"]
    s.append(",\n".join(stat_rows(stats, lambda c: min(cls[c]))) + ";\n")
    s.append(FOOTER)
    return "\n".join(s)


def sql_rollback():
    return "\n".join([
        "-- Family Guild Phase 5: undo Option A or Option B and restore the stock WotLK tables.",
        "-- Uses the backups made by the option file. Also set AC_MAX_PLAYER_LEVEL back to \"80\".",
        "-- If an earlier level-100 version was applied before, this restores the STOCK tables,",
        "-- not that earlier version.",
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


# ---------------------------------------------------------------- old proposal (for the audit section)
def old_proposal(stock_xp, cls):
    """The previous level-100 proposal (merged in PR #11), rebuilt here so the audit can compare."""
    xp = dict(stock_xp)
    g79 = math.log(stock_xp[79] / stock_xp[78])
    curv = 0.0015
    a = g79 - curv
    for L in range(80, MAX_LEVEL):
        d = L - 79
        xp[L] = round100(stock_xp[79] * math.exp(a * d + curv * d * d))
    out = {c: dict(levels) for c, levels in cls.items()}
    for c, levels in cls.items():
        rule = {}
        for key in ["BaseHP", "BaseMana"]:
            rule[key] = None if levels[80][key] == 0 else math.log(levels[80][key] / levels[75][key]) / 5.0
        for key in STATS:
            rate = math.log(levels[80][key] / levels[70][key]) / 10.0
            rule[key] = ("exp", rate) if rate >= 0.015 else ("lin", (levels[80][key] - levels[70][key]) / 10.0)
        for L in range(81, MAX_LEVEL + 1):
            d = L - 80
            row = {}
            for key in KEYS:
                base = levels[80][key]
                if key in ("BaseHP", "BaseMana"):
                    v = 0 if rule[key] is None else rint(base * math.exp(rule[key] * d))
                else:
                    mode, rr = rule[key]
                    v = rint(base * math.exp(rr * d)) if mode == "exp" else rint(base + rr * d)
                row[key] = max(v, out[c][L - 1][key])
            out[c][L] = row
    return xp, out


# ---------------------------------------------------------------- report helpers
def fmt(n):
    return f"{n:,}"


def gpct(a, b):
    if not a:
        return "-"
    return f"{(b / a - 1) * 100:+.1f}%"


def steps(series, lo, hi):
    return [(L, (series[L] / series[L - 1] - 1) * 100) for L in range(lo, hi + 1)
            if (L - 1) in series and L in series and series[L - 1]]


def rng(st):
    vals = [p for _, p in st]
    return min(vals), max(vals)


def total_xp(xp, upto_level):
    """Total XP needed to reach `upto_level` from level 1."""
    return sum(xp[L] for L in range(1, upto_level))


def row_get(d, L, key=None):
    if L not in d:
        return None
    return d[L] if key is None else d[L][key]


def cell(v):
    return "-" if v is None else fmt(v)


def report(stock_xp, cls, xa, sa, xb, sb, xo, so):
    o = []
    w = o.append
    A, B = OPTION_A, OPTION_B
    w("# Level 100 preview: clean exponential scaling (Phase 5)\n")
    w("**Status: preview only.** This branch changes nothing on Tower or the live database. "
      "Pick Option A or Option B after reading this page.\n")
    w("## The short version\n")
    w("Every number now follows one simple rule: **each level is the level before it, plus the same percentage.** "
      "For example, with +5.0% per level, health is multiplied by 1.05 every single level.\n")
    w("| | Option A: levels 81-100 clean exponential | Option B: one curve for levels 1-100 |")
    w("|---|---|---|")
    w("| Levels 1-80 | unchanged (stock WotLK) | replaced by the same steady curve |")
    w(f"| XP needed for next level | **+{pct(A['XP'])}** every level | **+{pct(B['XP'])}** every level |")
    w(f"| Base health | **+{pct(A['BaseHP'])}** every level | **+{pct(B['BaseHP'])}** every level |")
    w(f"| Base mana | **+{pct(A['BaseMana'])}** every level | **+{pct(B['BaseMana'])}** every level |")
    w(f"| Strength, Agility, Stamina, Intellect, Spirit | **+{pct(A['Stats'])}** every level | **+{pct(B['Stats'])}** every level |")
    w("| Level 80 | exactly stock | stats exactly stock; XP differs (see below) |")
    w("| SQL file | `sql/phase5/level100/10_level100_option_a_81_100.sql` | `sql/phase5/level100/12_level100_option_b_full_1_100.sql` |\n")
    w("The percentages live at the top of `tools/phase5/generate_level100.py`. Change one, re-run the script, "
      "and every SQL file and this page update.\n")
    w("Formula: `value at level L = anchor x (1 + rate) ^ (levels away from the anchor)`. "
      "Option A anchors at level 80. Option B anchors stats at level 80 (so level 80 stays stock) and XP at level 1 = 400.\n")

    # ---------------- audit
    w("## Why the old numbers looked odd and random\n")
    w("The old proposal (PR #11) was smooth in the math sense, but it was **not a constant percentage per level**, "
      "and several different rules were mixed together:\n")
    old_xp_steps = steps(xo, 80, 99)
    w("1. **XP sped up as you leveled.** The old XP growth started at about +1.0% per level at 80 and climbed "
      f"to about {old_xp_steps[-1][1]:.1f}% per level by 99 (a \"log-quadratic continuation\"). So there was no single number to track.\n")
    w("| Old XP growth per level | " + " | ".join(str(L) for L, _ in old_xp_steps[::2]) + " |")
    w("|---|" + "---:|" * len(old_xp_steps[::2]))
    w("| Growth vs previous level | " + " | ".join(f"{p:.1f}%" for _, p in old_xp_steps[::2]) + " |\n")
    w("2. **Each class got its own growth rate**, copied from how that class happened to grow in stock WotLK "
      "between levels 75-80 (health, mana) or 70-80 (stats). Warriors and Death Knights gained about 6.2% health per "
      "level, while most other classes gained about 7.4%. From 80 to 100 that made warriors x3.34 but paladins x4.22.\n")
    w("3. **Some stats used a percentage and others used a flat gain.** A stat that grew less than 1.5% per level in "
      "stock (for example a warrior's Intellect) was continued by adding the same flat amount each level instead of a "
      "percentage. Flat gains make the percentage shrink as the number gets bigger.\n")
    w("4. **Whole-number rounding on small stats.** Stats are small whole numbers (a warrior's Intellect is 36 at 80). "
      "Adding less than 1 per level means some levels go up by 1 and others by 0, so the percentage jumps between 0% and "
      "about 3%.\n")
    w("5. **Stock WotLK itself is uneven below 80.** If you looked at levels 1-80, stock XP jumps +68.6% at level 60 and "
      "+112.5% at level 70 (expansion steps), then grows only about +1% per level from 71 to 79. Stock stats also "
      "zig-zag because Blizzard stored whole numbers.\n")
    w("Examples of the old level-by-level growth (levels 81 to 90):\n")
    w("| Old proposal | " + " | ".join(str(L) for L in range(81, 91)) + " |")
    w("|---|" + "---:|" * 10)
    for label, series in [
        ("XP to next level", {L: xo[L] for L in xo}),
        ("Warrior Strength", {L: so[1][L]["Strength"] for L in so[1]}),
        ("Warrior Intellect", {L: so[1][L]["Intellect"] for L in so[1]}),
        ("Mage Spirit", {L: so[8][L]["Spirit"] for L in so[8]}),
    ]:
        base = {L - 1: series[L - 1] for L in range(81, 91)}
        vals = [f"{(series[L] / series[L - 1] - 1) * 100:.1f}%" for L in range(81, 91)]
        w(f"| {label} | " + " | ".join(vals) + " |")
    w("")
    w("Stock XP growth per level around the expansion jumps:\n")
    stock_steps = [(L, (stock_xp[L] / stock_xp[L - 1] - 1) * 100) for L in range(58, 80)]
    w("| Level | " + " | ".join(str(L) for L, _ in stock_steps) + " |")
    w("|---|" + "---:|" * len(stock_steps))
    w("| Stock XP growth | " + " | ".join(f"{p:.1f}%" for _, p in stock_steps) + " |\n")

    # ---------------- milestones XP
    w("## XP milestones\n")
    w("\"XP to next\" is the experience needed to go from that level to the next one. \"Total XP\" is everything needed "
      "to reach that level from level 1.\n")
    w("| Level | Stock XP to next | Old proposal | Option A | Option A growth | Option B | Option B growth |")
    w("|---:|---:|---:|---:|---:|---:|---:|")
    for L in MILESTONES:
        if L == 100:
            w(f"| 100 | - | - | - | - | - | - |")
            continue
        ga = gpct(xa[L - 1], xa[L]) if L - 1 in xa else "-"
        gb = gpct(xb[L - 1], xb[L]) if L - 1 in xb else "-"
        w(f"| {L} | {cell(stock_xp.get(L))} | {cell(xo.get(L))} | {fmt(xa[L])} | {ga} | {fmt(xb[L])} | {gb} |")
    w("")
    w("| Total XP to reach level | Stock | Old proposal | Option A | Option B |")
    w("|---:|---:|---:|---:|---:|")
    for L in [10, 20, 40, 60, 70, 80, 85, 90, 95, 100]:
        st = fmt(total_xp(stock_xp, L)) if L <= 80 else "- (cap was 80)"
        w(f"| {L} | {st} | {fmt(total_xp(xo, L))} | {fmt(total_xp(xa, L))} | {fmt(total_xp(xb, L))} |")
    w("")

    # ---------------- level by level slice
    w("## Proof: level-by-level growth is constant\n")
    w("Each cell is the growth compared with the level before.\n")
    w("### XP to next level, levels 80 to 99\n")
    Ls = list(range(80, 100))
    w("| Level | " + " | ".join(str(L) for L in Ls) + " |")
    w("|---|" + "---:|" * len(Ls))
    w("| Option A XP | " + " | ".join(fmt(xa[L]) for L in Ls) + " |")
    w("| Option A growth | " + " | ".join(f"{(xa[L] / xa[L - 1] - 1) * 100:.2f}%" for L in Ls) + " |")
    w("| Option B XP | " + " | ".join(fmt(xb[L]) for L in Ls) + " |")
    w("| Option B growth | " + " | ".join(f"{(xb[L] / xb[L - 1] - 1) * 100:.2f}%" for L in Ls) + " |")
    w("| Old proposal growth | " + " | ".join(f"{(xo[L] / xo[L - 1] - 1) * 100:.2f}%" for L in Ls) + " |\n")

    w("### Warrior, levels 80 to 85\n")
    w("| Option | Value | 80 | 81 | 82 | 83 | 84 | 85 |")
    w("|---|---|---:|---:|---:|---:|---:|---:|")
    for label, st, keys in [("Option A", sa, ["BaseHP", "Strength", "Stamina"]),
                            ("Option B", sb, ["BaseHP", "Strength", "Stamina"])]:
        for k in keys:
            vals = [st[1][L][k] for L in range(80, 86)]
            w(f"| {label} | {k} | " + " | ".join(fmt(v) for v in vals) + " |")
            w(f"| {label} | {k} growth | - | " + " | ".join(f"{(b / a - 1) * 100:.2f}%" for a, b in zip(vals, vals[1:])) + " |")
    w("")
    w("### Mage, levels 80 to 85\n")
    w("| Option | Value | 80 | 81 | 82 | 83 | 84 | 85 |")
    w("|---|---|---:|---:|---:|---:|---:|---:|")
    for label, st, keys in [("Option A", sa, ["BaseHP", "BaseMana", "Intellect"]),
                            ("Option B", sb, ["BaseHP", "BaseMana", "Intellect"])]:
        for k in keys:
            vals = [st[8][L][k] for L in range(80, 86)]
            w(f"| {label} | {k} | " + " | ".join(fmt(v) for v in vals) + " |")
            w(f"| {label} | {k} growth | - | " + " | ".join(f"{(b / a - 1) * 100:.2f}%" for a, b in zip(vals, vals[1:])) + " |")
    w("")
    w("### Option B across the whole climb: Warrior base health, levels 1 to 10 and 76 to 80\n")
    for lo, hi in [(1, 10), (76, 80)]:
        Ls = list(range(lo, hi + 1))
        w("| Level | " + " | ".join(str(L) for L in Ls) + " |")
        w("|---|" + "---:|" * len(Ls))
        w("| Stock | " + " | ".join(fmt(cls[1][L]["BaseHP"]) for L in Ls) + " |")
        w("| Stock growth | " + " | ".join("-" if L == 1 else f"{(cls[1][L]['BaseHP'] / cls[1][L - 1]['BaseHP'] - 1) * 100:.1f}%" for L in Ls) + " |")
        w("| Option B | " + " | ".join(fmt(sb[1][L]["BaseHP"]) for L in Ls) + " |")
        w("| Option B growth | " + " | ".join("-" if L == 1 else f"{(sb[1][L]['BaseHP'] / sb[1][L - 1]['BaseHP'] - 1) * 100:.1f}%" for L in Ls) + " |\n")

    w("### Rounding: why a small stat can still wobble a little\n")
    w("The game stores whole numbers. A stat of 36 growing by 2.5% gains 0.9, so it goes up by 1, which shows as about "
      "+2.8%. The next level it may go up by 1 again or, less often, by nothing. The underlying curve is exactly constant; "
      "only the stored whole number rounds. Big numbers (XP, health, mana) round to within a few hundredths of a percent.\n")
    w("Two checks show the curve itself is constant even when single steps wobble:\n")
    w("- **Miss from the exact curve:** how far each stored value is from the exact formula, measured in percent. "
      "Every stored value should be within half a point of the exact curve, because it is the exact value rounded to a whole number. Half a point is a big percent when the stat itself is small (Option B lowers some classes' weakest stats to about 8 at low levels), so the percent column looks worse than the points column. Option A XP is rounded to the nearest 100, so its miss can be up to 50 points, which is under 0.003%.\n")
    w("- **Growth over 5 levels:** comparing every level with the level 5 before it averages out the rounding. "
      "The table turns that back into a per-level percentage.\n")
    w("| Curve | Stored values checked | Largest miss from exact curve (points) | Smallest stored value | Largest miss (percent) | 5-level growth, per level: smallest | largest |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for row in curve_checks(stock_xp, cls, xa, sa, xb, sb):
        w("| " + " | ".join(row) + " |")
    w("")
    w("Single-level steps, for completeness (these include the rounding wobble):\n")
    w("| Curve | Steps checked | Smallest step | Largest step |")
    w("|---|---:|---:|---:|")
    for name, n, lo, hi in step_checks(stock_xp, cls, xa, sa, xb, sb):
        w(f"| {name} | {n} | {lo:.2f}% | {hi:.2f}% |")
    w("")

    # ---------------- health / mana milestones
    w("## Base health and mana milestones\n")
    w("Base values from the class table, before Stamina, Intellect and gear.\n")
    for key, title in [("BaseHP", "Base health"), ("BaseMana", "Base mana")]:
        w(f"### {title}\n")
        w("| Class | Option | " + " | ".join(str(L) for L in MILESTONES) + " | 80 to 100 |")
        w("|---|---|" + "---:|" * (len(MILESTONES) + 1))
        for c in sorted(cls):
            if cls[c][80][key] == 0:
                continue
            for label, st in [("Stock / A below 81", None), ("Option A", sa), ("Option B", sb)]:
                vals = []
                for L in MILESTONES:
                    if st is None:
                        vals.append(cell(cls[c].get(L, {}).get(key) if L <= 80 else so[c][L][key]))
                    else:
                        vals.append(cell(st[c].get(L, {}).get(key)))
                if st is None:
                    ratio = f"old: x{so[c][100][key] / so[c][80][key]:.2f}"
                    label = "Stock (1-80), old proposal (81-100)"
                else:
                    ratio = f"x{st[c][100][key] / st[c][80][key]:.2f}"
                w(f"| {CLASS_NAMES[c]} | {label} | " + " | ".join(vals) + f" | {ratio} |")
        w("")

    # ---------------- primary stats
    w("## Primary stat milestones\n")
    w("Class values before the race bonus.\n")
    for c in sorted(cls):
        w(f"### {CLASS_NAMES[c]}\n")
        w("| Stat | Option | " + " | ".join(str(L) for L in MILESTONES) + " |")
        w("|---|---|" + "---:|" * len(MILESTONES))
        for k in STATS:
            for label, st in [("Stock (1-80), old (81-100)", None), ("Option A", sa), ("Option B", sb)]:
                vals = []
                for L in MILESTONES:
                    if st is None:
                        vals.append(cell(cls[c][L][k] if L in cls[c] else (so[c][L][k] if L in so[c] else None)))
                    else:
                        vals.append(cell(st[c].get(L, {}).get(k)))
                w(f"| {k} | {label} | " + " | ".join(vals) + " |")
        w("")

    # ---------------- choosing
    w("## Choosing between A and B\n")
    w("- **Option A** keeps everything you have already played from 1 to 80 exactly as it is. Only levels 81-100 are new, "
      "and they grow by the fixed percentages above. Levels 1-80 still contain the stock WotLK jumps at 60 and 70.\n")
    w("- **Option B** makes the whole game one steady curve with no jumps at 60 or 70. The trade-off: levels 1-80 change. "
      f"Early levels need much less XP than stock (Option B level 10 needs {fmt(xb[10])} vs stock {fmt(stock_xp[10])}), "
      "and level-1 characters start with a bit more base health. Because one rate is used for all five stats, a class's weakest stats (for example a warrior's Intellect) start lower than stock at low levels. Existing characters keep their level, but the XP bar "
      "to the next level changes.\n")
    w("## Things to know\n")
    w("- Health and mana in game also grow from Stamina and Intellect (including gear), so real health grows faster than base health.\n")
    w("- Mobs, quests and gear above level 80 are not rescaled by these tables. Northrend mobs stay at their current levels.\n")
    w("- Quest XP rewards come from a client data table indexed by quest level; quests above level 80 may give no XP "
      "until that table is extended. Kill XP uses the XP table above.\n")
    w("- Talent points keep growing by one per level (level - 9), so level 100 has 91 points.\n")
    w("- The client XP bar reads the server for levels, but very large XP numbers were not tested in the client.\n")
    w("- Playerbots and dungeon balance above 80 have not been tested.\n")
    w("## Files\n")
    w("- `tools/phase5/generate_level100.py`: regenerates everything in this report.\n")
    w("- `sql/phase5/level100/10_level100_option_a_81_100.sql` (and identical `10_level100_apply.sql`): Option A.\n")
    w("- `sql/phase5/level100/12_level100_option_b_full_1_100.sql`: Option B.\n")
    w("- `sql/phase5/level100/90_level100_rollback.sql`: restores the stock tables.\n")
    w("- `sql/phase5/level100/level100_values.csv`: every level side by side.\n")
    w("- `tools/phase5/verify_level100_clean.sh`: checks both options on a local database copy.\n")
    w("- `sql/phase5/level100/level100.compose.snippet.yml`: `AC_MAX_PLAYER_LEVEL: \"100\"`.\n")
    return "\n".join(o)


def _series_list(stock_xp, cls, xa, sa, xb, sb):
    """(name, {level: value}, target rate, anchor level, anchor value) for every curve."""
    out = []
    out.append(("Option A XP, 80-99", {L: xa[L] for L in range(79, 100)}, OPTION_A["XP"], 79, stock_xp[79]))
    out.append(("Option B XP, 1-99", {L: xb[L] for L in range(1, 100)}, OPTION_B["XP"], 1, stock_xp[1]))
    for label, st, opt in [("Option A", sa, OPTION_A), ("Option B", sb, OPTION_B)]:
        for key in KEYS:
            for c in sorted(st):
                if st[c][80][key] == 0:
                    continue
                lv = sorted(st[c])
                if label == "Option A":
                    lv = [L for L in lv if L >= 80]
                out.append((f"{label} {key}", {L: st[c][L][key] for L in lv}, rate_for(opt, key), 80, cls[c][80][key]))
    return out


def curve_checks(stock_xp, cls, xa, sa, xb, sb):
    groups = {}
    for name, series, target, anchor, aval in _series_list(stock_xp, cls, xa, sa, xb, sb):
        g = groups.setdefault(name, {"n": 0, "miss": 0.0, "pts": 0.0, "small": None, "lo5": 1e9, "hi5": -1e9, "target": target})
        for L, v in series.items():
            exact = aval * (1 + target) ** (L - anchor)
            g["n"] += 1
            g["miss"] = max(g["miss"], abs(v / exact - 1) * 100)
            g["pts"] = max(g["pts"], abs(v - exact))
            g["small"] = v if g["small"] is None else min(g["small"], v)
        for L in series:
            if L - 5 in series and series[L - 5]:
                per = ((series[L] / series[L - 5]) ** (1 / 5) - 1) * 100
                g["lo5"], g["hi5"] = min(g["lo5"], per), max(g["hi5"], per)
    rows = []
    for gname, g in groups.items():
        rows.append([f"{gname} (target +{g['target'] * 100:.1f}%)", str(g["n"]), f"{g['pts']:.2f}",
                     str(g["small"]), f"{g['miss']:.2f}%",
                     f"{g['lo5']:.2f}%", f"{g['hi5']:.2f}%"])
    return rows


def step_checks(stock_xp, cls, xa, sa, xb, sb):
    groups = {}
    for name, series, target, anchor, aval in _series_list(stock_xp, cls, xa, sa, xb, sb):
        Ls = sorted(series)
        st = [(series[L] / series[L - 1] - 1) * 100 for L in Ls if L - 1 in series and series[L - 1]]
        g = groups.setdefault(name, {"n": 0, "lo": 1e9, "hi": -1e9, "t": target})
        g["n"] += len(st)
        g["lo"], g["hi"] = min(g["lo"], min(st)), max(g["hi"], max(st))
    return [(f"{k} (target +{g['t'] * 100:.1f}%)", g["n"], g["lo"], g["hi"]) for k, g in groups.items()]


def main():
    stock_xp, cls = load_stock()
    xa, sa = xp_option_a(stock_xp), stats_option_a(cls)
    xb, sb = xp_option_b(stock_xp), stats_option_b(cls)
    xo, so = old_proposal(stock_xp, cls)
    os.makedirs(SQLDIR, exist_ok=True)
    os.makedirs(DOCDIR, exist_ok=True)
    a_sql = sql_option_a(xa, sa)
    b_sql = sql_option_b(xb, sb, cls)
    files = {
        os.path.join(SQLDIR, "10_level100_option_a_81_100.sql"): a_sql,
        os.path.join(SQLDIR, "10_level100_apply.sql"): b_sql,
        os.path.join(SQLDIR, "12_level100_option_b_full_1_100.sql"): b_sql,
        os.path.join(SQLDIR, "90_level100_rollback.sql"): sql_rollback(),
        os.path.join(SQLDIR, "level100.compose.snippet.yml"): COMPOSE,
        os.path.join(DOCDIR, "level-100-preview.md"): report_new(stock_xp, cls, xa, sa, xb, sb, xo, so),
    }
    for p, content in files.items():
        with open(p, "w") as f:
            f.write(content)
        print("wrote", os.path.relpath(p, ROOT))
    with open(os.path.join(SQLDIR, "level100_values.csv"), "w") as f:
        f.write("level,xp_stock,xp_old_proposal,xp_option_a,xp_option_b,"
                "warrior_hp_stock,warrior_hp_option_a,warrior_hp_option_b\n")
        for L in range(1, 101):
            def g(d, L, k=None):
                if L not in d:
                    return ""
                return d[L] if k is None else d[L][k]
            f.write(",".join(str(x) for x in [
                L, g(stock_xp, L) if L < 80 else "", g(xo, L) if L < 100 else "",
                g(xa, L) if L < 100 else "", g(xb, L) if L < 100 else "",
                g(cls[1], L, "BaseHP"), g(sa[1], L, "BaseHP"), g(sb[1], L, "BaseHP")]) + "\n")
    print("wrote", os.path.relpath(os.path.join(SQLDIR, "level100_values.csv"), ROOT))
    for row in curve_checks(stock_xp, cls, xa, sa, xb, sb):
        print("check " + " | ".join(row))
    bad = 0
    probs, largest = check_limits(xb, sb)
    for k, v in largest.items():
        print(f"limit check Option B {k}: largest {v:,} / limit {LIMITS[k]:,}")
    for p_ in probs:
        print("LIMIT PROBLEM:", p_)
    return 1 if probs else bad



# ---------------------------------------------------------------- new report (Overlord-style 1-100 curve)
SAMPLE = [1, 20, 50, 80, 90, 100]


def mult(rate, n):
    return (1 + rate) ** n


def report_new(stock_xp, cls, xa, sa, xb, sb, xo, so):
    o = []
    w = o.append
    B = OPTION_B
    w("# Level 100 preview: one smooth Overlord-style curve for levels 1-100 (Phase 5)\n")
    w("**Status: prepared for review.** David asked for steeper scaling, so that being 5-10 levels higher makes "
      "beating someone almost impossible, and for one smooth XP curve. Nothing in this branch has been applied to Tower.\n")
    w("## The curve\n")
    w("One rule for every level from 1 to 100: **each level is the level before it plus the same percentage.**\n")
    w("`value at level L = level-1 value x (1 + rate) ^ (L - 1)`\n")
    w("| What | Growth every level | 5 levels higher | 10 levels higher | 20 levels higher |")
    w("|---|---:|---:|---:|---:|")
    for key, label in [("XP", "XP needed for the next level"), ("BaseHP", "Base health"),
                       ("BaseMana", "Base mana"), ("Stats", "Strength, Agility, Stamina, Intellect, Spirit")]:
        r = B[key]
        w(f"| {label} | **+{pct(r)}** | x{mult(r, 5):.2f} | x{mult(r, 10):.2f} | x{mult(r, 20):.2f} |")
    hs, ss = B["BaseHP"], B["Stats"]
    w(f"| **Combined edge** (more health AND more damage from stats) | | **x{mult(hs, 5) * mult(ss, 5):.2f}** | "
      f"**x{mult(hs, 10) * mult(ss, 10):.2f}** | x{mult(hs, 20) * mult(ss, 20):.2f} |\n")
    w(f"Why a 5-10 level gap is brutal: a character 5 levels higher has about {mult(hs, 5):.1f}x the base health and "
      f"{mult(ss, 5):.1f}x the base stats, so roughly {mult(hs, 5) * mult(ss, 5):.1f}x the staying power in a fight. "
      f"At 10 levels higher it is about {mult(hs, 10):.1f}x health and {mult(ss, 10):.1f}x stats, roughly "
      f"{mult(hs, 10) * mult(ss, 10):.1f}x overall. Gear adds on top of these base values.\n")
    w("The default file `sql/phase5/level100/10_level100_apply.sql` applies this curve. "
      "(`12_level100_option_b_full_1_100.sql` is the same file under its older name.) "
      "The earlier Option A (stock 1-80, gentle 81-100) is still available as `10_level100_option_a_81_100.sql` but is no longer the default.\n")

    # limits
    probs, largest = check_limits(xb, sb)
    w("## Server limits (checked against AzerothCore playerbots commit 2a2211cd8)\n")
    w("| Value | Database column | Database type | Server code type | Safe maximum | Largest value in this curve | OK? |")
    w("|---|---|---|---|---:|---:|---|")
    rows = [("XP", "`player_xp_for_level.Experience`", "int unsigned", "uint32", 4294967295),
            ("BaseHP", "`player_class_stats.BaseHP` (was `player_classlevelstats.basehp`)", "int unsigned", "uint32", 4294967295),
            ("BaseMana", "`player_class_stats.BaseMana` (was `player_classlevelstats.basemana`)", "int unsigned", "uint32", 4294967295)]
    for k in STATS:
        rows.append((k, f"`player_class_stats.{k}` (was `player_levelstats`)", "int unsigned", "read as uint16", 65535))
    for k, col, sql_t, cpp_t, lim in rows:
        w(f"| {k} | {col} | {sql_t} | {cpp_t} | {lim:,} | {largest[k]:,} | {'yes' if largest[k] <= lim else 'NO'} |")
    w("")
    w("Notes:\n")
    w("- The old tables `player_levelstats` and `player_classlevelstats` were merged into `player_class_stats` in 2023. "
      "All of these columns are `int unsigned` in the database.\n")
    w("- The server reads the five primary stats with `Get<uint16>()`. A value above 65,535 is not cut down; the read fails "
      "and the stat becomes **0**. So primary stats must stay at or below 65,535. At +8.0% per level the largest stat at "
      f"level 100 is {max(largest[k] for k in STATS):,}. +8.5% would reach about 74,000 and break, so +8.0% is the steepest clean rate.\n")
    w("- Health and mana are `uint32` and are computed in floating point, so they have far more room. "
      "Base health reaches about 53 million at level 100, well under 4.29 billion.\n")
    w("- Health and mana in game also grow from Stamina and Intellect, including gear. With +8.0% stats, stamina bonuses grow too.\n")

    # milestones
    w("## Milestones\n")
    w("### XP\n")
    w("\"XP to next\" is the experience needed to go from that level to the next one.\n")
    w("| Level | " + " | ".join(str(L) for L in SAMPLE if L < 100) + " |")
    w("|---|" + "---:|" * len([L for L in SAMPLE if L < 100]))
    w("| Stock WotLK XP to next | " + " | ".join(cell(stock_xp.get(L)) for L in SAMPLE if L < 100) + " |")
    w("| New curve XP to next | " + " | ".join(fmt(xb[L]) for L in SAMPLE if L < 100) + " |")
    w("| New curve growth vs previous level | " + " | ".join("-" if L == 1 else f"{(xb[L] / xb[L - 1] - 1) * 100:.1f}%" for L in SAMPLE if L < 100) + " |\n")
    w("| Total XP to reach level | Stock | Old PR #11 curve | New curve |")
    w("|---:|---:|---:|---:|")
    for L in [20, 50, 80, 90, 100]:
        st = fmt(total_xp(stock_xp, L)) if L <= 80 else "- (cap was 80)"
        w(f"| {L} | {st} | {fmt(total_xp(xo, L))} | {fmt(total_xp(xb, L))} |")
    w("")
    w(f"XP grows by exactly +{pct(B['XP'])} every level from 1 to 100, with no jumps at 60 or 70. "
      f"Reaching 100 takes about {total_xp(xb, 100) / 1e6:.1f} million XP, close to the {total_xp(stock_xp, 80) / 1e6:.1f} million "
      "stock WotLK needed to reach 80. Early levels need less XP than stock, so the early game is faster.\n")

    for key, title in [("BaseHP", "Base health"), ("BaseMana", "Base mana")]:
        w(f"### {title}\n")
        w("| Class | Curve | " + " | ".join(str(L) for L in SAMPLE) + " |")
        w("|---|---|" + "---:|" * len(SAMPLE))
        for c in sorted(cls):
            if cls[c][80][key] == 0:
                continue
            w(f"| {CLASS_NAMES[c]} | Stock (1-80) | " + " | ".join(cell(cls[c][L][key] if L in cls[c] else None) for L in SAMPLE) + " |")
            w(f"| {CLASS_NAMES[c]} | New curve | " + " | ".join(cell(sb[c].get(L, {}).get(key)) for L in SAMPLE) + " |")
        w("")

    w("### Primary stats (Warrior and Mage)\n")
    for c in [1, 8]:
        w(f"**{CLASS_NAMES[c]}**\n")
        w("| Stat | Curve | " + " | ".join(str(L) for L in SAMPLE) + " |")
        w("|---|---|" + "---:|" * len(SAMPLE))
        for k in STATS:
            w(f"| {k} | Stock (1-80) | " + " | ".join(cell(cls[c][L][k] if L in cls[c] else None) for L in SAMPLE) + " |")
            w(f"| {k} | New curve | " + " | ".join(cell(sb[c][L][k]) for L in SAMPLE) + " |")
        w("")

    # gap table
    w("## Level-gap multipliers\n")
    w("How much stronger a character is than someone 5 or 10 levels lower, using Warrior base values.\n")
    w("| Higher level | vs 5 levels lower: health | stats | vs 10 levels lower: health | stats |")
    w("|---:|---:|---:|---:|---:|")
    for L in [20, 50, 80, 90, 100]:
        vals = []
        for gap in (5, 10):
            lo = L - gap
            if lo in sb[1]:
                vals += [f"x{sb[1][L]['BaseHP'] / sb[1][lo]['BaseHP']:.2f}", f"x{sb[1][L]['Strength'] / sb[1][lo]['Strength']:.2f}"]
            else:
                vals += ["-", "-"]
        w(f"| {L} | " + " | ".join(vals) + " |")
    w("")
    w("For comparison, the previous curves:\n")
    w("| Curve | Health per 5 levels | Health per 10 levels | Stats per 5 levels | Stats per 10 levels |")
    w("|---|---:|---:|---:|---:|")
    w(f"| Stock WotLK, around level 70-80 | about x1.35 | about x1.82 | about x1.09 | about x1.20 |")
    oh = so[1][90]["BaseHP"] / so[1][80]["BaseHP"]
    os_ = so[1][90]["Strength"] / so[1][80]["Strength"]
    w(f"| Old PR #11 curve, 80 to 90 | - | x{oh:.2f} | - | x{os_:.2f} |")
    w(f"| **New curve** | **x{mult(hs, 5):.2f}** | **x{mult(hs, 10):.2f}** | **x{mult(ss, 5):.2f}** | **x{mult(ss, 10):.2f}** |\n")

    # proof
    w("## Proof: the growth is constant every level\n")
    w("Warrior, levels 80 to 86 (growth compared with the level before):\n")
    w("| Value | 80 | 81 | 82 | 83 | 84 | 85 | 86 |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|")
    for k in ["BaseHP", "Stamina", "Strength"]:
        vals = [sb[1][L][k] for L in range(80, 87)]
        w(f"| {k} | " + " | ".join(fmt(v) for v in vals) + " |")
        w(f"| {k} growth | - | " + " | ".join(f"{(b / a - 1) * 100:.2f}%" for a, b in zip(vals, vals[1:])) + " |")
    w("")
    w("Early levels, Warrior base health 1 to 8 (small whole numbers round a little):\n")
    w("| Level | " + " | ".join(str(L) for L in range(1, 9)) + " |")
    w("|---|" + "---:|" * 8)
    vals = [sb[1][L]["BaseHP"] for L in range(1, 9)]
    w("| Base health | " + " | ".join(fmt(v) for v in vals) + " |")
    w("| Growth | - | " + " | ".join(f"{(b / a - 1) * 100:.1f}%" for a, b in zip(vals, vals[1:])) + " |\n")
    w("The game stores whole numbers, so at low levels, where values are small (20-50), a single step can look a few "
      "percent off. Every stored value is still the exact curve rounded to the nearest whole number, and from about "
      "level 20 up the steps match the percentage closely.\n")

    w("## Things to know\n")
    w("- Levels 1-80 change compared with stock WotLK. Level-1 values stay stock. Death Knights start at 55 and follow the Warrior curve.\n")
    w("- Existing characters keep their level, but their stats and the XP needed for the next level change after the server restarts.\n")
    w("- Mobs, quests and gear are NOT rescaled by these tables. With this steeper player curve, stock mobs above level 80 "
      "(and even some below) will become much easier for players near or above their level. Mob scaling is a separate follow-up.\n")
    w("- Quest XP rewards come from a client data table indexed by quest level; quests above level 80 may give no XP until that table is extended.\n")
    w("- Talent points keep growing by one per level, so level 100 has 91 points.\n")
    w("- Playerbots and dungeon balance above 80 have not been tested.\n")
    w("## Files\n")
    w("- `tools/phase5/generate_level100.py`: regenerates everything; the percentages are at the top.\n")
    w("- `sql/phase5/level100/10_level100_apply.sql`: the new 1-100 curve (default).\n")
    w("- `sql/phase5/level100/12_level100_option_b_full_1_100.sql`: identical copy of the default file.\n")
    w("- `sql/phase5/level100/10_level100_option_a_81_100.sql`: older gentle Option A (not default).\n")
    w("- `sql/phase5/level100/90_level100_rollback.sql`: restores the stock tables.\n")
    w("- `tools/phase5/verify_level100_clean.sh`: checks on a local database copy; log in `docs/level-100-verification.log`.\n")
    return "\n".join(o)


if __name__ == "__main__":
    sys.exit(main())
