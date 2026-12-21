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

# Option B: one curve for levels 1-100 (no WotLK jumps at 60 or 70).
OPTION_B = {
    "XP":       0.090,   # XP needed for the next level: +9.0% every level, starting at level 1 = 400
    "BaseHP":   0.065,   # base health:  +6.5% every level
    "BaseMana": 0.050,   # base mana:    +5.0% every level
    "Stats":    0.020,   # all five primary stats: +2.0% every level
}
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
    out = {}
    for c, levels in cls.items():
        out[c] = {}
        for L in range(min(levels), MAX_LEVEL + 1):
            out[c][L] = {k: (0 if levels[80][k] == 0 else
                             rint(levels[80][k] * (1 + rate_for(OPTION_B, k)) ** (L - 80)))
                         for k in KEYS}
        out[c][80] = dict(levels[80])  # anchor: exactly stock
    return out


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
         "-- Levels 1-80 CHANGE compared with stock WotLK (level-80 stats stay exactly stock).",
         "-- Apply EITHER this file OR Option A, not both.\n"]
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
    files = {
        os.path.join(SQLDIR, "10_level100_option_a_81_100.sql"): a_sql,
        os.path.join(SQLDIR, "10_level100_apply.sql"): a_sql,
        os.path.join(SQLDIR, "12_level100_option_b_full_1_100.sql"): sql_option_b(xb, sb, cls),
        os.path.join(SQLDIR, "90_level100_rollback.sql"): sql_rollback(),
        os.path.join(SQLDIR, "level100.compose.snippet.yml"): COMPOSE,
        os.path.join(DOCDIR, "level-100-preview.md"): report(stock_xp, cls, xa, sa, xb, sb, xo, so),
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
    return bad


if __name__ == "__main__":
    sys.exit(main())
