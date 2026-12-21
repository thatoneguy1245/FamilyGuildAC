# Level 100 preview: one smooth Overlord-style curve for levels 1-100 (Phase 5)

**Status: prepared for review.** David asked for steeper scaling, so that being 5-10 levels higher makes beating someone almost impossible, and for one smooth XP curve. Nothing in this branch has been applied to Tower.

## The curve

One rule for every level from 1 to 100: **each level is the level before it plus the same percentage.**

`value at level L = level-1 value x (1 + rate) ^ (L - 1)`

| What | Growth every level | 5 levels higher | 10 levels higher | 20 levels higher |
|---|---:|---:|---:|---:|
| XP needed for the next level | **+9.0%** | x1.54 | x2.37 | x5.60 |
| Base health | **+15.0%** | x2.01 | x4.05 | x16.37 |
| Base mana | **+12.0%** | x1.76 | x3.11 | x9.65 |
| Strength, Agility, Stamina, Intellect, Spirit | **+8.0%** | x1.47 | x2.16 | x4.66 |
| **Combined edge** (more health AND more damage from stats) | | **x2.96** | **x8.73** | x76.28 |

Why a 5-10 level gap is brutal: a character 5 levels higher has about 2.0x the base health and 1.5x the base stats, so roughly 3.0x the staying power in a fight. At 10 levels higher it is about 4.0x health and 2.2x stats, roughly 8.7x overall. Gear adds on top of these base values.

The default file `sql/phase5/level100/10_level100_apply.sql` applies this curve. (`12_level100_option_b_full_1_100.sql` is the same file under its older name.) The earlier Option A (stock 1-80, gentle 81-100) is still available as `10_level100_option_a_81_100.sql` but is no longer the default.

## Server limits (checked against AzerothCore playerbots commit 2a2211cd8)

| Value | Database column | Database type | Server code type | Safe maximum | Largest value in this curve | OK? |
|---|---|---|---|---:|---:|---|
| XP | `player_xp_for_level.Experience` | int unsigned | uint32 | 4,294,967,295 | 1,861,473 | yes |
| BaseHP | `player_class_stats.BaseHP` (was `player_classlevelstats.basehp`) | int unsigned | uint32 | 4,294,967,295 | 53,099,391 | yes |
| BaseMana | `player_class_stats.BaseMana` (was `player_classlevelstats.basemana`) | int unsigned | uint32 | 4,294,967,295 | 7,457,345 | yes |
| Strength | `player_class_stats.Strength` (was `player_levelstats`) | int unsigned | read as uint16 | 65,535 | 46,847 | yes |
| Agility | `player_class_stats.Agility` (was `player_levelstats`) | int unsigned | read as uint16 | 65,535 | 46,847 | yes |
| Stamina | `player_class_stats.Stamina` (was `player_levelstats`) | int unsigned | read as uint16 | 65,535 | 44,810 | yes |
| Intellect | `player_class_stats.Intellect` (was `player_levelstats`) | int unsigned | read as uint16 | 65,535 | 46,847 | yes |
| Spirit | `player_class_stats.Spirit` (was `player_levelstats`) | int unsigned | read as uint16 | 65,535 | 46,847 | yes |

Notes:

- The old tables `player_levelstats` and `player_classlevelstats` were merged into `player_class_stats` in 2023. All of these columns are `int unsigned` in the database.

- The server reads the five primary stats with `Get<uint16>()`. A value above 65,535 is not cut down; the read fails and the stat becomes **0**. So primary stats must stay at or below 65,535. At +8.0% per level the largest stat at level 100 is 46,847. +8.5% would reach about 74,000 and break, so +8.0% is the steepest clean rate.

- Health and mana are `uint32` and are computed in floating point, so they have far more room. Base health reaches about 53 million at level 100, well under 4.29 billion.

- Health and mana in game also grow from Stamina and Intellect, including gear. With +8.0% stats, stamina bonuses grow too.

## Milestones

### XP

"XP to next" is the experience needed to go from that level to the next one.

| Level | 1 | 20 | 50 | 80 | 90 |
|---|---:|---:|---:|---:|---:|
| Stock WotLK XP to next | 400 | 20,800 | 120,900 | - | - |
| New curve XP to next | 400 | 2,057 | 27,287 | 362,037 | 857,074 |
| New curve growth vs previous level | - | 9.0% | 9.0% | 9.0% | 9.0% |

| Total XP to reach level | Stock | Old PR #11 curve | New curve |
|---:|---:|---:|---:|
| 20 | 159,100 | 159,100 | 18,407 |
| 50 | 1,921,500 | 1,921,500 | 298,747 |
| 80 | 24,067,200 | 24,067,200 | 4,018,192 |
| 90 | - (cap was 80) | 42,682,800 | 9,518,599 |
| 100 | - (cap was 80) | 70,780,000 | 22,540,066 |

