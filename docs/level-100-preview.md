# Level 100 preview: smooth scaling tables (Phase 5)

**Status: preview only. Nothing has been applied to Tower or the live database.**

This shows the exact numbers that `sql/phase5/level100/10_level100_apply.sql` would write, so David can review them before they go on a test copy.

## How to read this

- **XP to next level** is the experience needed to go from that level to the next one. Row 80 is new: it is the XP to go from 80 to 81.
- **Total XP from level 1** adds up every level before it, so you can see the whole climb.
- Health and mana are the *base* values from the class table. Stamina, Intellect and gear add more on top in game.
- Primary stats are class values before the race bonus (AzerothCore adds each race's small bonus on top, the same at every level).

## What changes

| Part | Levels 1-80 | Levels 81-100 |
|---|---|---|
| XP per level | unchanged (stock WotLK) | new, continues the level 71-79 trend and slowly speeds up |
| Base health / mana | unchanged (stock) | new, each class keeps its own level 75-80 growth rate |
| Primary stats | unchanged (stock) | new, each class keeps its own level 70-80 growth |

An optional file, `11_level100_smooth_1_80_optional.sql`, smooths the two big stock XP jumps at levels 60 and 70. It is separate so David can decide on it by itself.

Note on table names: older AzerothCore used `player_levelstats` and `player_classlevelstats`. Current AzerothCore (including the Family Guild build) stores both in `player_class_stats`, with race bonuses in `player_race_stats`, so the SQL targets `player_class_stats`.

## XP milestones

| Level | Stock XP to next | Proposed XP to next | Change vs stock | Proposed total XP from level 1 | Optional smoothed XP to next |
|---:|---:|---:|---:|---:|---:|
| 1 | 400 | 400 | same | 0 | 400 |
| 10 | 7,600 | 7,600 | same | 27,600 | 7,600 |
| 20 | 20,800 | 20,800 | same | 159,100 | 20,800 |
| 40 | 74,300 | 74,300 | same | 977,700 | 74,300 |
| 60 | 290,000 | 290,000 | same | 3,379,400 | 244,900 |
| 80 | - (was level cap) | 1,687,900 | - | 24,067,200 | 1,687,900 |
| 85 | - (was level cap) | 1,857,600 | - | 32,786,700 | 1,857,600 |
| 90 | - (was level cap) | 2,203,700 | - | 42,682,800 | 2,203,700 |
| 95 | - (was level cap) | 2,817,800 | - | 54,794,600 | 2,817,800 |
| 100 | - | - (level cap) | - | 70,780,000 | - |

Proposed XP to next level, every level from 78 to 99:

| Level | 78 | 79 | 80 | 81 | 82 | 83 | 84 | 85 | 86 | 87 | 88 | 89 | 90 | 91 | 92 | 93 | 94 | 95 | 96 | 97 | 98 | 99 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XP | 1,653,900 | 1,670,800 | 1,687,900 | 1,710,200 | 1,738,100 | 1,771,800 | 1,811,500 | 1,857,600 | 1,910,700 | 1,971,200 | 2,039,700 | 2,116,900 | 2,203,700 | 2,300,900 | 2,409,600 | 2,531,000 | 2,666,600 | 2,817,800 | 2,986,600 | 3,175,000 | 3,385,400 | 3,620,600 |
| Growth vs previous level | 1.0% | 1.0% | 1.0% | 1.3% | 1.6% | 1.9% | 2.2% | 2.5% | 2.9% | 3.2% | 3.5% | 3.8% | 4.1% | 4.4% | 4.7% | 5.0% | 5.4% | 5.7% | 6.0% | 6.3% | 6.6% | 6.9% |

Why smoothing 1-80 is optional: the stock curve jumps at level 60 (XP x1.69 vs level 59) and level 70 (x2.13 vs level 69), then barely grows from 71 to 79 (about +1% per level). The optional file replaces levels 56-74 with a smooth bridge.

| Level | 55 | 56 | 57 | 58 | 59 | 60 | 61 | 62 | 63 | 64 | 65 | 66 | 67 | 68 | 69 | 70 | 71 | 72 | 73 | 74 | 75 | 76 | 77 | 78 | 79 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Stock | 148,200 | 154,000 | 159,900 | 165,800 | 172,000 | 290,000 | 317,000 | 349,000 | 386,000 | 428,000 | 475,000 | 527,000 | 585,000 | 648,000 | 717,000 | 1,523,800 | 1,539,600 | 1,555,700 | 1,571,800 | 1,587,900 | 1,604,200 | 1,620,700 | 1,637,400 | 1,653,900 | 1,670,800 |
| Optional smoothed | 148,200 | 157,800 | 171,700 | 190,300 | 214,400 | 244,900 | 282,800 | 329,400 | 385,900 | 453,700 | 533,800 | 626,800 | 732,900 | 851,000 | 978,700 | 1,112,100 | 1,245,100 | 1,370,200 | 1,478,200 | 1,559,300 | 1,604,200 | 1,620,700 | 1,637,400 | 1,653,900 | 1,670,800 |

## Base health and mana milestones

### Base health

| Class | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 | 80 to 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Warrior | 20 | 97 | 199 | 649 | 1,689 | 8,121 | 10,977 | 14,838 | 20,056 | 27,110 | x3.34 |
| Paladin | 28 | 100 | 191 | 621 | 1,381 | 6,934 | 9,936 | 14,238 | 20,402 | 29,235 | x4.22 |
| Hunter | 46 | 109 | 207 | 667 | 1,467 | 7,324 | 10,493 | 15,034 | 21,539 | 30,859 | x4.21 |
| Rogue | 25 | 118 | 233 | 703 | 1,523 | 7,604 | 10,895 | 15,611 | 22,368 | 32,049 | x4.21 |
| Priest | 52 | 137 | 247 | 637 | 1,397 | 6,960 | 9,969 | 14,280 | 20,455 | 29,299 | x4.21 |
| Death Knight | - | - | - | - | 1,689 | 8,121 | 10,977 | 14,838 | 20,056 | 27,110 | x3.34 |
| Shaman | 40 | 107 | 193 | 610 | 1,423 | 6,939 | 9,942 | 14,245 | 20,410 | 29,243 | x4.21 |
| Mage | 32 | 137 | 257 | 630 | 1,370 | 6,963 | 9,974 | 14,287 | 20,465 | 29,314 | x4.21 |
| Warlock | 23 | 108 | 204 | 634 | 1,414 | 7,136 | 10,191 | 14,553 | 20,782 | 29,678 | x4.16 |
| Druid | 44 | 137 | 243 | 683 | 1,483 | 7,417 | 10,628 | 15,230 | 21,824 | 31,273 | x4.22 |

### Base mana

| Class | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 | 80 to 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Warrior | - | - | - | - | - | - | - | - | - | - | - |
| Paladin | 60 | 192 | 412 | 987 | 1,512 | 4,394 | 5,257 | 6,288 | 7,523 | 8,999 | x2.05 |
| Hunter | 65 | 206 | 451 | 1,105 | 1,720 | 5,046 | 6,041 | 7,232 | 8,658 | 10,364 | x2.05 |
| Rogue | - | - | - | - | - | - | - | - | - | - | - |
| Priest | 73 | 212 | 377 | 911 | 1,376 | 3,863 | 4,603 | 5,485 | 6,535 | 7,787 | x2.02 |
| Death Knight | - | - | - | - | - | - | - | - | - | - | - |
| Shaman | 85 | 175 | 370 | 975 | 1,520 | 4,396 | 5,256 | 6,283 | 7,512 | 8,981 | x2.04 |
| Mage | 100 | 196 | 371 | 853 | 1,213 | 3,268 | 3,878 | 4,602 | 5,461 | 6,480 | x1.98 |
| Warlock | 90 | 198 | 383 | 923 | 1,373 | 3,856 | 4,596 | 5,479 | 6,530 | 7,784 | x2.02 |
| Druid | 60 | 150 | 354 | 854 | 1,244 | 3,496 | 4,167 | 4,967 | 5,920 | 7,057 | x2.02 |

## Primary stat milestones

### Warrior

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | 23 | 33 | 47 | 79 | 120 | 174 | 191 | 209 | 229 | 251 |
| Agility | 20 | 26 | 35 | 54 | 80 | 113 | 123 | 133 | 144 | 157 |
| Stamina | 22 | 31 | 43 | 72 | 110 | 159 | 174 | 190 | 208 | 227 |
| Intellect | 20 | 21 | 22 | 26 | 30 | 36 | 38 | 39 | 41 | 42 |
| Spirit | 20 | 23 | 26 | 34 | 45 | 59 | 63 | 67 | 71 | 75 |

Continuation used for Warrior: Strength: exponential, Agility: exponential, Stamina: exponential, Intellect: steady gain per level, Spirit: steady gain per level.

### Paladin

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | 22 | 31 | 42 | 70 | 105 | 151 | 165 | 181 | 198 | 217 |
| Agility | 20 | 25 | 31 | 46 | 65 | 90 | 97 | 105 | 114 | 123 |
| Stamina | 22 | 30 | 41 | 67 | 100 | 143 | 156 | 170 | 186 | 203 |
| Intellect | 20 | 25 | 32 | 49 | 70 | 98 | 106 | 116 | 126 | 137 |
| Spirit | 21 | 27 | 34 | 52 | 75 | 105 | 114 | 124 | 135 | 146 |

Continuation used for Paladin: Strength: exponential, Agility: exponential, Stamina: exponential, Intellect: exponential, Spirit: exponential.

### Hunter

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | 20 | 24 | 29 | 40 | 55 | 74 | 79 | 84 | 89 | 94 |
| Agility | 23 | 34 | 48 | 81 | 125 | 181 | 198 | 217 | 238 | 260 |
| Stamina | 21 | 28 | 38 | 61 | 90 | 128 | 139 | 152 | 165 | 180 |
| Intellect | 20 | 25 | 31 | 46 | 65 | 90 | 97 | 105 | 114 | 123 |
| Spirit | 21 | 26 | 33 | 49 | 70 | 97 | 105 | 113 | 123 | 132 |

Continuation used for Hunter: Strength: steady gain per level, Agility: exponential, Stamina: exponential, Intellect: exponential, Spirit: exponential.

### Rogue

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | 21 | 27 | 35 | 55 | 80 | 113 | 123 | 134 | 147 | 160 |
| Agility | 23 | 35 | 49 | 84 | 130 | 189 | 207 | 226 | 247 | 270 |
| Stamina | 21 | 27 | 34 | 52 | 75 | 105 | 114 | 124 | 135 | 146 |
| Intellect | 20 | 22 | 24 | 29 | 35 | 43 | 45 | 47 | 49 | 51 |
| Spirit | 20 | 23 | 27 | 37 | 50 | 67 | 72 | 76 | 81 | 85 |

Continuation used for Rogue: Strength: exponential, Agility: exponential, Stamina: exponential, Intellect: steady gain per level, Spirit: steady gain per level.

### Priest

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | 20 | 22 | 24 | 29 | 35 | 43 | 45 | 47 | 49 | 51 |
| Agility | 20 | 22 | 25 | 31 | 40 | 51 | 54 | 57 | 60 | 63 |
| Stamina | 20 | 23 | 27 | 37 | 50 | 67 | 72 | 76 | 81 | 85 |
| Intellect | 22 | 33 | 46 | 78 | 120 | 174 | 191 | 209 | 229 | 251 |
| Spirit | 23 | 34 | 48 | 81 | 125 | 181 | 198 | 217 | 238 | 260 |

Continuation used for Priest: Strength: steady gain per level, Agility: steady gain per level, Stamina: steady gain per level, Intellect: exponential, Spirit: exponential.

### Death Knight

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | - | - | - | - | 120 | 175 | 192 | 210 | 230 | 251 |
| Agility | - | - | - | - | 80 | 112 | 122 | 132 | 143 | 156 |
| Stamina | - | - | - | - | 110 | 160 | 175 | 192 | 211 | 232 |
| Intellect | - | - | - | - | 30 | 35 | 37 | 38 | 40 | 41 |
| Spirit | - | - | - | - | 45 | 59 | 63 | 67 | 71 | 75 |

Continuation used for Death Knight: Strength: exponential, Agility: exponential, Stamina: exponential, Intellect: steady gain per level, Spirit: steady gain per level.

### Shaman

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | 21 | 28 | 37 | 58 | 85 | 120 | 130 | 141 | 153 | 166 |
| Agility | 20 | 24 | 29 | 40 | 55 | 74 | 79 | 84 | 89 | 94 |
| Stamina | 21 | 29 | 39 | 63 | 95 | 136 | 149 | 162 | 177 | 194 |
| Intellect | 21 | 28 | 38 | 61 | 90 | 128 | 139 | 152 | 165 | 180 |
| Spirit | 22 | 30 | 41 | 67 | 100 | 143 | 156 | 170 | 186 | 203 |

Continuation used for Shaman: Strength: exponential, Agility: steady gain per level, Stamina: exponential, Intellect: exponential, Spirit: exponential.

### Mage

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | 20 | 21 | 22 | 26 | 30 | 36 | 38 | 39 | 41 | 42 |
| Agility | 20 | 22 | 24 | 29 | 35 | 43 | 45 | 47 | 49 | 51 |
| Stamina | 20 | 23 | 26 | 34 | 45 | 59 | 63 | 67 | 71 | 75 |
| Intellect | 23 | 34 | 48 | 81 | 125 | 181 | 198 | 217 | 238 | 260 |
| Spirit | 22 | 33 | 46 | 78 | 120 | 174 | 191 | 209 | 229 | 251 |

Continuation used for Mage: Strength: steady gain per level, Agility: steady gain per level, Stamina: steady gain per level, Intellect: exponential, Spirit: exponential.

### Warlock

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | 20 | 23 | 26 | 34 | 45 | 59 | 63 | 67 | 71 | 75 |
| Agility | 20 | 23 | 27 | 37 | 50 | 67 | 72 | 76 | 81 | 85 |
| Stamina | 21 | 26 | 32 | 46 | 65 | 89 | 96 | 104 | 113 | 122 |
| Intellect | 22 | 31 | 43 | 72 | 110 | 159 | 174 | 190 | 208 | 227 |
| Spirit | 22 | 32 | 45 | 75 | 115 | 166 | 181 | 198 | 217 | 237 |

Continuation used for Warlock: Strength: steady gain per level, Agility: steady gain per level, Stamina: exponential, Intellect: exponential, Spirit: exponential.

### Druid

| Stat | 1 | 10 | 20 | 40 | 60 | 80 | 85 | 90 | 95 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | 21 | 26 | 32 | 46 | 65 | 89 | 96 | 104 | 113 | 122 |
| Agility | 20 | 24 | 30 | 43 | 60 | 82 | 89 | 96 | 104 | 113 |
| Stamina | 20 | 25 | 32 | 49 | 70 | 98 | 106 | 116 | 126 | 137 |
| Intellect | 22 | 30 | 41 | 67 | 100 | 143 | 156 | 170 | 186 | 203 |
| Spirit | 22 | 31 | 43 | 72 | 110 | 159 | 174 | 190 | 208 | 227 |

Continuation used for Druid: Strength: exponential, Agility: exponential, Stamina: exponential, Intellect: exponential, Spirit: exponential.

## Known limits to check on the test copy

- The 3.3.5a client was built for level 80. The server core allows up to 100 (`MaxPlayerLevel`), but the client's XP bar, talent frame and level-up messages above 80 need an in-game test, and may need a client patch.
- Quest XP rewards come from a client data table indexed by quest level; quests above level 80 may give no XP until that table is extended. Kill XP uses the XP table above.
- Talent points keep growing by one per level (level - 9), so level 100 has 91 points.
- Playerbots and dungeon balance above 80 have not been tested.

## Files

- `tools/phase5/generate_level100.py`: regenerates everything in this report.
- `sql/phase5/level100/10_level100_apply.sql`: the proposal (backs up the stock tables first).
- `sql/phase5/level100/11_level100_smooth_1_80_optional.sql`: optional 1-80 XP smoothing.
- `sql/phase5/level100/90_level100_rollback.sql`: restores the stock tables.
- `sql/phase5/level100/level100.compose.snippet.yml`: `AC_MAX_PLAYER_LEVEL: "100"`.