XP grows by exactly +9.0% every level from 1 to 100, with no jumps at 60 or 70. Reaching 100 takes about 22.5 million XP, close to the 24.1 million stock WotLK needed to reach 80. Early levels need less XP than stock, so the early game is faster.

### Base health

| Class | Curve | 1 | 20 | 50 | 80 | 90 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|
| Warrior | Stock (1-80) | 20 | 199 | 1,079 | 8,121 | - | - |
| Warrior | New curve | 20 | 285 | 18,846 | 1,247,841 | 5,048,214 | 20,422,843 |
| Paladin | Stock (1-80) | 28 | 191 | 966 | 6,934 | - | - |
| Paladin | New curve | 28 | 398 | 26,385 | 1,746,978 | 7,067,500 | 28,591,980 |
| Hunter | Stock (1-80) | 46 | 207 | 1,047 | 7,324 | - | - |
| Hunter | New curve | 46 | 655 | 43,346 | 2,870,035 | 11,610,893 | 46,972,538 |
| Rogue | Stock (1-80) | 25 | 233 | 1,068 | 7,604 | - | - |
| Rogue | New curve | 25 | 356 | 23,558 | 1,559,802 | 6,310,268 | 25,528,553 |
| Priest | Stock (1-80) | 52 | 247 | 972 | 6,960 | - | - |
| Priest | New curve | 52 | 740 | 49,000 | 3,244,388 | 13,125,357 | 53,099,391 |
| Death Knight | Stock (1-80) | - | - | - | 8,121 | - | - |
| Death Knight | New curve | - | - | - | 1,247,841 | 5,048,214 | 20,422,843 |
| Shaman | Stock (1-80) | 40 | 193 | 947 | 6,939 | - | - |
| Shaman | New curve | 40 | 569 | 37,692 | 2,495,683 | 10,096,429 | 40,845,685 |
| Mage | Stock (1-80) | 32 | 257 | 955 | 6,963 | - | - |
| Mage | New curve | 32 | 455 | 30,154 | 1,996,546 | 8,077,143 | 32,676,548 |
| Warlock | Stock (1-80) | 23 | 204 | 979 | 7,136 | - | - |
| Warlock | New curve | 23 | 327 | 21,673 | 1,435,018 | 5,805,447 | 23,486,269 |
| Druid | Stock (1-80) | 44 | 243 | 1,038 | 7,417 | - | - |
| Druid | New curve | 44 | 626 | 41,462 | 2,745,251 | 11,106,072 | 44,930,254 |

### Base mana

| Class | Curve | 1 | 20 | 50 | 80 | 90 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|
| Paladin | Stock (1-80) | 60 | 412 | 1,257 | 4,394 | - | - |
| Paladin | New curve | 60 | 517 | 15,482 | 463,847 | 1,440,639 | 4,474,407 |
| Hunter | Stock (1-80) | 65 | 451 | 1,420 | 5,046 | - | - |
| Hunter | New curve | 65 | 560 | 16,772 | 502,501 | 1,560,693 | 4,847,274 |
| Priest | Stock (1-80) | 73 | 377 | 1,166 | 3,863 | - | - |
| Priest | New curve | 73 | 629 | 18,837 | 564,348 | 1,752,778 | 5,443,862 |
| Shaman | Stock (1-80) | 85 | 370 | 1,255 | 4,396 | - | - |
| Shaman | New curve | 85 | 732 | 21,933 | 657,117 | 2,040,906 | 6,338,743 |
| Mage | Stock (1-80) | 100 | 371 | 1,048 | 3,268 | - | - |
| Mage | New curve | 100 | 861 | 25,804 | 773,079 | 2,401,066 | 7,457,345 |
| Warlock | Stock (1-80) | 90 | 383 | 1,163 | 3,856 | - | - |
| Warlock | New curve | 90 | 775 | 23,223 | 695,771 | 2,160,959 | 6,711,611 |
| Druid | Stock (1-80) | 60 | 354 | 1,064 | 3,496 | - | - |
| Druid | New curve | 60 | 517 | 15,482 | 463,847 | 1,440,639 | 4,474,407 |

### Primary stats (Warrior and Mage)

**Warrior**

| Stat | Curve | 1 | 20 | 50 | 80 | 90 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80) | 23 | 47 | 98 | 174 | - | - |
| Strength | New curve | 23 | 99 | 999 | 10,051 | 21,699 | 46,847 |
| Agility | Stock (1-80) | 20 | 35 | 66 | 113 | - | - |
| Agility | New curve | 20 | 86 | 869 | 8,740 | 18,869 | 40,736 |
| Stamina | Stock (1-80) | 22 | 43 | 90 | 159 | - | - |
| Stamina | New curve | 22 | 95 | 955 | 9,614 | 20,756 | 44,810 |
| Intellect | Stock (1-80) | 20 | 22 | 28 | 36 | - | - |
| Intellect | New curve | 20 | 86 | 869 | 8,740 | 18,869 | 40,736 |
| Spirit | Stock (1-80) | 20 | 26 | 39 | 59 | - | - |
| Spirit | New curve | 20 | 86 | 869 | 8,740 | 18,869 | 40,736 |

**Mage**

| Stat | Curve | 1 | 20 | 50 | 80 | 90 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80) | 20 | 22 | 28 | 36 | - | - |
| Strength | New curve | 20 | 86 | 869 | 8,740 | 18,869 | 40,736 |
| Agility | Stock (1-80) | 20 | 24 | 32 | 43 | - | - |
| Agility | New curve | 20 | 86 | 869 | 8,740 | 18,869 | 40,736 |
| Stamina | Stock (1-80) | 20 | 26 | 39 | 59 | - | - |
| Stamina | New curve | 20 | 86 | 869 | 8,740 | 18,869 | 40,736 |
| Intellect | Stock (1-80) | 23 | 48 | 102 | 181 | - | - |
| Intellect | New curve | 23 | 99 | 999 | 10,051 | 21,699 | 46,847 |
| Spirit | Stock (1-80) | 22 | 46 | 98 | 174 | - | - |
| Spirit | New curve | 22 | 95 | 955 | 9,614 | 20,756 | 44,810 |

## Level-gap multipliers

How much stronger a character is than someone 5 or 10 levels lower, using Warrior base values.

| Higher level | vs 5 levels lower: health | stats | vs 10 levels lower: health | stats |
|---:|---:|---:|---:|---:|
| 20 | x2.01 | x1.46 | x4.07 | x2.15 |
| 50 | x2.01 | x1.47 | x4.05 | x2.16 |
| 80 | x2.01 | x1.47 | x4.05 | x2.16 |
| 90 | x2.01 | x1.47 | x4.05 | x2.16 |
| 100 | x2.01 | x1.47 | x4.05 | x2.16 |

For comparison, the previous curves:

| Curve | Health per 5 levels | Health per 10 levels | Stats per 5 levels | Stats per 10 levels |
|---|---:|---:|---:|---:|
| Stock WotLK, around level 70-80 | about x1.35 | about x1.82 | about x1.09 | about x1.20 |
| Old PR #11 curve, 80 to 90 | - | x1.83 | - | x1.20 |
| **New curve** | **x2.01** | **x4.05** | **x1.47** | **x2.16** |

## Proof: the growth is constant every level

Warrior, levels 80 to 86 (growth compared with the level before):

| Value | 80 | 81 | 82 | 83 | 84 | 85 | 86 |
|---|---:|---:|---:|---:|---:|---:|---:|
| BaseHP | 1,247,841 | 1,435,018 | 1,650,270 | 1,897,811 | 2,182,482 | 2,509,855 | 2,886,333 |
| BaseHP growth | - | 15.00% | 15.00% | 15.00% | 15.00% | 15.00% | 15.00% |
| Stamina | 9,614 | 10,383 | 11,214 | 12,111 | 13,080 | 14,126 | 15,256 |
| Stamina growth | - | 8.00% | 8.00% | 8.00% | 8.00% | 8.00% | 8.00% |
| Strength | 10,051 | 10,855 | 11,723 | 12,661 | 13,674 | 14,768 | 15,949 |
| Strength growth | - | 8.00% | 8.00% | 8.00% | 8.00% | 8.00% | 8.00% |

Early levels, Warrior base health 1 to 8 (small whole numbers round a little):

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base health | 20 | 23 | 26 | 30 | 35 | 40 | 46 | 53 |
| Growth | - | 15.0% | 13.0% | 15.4% | 16.7% | 14.3% | 15.0% | 15.2% |

The game stores whole numbers, so at low levels, where values are small (20-50), a single step can look a few percent off. Every stored value is still the exact curve rounded to the nearest whole number, and from about level 20 up the steps match the percentage closely.

## Things to know

- Levels 1-80 change compared with stock WotLK. Level-1 values stay stock. Death Knights start at 55 and follow the Warrior curve.

- Existing characters keep their level, but their stats and the XP needed for the next level change after the server restarts.

- Mobs, quests and gear are NOT rescaled by these tables. With this steeper player curve, stock mobs above level 80 (and even some below) will become much easier for players near or above their level. Mob scaling is a separate follow-up.

- Quest XP rewards come from a client data table indexed by quest level; quests above level 80 may give no XP until that table is extended.

- Talent points keep growing by one per level, so level 100 has 91 points.

- Playerbots and dungeon balance above 80 have not been tested.

## Files

- `tools/phase5/generate_level100.py`: regenerates everything; the percentages are at the top.

- `sql/phase5/level100/10_level100_apply.sql`: the new 1-100 curve (default).

- `sql/phase5/level100/12_level100_option_b_full_1_100.sql`: identical copy of the default file.

- `sql/phase5/level100/10_level100_option_a_81_100.sql`: older gentle Option A (not default).

- `sql/phase5/level100/90_level100_rollback.sql`: restores the stock tables.

- `tools/phase5/verify_level100_clean.sh`: checks on a local database copy; log in `docs/level-100-verification.log`.
