# Level 100 preview: clean exponential scaling (Phase 5)

**Status: preview only.** This branch changes nothing on Tower or the live database. Pick Option A or Option B after reading this page.

## The short version

Every number now follows one simple rule: **each level is the level before it, plus the same percentage.** For example, with +5.0% per level, health is multiplied by 1.05 every single level.

| | Option A: levels 81-100 clean exponential | Option B: one curve for levels 1-100 |
|---|---|---|
| Levels 1-80 | unchanged (stock WotLK) | replaced by the same steady curve |
| XP needed for next level | **+4.0%** every level | **+9.0%** every level |
| Base health | **+5.0%** every level | **+6.5%** every level |
| Base mana | **+3.5%** every level | **+5.0%** every level |
| Strength, Agility, Stamina, Intellect, Spirit | **+2.5%** every level | **+2.0%** every level |
| Level 80 | exactly stock | stats exactly stock; XP differs (see below) |
| SQL file | `sql/phase5/level100/10_level100_option_a_81_100.sql` | `sql/phase5/level100/12_level100_option_b_full_1_100.sql` |

The percentages live at the top of `tools/phase5/generate_level100.py`. Change one, re-run the script, and every SQL file and this page update.

Formula: `value at level L = anchor x (1 + rate) ^ (levels away from the anchor)`. Option A anchors at level 80. Option B anchors stats at level 80 (so level 80 stays stock) and XP at level 1 = 400.

## Why the old numbers looked odd and random

The old proposal (PR #11) was smooth in the math sense, but it was **not a constant percentage per level**, and several different rules were mixed together:

1. **XP sped up as you leveled.** The old XP growth started at about +1.0% per level at 80 and climbed to about 6.9% per level by 99 (a "log-quadratic continuation"). So there was no single number to track.

| Old XP growth per level | 80 | 82 | 84 | 86 | 88 | 90 | 92 | 94 | 96 | 98 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Growth vs previous level | 1.0% | 1.6% | 2.2% | 2.9% | 3.5% | 4.1% | 4.7% | 5.4% | 6.0% | 6.6% |

2. **Each class got its own growth rate**, copied from how that class happened to grow in stock WotLK between levels 75-80 (health, mana) or 70-80 (stats). Warriors and Death Knights gained about 6.2% health per level, while most other classes gained about 7.4%. From 80 to 100 that made warriors x3.34 but paladins x4.22.

3. **Some stats used a percentage and others used a flat gain.** A stat that grew less than 1.5% per level in stock (for example a warrior's Intellect) was continued by adding the same flat amount each level instead of a percentage. Flat gains make the percentage shrink as the number gets bigger.

4. **Whole-number rounding on small stats.** Stats are small whole numbers (a warrior's Intellect is 36 at 80). Adding less than 1 per level means some levels go up by 1 and others by 0, so the percentage jumps between 0% and about 3%.

5. **Stock WotLK itself is uneven below 80.** If you looked at levels 1-80, stock XP jumps +68.6% at level 60 and +112.5% at level 70 (expansion steps), then grows only about +1% per level from 71 to 79. Stock stats also zig-zag because Blizzard stored whole numbers.

Examples of the old level-by-level growth (levels 81 to 90):

| Old proposal | 81 | 82 | 83 | 84 | 85 | 86 | 87 | 88 | 89 | 90 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XP to next level | 1.3% | 1.6% | 1.9% | 2.2% | 2.5% | 2.9% | 3.2% | 3.5% | 3.8% | 4.1% |
| Warrior Strength | 1.7% | 1.7% | 2.2% | 1.6% | 2.1% | 1.6% | 2.1% | 1.5% | 2.0% | 2.0% |
| Warrior Intellect | 0.0% | 2.8% | 0.0% | 0.0% | 2.7% | 0.0% | 0.0% | 0.0% | 2.6% | 0.0% |
| Mage Spirit | 1.7% | 1.7% | 2.2% | 1.6% | 2.1% | 1.6% | 2.1% | 1.5% | 2.0% | 2.0% |

Stock XP growth per level around the expansion jumps:

| Level | 58 | 59 | 60 | 61 | 62 | 63 | 64 | 65 | 66 | 67 | 68 | 69 | 70 | 71 | 72 | 73 | 74 | 75 | 76 | 77 | 78 | 79 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Stock XP growth | 3.7% | 3.7% | 68.6% | 9.3% | 10.1% | 10.6% | 10.9% | 11.0% | 10.9% | 11.0% | 10.8% | 10.6% | 112.5% | 1.0% | 1.0% | 1.0% | 1.0% | 1.0% | 1.0% | 1.0% | 1.0% | 1.0% |

## XP milestones

"XP to next" is the experience needed to go from that level to the next one. "Total XP" is everything needed to reach that level from level 1.

| Level | Stock XP to next | Old proposal | Option A | Option A growth | Option B | Option B growth |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 400 | 400 | 400 | - | 400 | - |
| 10 | 7,600 | 7,600 | 7,600 | +16.9% | 869 | +9.0% |
| 20 | 20,800 | 20,800 | 20,800 | +7.8% | 2,057 | +9.0% |
| 40 | 74,300 | 74,300 | 74,300 | +5.8% | 11,526 | +9.0% |
| 60 | 290,000 | 290,000 | 290,000 | +68.6% | 64,599 | +9.0% |
| 70 | 1,523,800 | 1,523,800 | 1,523,800 | +112.5% | 152,928 | +9.0% |
| 80 | - | 1,687,900 | 1,737,600 | +4.0% | 362,037 | +9.0% |
| 85 | - | 1,857,600 | 2,114,100 | +4.0% | 557,039 | +9.0% |
| 90 | - | 2,203,700 | 2,572,100 | +4.0% | 857,074 | +9.0% |
| 95 | - | 2,817,800 | 3,129,400 | +4.0% | 1,318,715 | +9.0% |
| 100 | - | - | - | - | - | - |

| Total XP to reach level | Stock | Old proposal | Option A | Option B |
|---:|---:|---:|---:|---:|
| 10 | 27,600 | 27,600 | 27,600 | 5,208 |
| 20 | 159,100 | 159,100 | 159,100 | 18,407 |
| 40 | 977,700 | 977,700 | 977,700 | 123,627 |
| 60 | 3,379,400 | 3,379,400 | 3,379,400 | 713,319 |
| 70 | 8,101,400 | 8,101,400 | 8,101,400 | 1,694,762 |
| 80 | 24,067,200 | 24,067,200 | 24,067,200 | 4,018,192 |
| 85 | - (cap was 80) | 32,786,700 | 33,478,700 | 6,184,881 |
| 90 | - (cap was 80) | 42,682,800 | 44,929,400 | 9,518,599 |
| 95 | - (cap was 80) | 54,794,600 | 58,860,800 | 14,647,940 |
| 100 | - (cap was 80) | 70,780,000 | 75,810,500 | 22,540,066 |

## Proof: level-by-level growth is constant

Each cell is the growth compared with the level before.

### XP to next level, levels 80 to 99

| Level | 80 | 81 | 82 | 83 | 84 | 85 | 86 | 87 | 88 | 89 | 90 | 91 | 92 | 93 | 94 | 95 | 96 | 97 | 98 | 99 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Option A XP | 1,737,600 | 1,807,100 | 1,879,400 | 1,954,600 | 2,032,800 | 2,114,100 | 2,198,700 | 2,286,600 | 2,378,100 | 2,473,200 | 2,572,100 | 2,675,000 | 2,782,000 | 2,893,300 | 3,009,000 | 3,129,400 | 3,254,600 | 3,384,700 | 3,520,100 | 3,660,900 |
| Option A growth | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% | 4.00% |
| Option B XP | 362,037 | 394,621 | 430,137 | 468,849 | 511,045 | 557,039 | 607,173 | 661,818 | 721,382 | 786,306 | 857,074 | 934,211 | 1,018,290 | 1,109,936 | 1,209,830 | 1,318,715 | 1,437,399 | 1,566,765 | 1,707,774 | 1,861,473 |
| Option B growth | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% | 9.00% |
| Old proposal growth | 1.02% | 1.32% | 1.63% | 1.94% | 2.24% | 2.54% | 2.86% | 3.17% | 3.48% | 3.78% | 4.10% | 4.41% | 4.72% | 5.04% | 5.36% | 5.67% | 5.99% | 6.31% | 6.63% | 6.95% |

### Warrior, levels 80 to 85

| Option | Value | 80 | 81 | 82 | 83 | 84 | 85 |
|---|---|---:|---:|---:|---:|---:|---:|
| Option A | BaseHP | 8,121 | 8,527 | 8,953 | 9,401 | 9,871 | 10,365 |
| Option A | BaseHP growth | - | 5.00% | 5.00% | 5.00% | 5.00% | 5.00% |
| Option A | Strength | 174 | 178 | 183 | 187 | 192 | 197 |
| Option A | Strength growth | - | 2.30% | 2.81% | 2.19% | 2.67% | 2.60% |
| Option A | Stamina | 159 | 163 | 167 | 171 | 176 | 180 |
| Option A | Stamina growth | - | 2.52% | 2.45% | 2.40% | 2.92% | 2.27% |
| Option B | BaseHP | 8,121 | 8,649 | 9,211 | 9,810 | 10,447 | 11,126 |
| Option B | BaseHP growth | - | 6.50% | 6.50% | 6.50% | 6.49% | 6.50% |
| Option B | Strength | 174 | 177 | 181 | 185 | 188 | 192 |
| Option B | Strength growth | - | 1.72% | 2.26% | 2.21% | 1.62% | 2.13% |
| Option B | Stamina | 159 | 162 | 165 | 169 | 172 | 176 |
| Option B | Stamina growth | - | 1.89% | 1.85% | 2.42% | 1.78% | 2.33% |

### Mage, levels 80 to 85

| Option | Value | 80 | 81 | 82 | 83 | 84 | 85 |
|---|---|---:|---:|---:|---:|---:|---:|
| Option A | BaseHP | 6,963 | 7,311 | 7,677 | 8,061 | 8,464 | 8,887 |
| Option A | BaseHP growth | - | 5.00% | 5.01% | 5.00% | 5.00% | 5.00% |
| Option A | BaseMana | 3,268 | 3,382 | 3,501 | 3,623 | 3,750 | 3,881 |
| Option A | BaseMana growth | - | 3.49% | 3.52% | 3.48% | 3.51% | 3.49% |
| Option A | Intellect | 181 | 186 | 190 | 195 | 200 | 205 |
| Option A | Intellect growth | - | 2.76% | 2.15% | 2.63% | 2.56% | 2.50% |
| Option B | BaseHP | 6,963 | 7,416 | 7,898 | 8,411 | 8,958 | 9,540 |
| Option B | BaseHP growth | - | 6.51% | 6.50% | 6.50% | 6.50% | 6.50% |
| Option B | BaseMana | 3,268 | 3,431 | 3,603 | 3,783 | 3,972 | 4,171 |
| Option B | BaseMana growth | - | 4.99% | 5.01% | 5.00% | 5.00% | 5.01% |
| Option B | Intellect | 181 | 185 | 188 | 192 | 196 | 200 |
| Option B | Intellect growth | - | 2.21% | 1.62% | 2.13% | 2.08% | 2.04% |

### Option B across the whole climb: Warrior base health, levels 1 to 10 and 76 to 80

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Stock | 20 | 29 | 38 | 47 | 56 | 65 | 74 | 83 | 92 | 97 |
| Stock growth | - | 45.0% | 31.0% | 23.7% | 19.1% | 16.1% | 13.8% | 12.2% | 10.8% | 5.4% |
| Option B | 56 | 60 | 64 | 68 | 72 | 77 | 82 | 87 | 93 | 99 |
| Option B growth | - | 7.1% | 6.7% | 6.2% | 5.9% | 6.9% | 6.5% | 6.1% | 6.9% | 6.5% |

| Level | 76 | 77 | 78 | 79 | 80 |
|---|---:|---:|---:|---:|---:|
| Stock | 6,381 | 6,778 | 7,198 | 7,646 | 8,121 |
| Stock growth | 6.2% | 6.2% | 6.2% | 6.2% | 6.2% |
| Option B | 6,313 | 6,723 | 7,160 | 7,625 | 8,121 |
| Option B growth | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% |

### Rounding: why a small stat can still wobble a little

The game stores whole numbers. A stat of 36 growing by 2.5% gains 0.9, so it goes up by 1, which shows as about +2.8%. The next level it may go up by 1 again or, less often, by nothing. The underlying curve is exactly constant; only the stored whole number rounds. Big numbers (XP, health, mana) round to within a few hundredths of a percent.

Two checks show the curve itself is constant even when single steps wobble:

- **Miss from the exact curve:** how far each stored value is from the exact formula, measured in percent. Every stored value should be within half a point of the exact curve, because it is the exact value rounded to a whole number. Half a point is a big percent when the stat itself is small (Option B lowers some classes' weakest stats to about 8 at low levels), so the percent column looks worse than the points column. Option A XP is rounded to the nearest 100, so its miss can be up to 50 points, which is under 0.003%.

- **Growth over 5 levels:** comparing every level with the level 5 before it averages out the rounding. The table turns that back into a per-level percentage.

| Curve | Stored values checked | Largest miss from exact curve (points) | Smallest stored value | Largest miss (percent) | 5-level growth, per level: smallest | largest |
|---|---:|---:|---:|---:|---:|---:|
| Option A XP, 80-99 (target +4.0%) | 21 | 47.85 | 1670800 | 0.00% | 4.00% | 4.00% |
| Option B XP, 1-99 (target +9.0%) | 99 | 0.49 | 400 | 0.07% | 8.98% | 9.02% |
| Option A BaseHP (target +5.0%) | 210 | 0.50 | 6934 | 0.01% | 5.00% | 5.00% |
| Option A BaseMana (target +3.5%) | 147 | 0.49 | 3268 | 0.01% | 3.50% | 3.50% |
| Option A Strength (target +2.5%) | 210 | 0.49 | 36 | 0.98% | 2.22% | 2.82% |
| Option A Agility (target +2.5%) | 210 | 0.50 | 43 | 0.98% | 2.29% | 2.82% |
| Option A Stamina (target +2.5%) | 210 | 0.50 | 59 | 0.79% | 2.26% | 2.71% |
| Option A Intellect (target +2.5%) | 210 | 0.49 | 35 | 1.01% | 2.18% | 2.82% |
| Option A Spirit (target +2.5%) | 210 | 0.50 | 59 | 0.79% | 2.26% | 2.71% |
| Option B BaseHP (target +6.5%) | 946 | 0.50 | 48 | 0.95% | 6.23% | 6.77% |
| Option B BaseMana (target +5.0%) | 700 | 0.50 | 69 | 0.50% | 4.85% | 5.13% |
| Option B Strength (target +2.0%) | 946 | 0.50 | 8 | 6.22% | 0.00% | 3.40% |
| Option B Agility (target +2.0%) | 946 | 0.50 | 9 | 4.75% | 1.03% | 3.40% |
| Option B Stamina (target +2.0%) | 946 | 0.50 | 12 | 3.25% | 1.09% | 3.13% |
| Option B Intellect (target +2.0%) | 946 | 0.50 | 8 | 6.22% | 0.00% | 3.40% |
| Option B Spirit (target +2.0%) | 946 | 0.50 | 12 | 3.25% | 1.09% | 3.13% |

Single-level steps, for completeness (these include the rounding wobble):

| Curve | Steps checked | Smallest step | Largest step |
|---|---:|---:|---:|
| Option A XP, 80-99 (target +4.0%) | 20 | 4.00% | 4.00% |
| Option B XP, 1-99 (target +9.0%) | 98 | 8.85% | 9.11% |
| Option A BaseHP (target +5.0%) | 200 | 4.99% | 5.01% |
| Option A BaseMana (target +3.5%) | 140 | 3.48% | 3.52% |
| Option A Strength (target +2.5%) | 200 | 1.32% | 4.26% |
| Option A Agility (target +2.5%) | 200 | 1.45% | 4.26% |
| Option A Stamina (target +2.5%) | 200 | 1.32% | 3.53% |
| Option A Intellect (target +2.5%) | 200 | 1.45% | 4.26% |
| Option A Spirit (target +2.5%) | 200 | 1.32% | 3.53% |
| Option B BaseHP (target +6.5%) | 936 | 5.00% | 8.16% |
| Option B BaseMana (target +5.0%) | 693 | 4.11% | 5.80% |
| Option B Strength (target +2.0%) | 936 | 0.00% | 12.50% |
| Option B Agility (target +2.0%) | 936 | 0.00% | 11.11% |
| Option B Stamina (target +2.0%) | 936 | 0.00% | 8.33% |
| Option B Intellect (target +2.0%) | 936 | 0.00% | 12.50% |
| Option B Spirit (target +2.0%) | 936 | 0.00% | 8.33% |

## Base health and mana milestones

Base values from the class table, before Stamina, Intellect and gear.

### Base health

| Class | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 | 80 to 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Warrior | Stock (1-80), old proposal (81-100) | 20 | 97 | 199 | 649 | 1,689 | 4,444 | 8,121 | 10,977 | 14,838 | 20,056 | 27,110 | old: x3.34 |
| Warrior | Option A | 20 | 97 | 199 | 649 | 1,689 | 4,444 | 8,121 | 10,365 | 13,228 | 16,883 | 21,547 | x2.65 |
| Warrior | Option B | 56 | 99 | 186 | 654 | 2,305 | 4,326 | 8,121 | 11,126 | 15,244 | 20,886 | 28,616 | x3.52 |
| Paladin | Stock (1-80), old proposal (81-100) | 28 | 100 | 191 | 621 | 1,381 | 3,377 | 6,934 | 9,936 | 14,238 | 20,402 | 29,235 | old: x4.22 |
| Paladin | Option A | 28 | 100 | 191 | 621 | 1,381 | 3,377 | 6,934 | 8,850 | 11,295 | 14,415 | 18,398 | x2.65 |
| Paladin | Option B | 48 | 84 | 158 | 558 | 1,968 | 3,694 | 6,934 | 9,500 | 13,016 | 17,833 | 24,433 | x3.52 |
| Hunter | Stock (1-80), old proposal (81-100) | 46 | 109 | 207 | 667 | 1,467 | 3,568 | 7,324 | 10,493 | 15,034 | 21,539 | 30,859 | old: x4.21 |
| Hunter | Option A | 46 | 109 | 207 | 667 | 1,467 | 3,568 | 7,324 | 9,347 | 11,930 | 15,226 | 19,433 | x2.65 |
| Hunter | Option B | 51 | 89 | 167 | 590 | 2,079 | 3,902 | 7,324 | 10,035 | 13,748 | 18,836 | 25,807 | x3.52 |
| Rogue | Stock (1-80), old proposal (81-100) | 25 | 118 | 233 | 703 | 1,523 | 3,704 | 7,604 | 10,895 | 15,611 | 22,368 | 32,049 | old: x4.21 |
| Rogue | Option A | 25 | 118 | 233 | 703 | 1,523 | 3,704 | 7,604 | 9,705 | 12,386 | 15,808 | 20,176 | x2.65 |
| Rogue | Option B | 53 | 93 | 174 | 612 | 2,158 | 4,051 | 7,604 | 10,418 | 14,274 | 19,556 | 26,794 | x3.52 |
| Priest | Stock (1-80), old proposal (81-100) | 52 | 137 | 247 | 637 | 1,397 | 3,391 | 6,960 | 9,969 | 14,280 | 20,455 | 29,299 | old: x4.21 |
| Priest | Option A | 52 | 137 | 247 | 637 | 1,397 | 3,391 | 6,960 | 8,883 | 11,337 | 14,469 | 18,467 | x2.65 |
| Priest | Option B | 48 | 85 | 159 | 561 | 1,975 | 3,708 | 6,960 | 9,536 | 13,065 | 17,900 | 24,525 | x3.52 |
| Death Knight | Stock (1-80), old proposal (81-100) | - | - | - | - | 1,689 | 4,444 | 8,121 | 10,977 | 14,838 | 20,056 | 27,110 | old: x3.34 |
| Death Knight | Option A | - | - | - | - | 1,689 | 4,444 | 8,121 | 10,365 | 13,228 | 16,883 | 21,547 | x2.65 |
| Death Knight | Option B | - | - | - | - | 2,305 | 4,326 | 8,121 | 11,126 | 15,244 | 20,886 | 28,616 | x3.52 |
| Shaman | Stock (1-80), old proposal (81-100) | 40 | 107 | 193 | 610 | 1,423 | 3,380 | 6,939 | 9,942 | 14,245 | 20,410 | 29,243 | old: x4.21 |
| Shaman | Option A | 40 | 107 | 193 | 610 | 1,423 | 3,380 | 6,939 | 8,856 | 11,303 | 14,426 | 18,411 | x2.65 |
| Shaman | Option B | 48 | 84 | 159 | 559 | 1,969 | 3,697 | 6,939 | 9,507 | 13,025 | 17,846 | 24,451 | x3.52 |
| Mage | Stock (1-80), old proposal (81-100) | 32 | 137 | 257 | 630 | 1,370 | 3,393 | 6,963 | 9,974 | 14,287 | 20,465 | 29,314 | old: x4.21 |
| Mage | Option A | 32 | 137 | 257 | 630 | 1,370 | 3,393 | 6,963 | 8,887 | 11,342 | 14,476 | 18,475 | x2.65 |
| Mage | Option B | 48 | 85 | 159 | 561 | 1,976 | 3,709 | 6,963 | 9,540 | 13,071 | 17,908 | 24,535 | x3.52 |
| Warlock | Stock (1-80), old proposal (81-100) | 23 | 108 | 204 | 634 | 1,414 | 3,490 | 7,136 | 10,191 | 14,553 | 20,782 | 29,678 | old: x4.16 |
| Warlock | Option A | 23 | 108 | 204 | 634 | 1,414 | 3,490 | 7,136 | 9,108 | 11,624 | 14,835 | 18,934 | x2.65 |
| Warlock | Option B | 49 | 87 | 163 | 575 | 2,025 | 3,802 | 7,136 | 9,777 | 13,395 | 18,353 | 25,145 | x3.52 |
| Druid | Stock (1-80), old proposal (81-100) | 44 | 137 | 243 | 683 | 1,483 | 3,614 | 7,417 | 10,628 | 15,230 | 21,824 | 31,273 | old: x4.22 |
| Druid | Option A | 44 | 137 | 243 | 683 | 1,483 | 3,614 | 7,417 | 9,466 | 12,082 | 15,419 | 19,680 | x2.65 |
| Druid | Option B | 51 | 90 | 170 | 597 | 2,105 | 3,951 | 7,417 | 10,162 | 13,923 | 19,075 | 26,135 | x3.52 |

### Base mana

| Class | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 | 80 to 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Paladin | Stock (1-80), old proposal (81-100) | 60 | 192 | 412 | 987 | 1,512 | 2,953 | 4,394 | 5,257 | 6,288 | 7,523 | 8,999 | old: x2.05 |
| Paladin | Option A | 60 | 192 | 412 | 987 | 1,512 | 2,953 | 4,394 | 5,219 | 6,198 | 7,361 | 8,743 | x1.99 |
| Paladin | Option B | 93 | 144 | 235 | 624 | 1,656 | 2,698 | 4,394 | 5,608 | 7,157 | 9,135 | 11,659 | x2.65 |
| Hunter | Stock (1-80), old proposal (81-100) | 65 | 206 | 451 | 1,105 | 1,720 | 3,383 | 5,046 | 6,041 | 7,232 | 8,658 | 10,364 | old: x2.05 |
| Hunter | Option A | 65 | 206 | 451 | 1,105 | 1,720 | 3,383 | 5,046 | 5,993 | 7,118 | 8,454 | 10,040 | x1.99 |
| Hunter | Option B | 107 | 166 | 270 | 717 | 1,902 | 3,098 | 5,046 | 6,440 | 8,219 | 10,490 | 13,389 | x2.65 |
| Priest | Stock (1-80), old proposal (81-100) | 73 | 212 | 377 | 911 | 1,376 | 2,620 | 3,863 | 4,603 | 5,485 | 6,535 | 7,787 | old: x2.02 |
| Priest | Option A | 73 | 212 | 377 | 911 | 1,376 | 2,620 | 3,863 | 4,588 | 5,449 | 6,472 | 7,687 | x1.99 |
| Priest | Option B | 82 | 127 | 207 | 549 | 1,456 | 2,372 | 3,863 | 4,930 | 6,292 | 8,031 | 10,250 | x2.65 |
| Shaman | Stock (1-80), old proposal (81-100) | 85 | 175 | 370 | 975 | 1,520 | 2,958 | 4,396 | 5,256 | 6,283 | 7,512 | 8,981 | old: x2.04 |
| Shaman | Option A | 85 | 175 | 370 | 975 | 1,520 | 2,958 | 4,396 | 5,221 | 6,201 | 7,365 | 8,747 | x1.99 |
| Shaman | Option B | 93 | 144 | 235 | 624 | 1,657 | 2,699 | 4,396 | 5,611 | 7,161 | 9,139 | 11,664 | x2.65 |
| Mage | Stock (1-80), old proposal (81-100) | 100 | 196 | 371 | 853 | 1,213 | 2,241 | 3,268 | 3,878 | 4,602 | 5,461 | 6,480 | old: x1.98 |
| Mage | Option A | 100 | 196 | 371 | 853 | 1,213 | 2,241 | 3,268 | 3,881 | 4,610 | 5,475 | 6,503 | x1.99 |
| Mage | Option B | 69 | 107 | 175 | 464 | 1,232 | 2,006 | 3,268 | 4,171 | 5,323 | 6,794 | 8,671 | x2.65 |
| Warlock | Stock (1-80), old proposal (81-100) | 90 | 198 | 383 | 923 | 1,373 | 2,615 | 3,856 | 4,596 | 5,479 | 6,530 | 7,784 | old: x2.02 |
| Warlock | Option A | 90 | 198 | 383 | 923 | 1,373 | 2,615 | 3,856 | 4,580 | 5,439 | 6,460 | 7,673 | x1.99 |
| Warlock | Option B | 82 | 127 | 206 | 548 | 1,453 | 2,367 | 3,856 | 4,921 | 6,281 | 8,016 | 10,231 | x2.65 |
| Druid | Stock (1-80), old proposal (81-100) | 60 | 150 | 354 | 854 | 1,244 | 2,370 | 3,496 | 4,167 | 4,967 | 5,920 | 7,057 | old: x2.02 |
| Druid | Option A | 60 | 150 | 354 | 854 | 1,244 | 2,370 | 3,496 | 4,152 | 4,931 | 5,857 | 6,956 | x1.99 |
| Druid | Option B | 74 | 115 | 187 | 497 | 1,318 | 2,146 | 3,496 | 4,462 | 5,695 | 7,268 | 9,276 | x2.65 |

## Primary stat milestones

Class values before the race bonus.

### Warrior

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | 23 | 33 | 47 | 79 | 120 | 145 | 174 | 191 | 209 | 229 | 251 |
| Strength | Option A | 23 | 33 | 47 | 79 | 120 | 145 | 174 | 197 | 223 | 252 | 285 |
| Strength | Option B | 36 | 44 | 53 | 79 | 117 | 143 | 174 | 192 | 212 | 234 | 259 |
| Agility | Stock (1-80), old (81-100) | 20 | 26 | 35 | 54 | 80 | 96 | 113 | 123 | 133 | 144 | 157 |
| Agility | Option A | 20 | 26 | 35 | 54 | 80 | 96 | 113 | 128 | 145 | 164 | 185 |
| Agility | Option B | 24 | 28 | 34 | 51 | 76 | 93 | 113 | 125 | 138 | 152 | 168 |
| Stamina | Stock (1-80), old (81-100) | 22 | 31 | 43 | 72 | 110 | 133 | 159 | 174 | 190 | 208 | 227 |
| Stamina | Option A | 22 | 31 | 43 | 72 | 110 | 133 | 159 | 180 | 204 | 230 | 261 |
| Stamina | Option B | 33 | 40 | 48 | 72 | 107 | 130 | 159 | 176 | 194 | 214 | 236 |
| Intellect | Stock (1-80), old (81-100) | 20 | 21 | 22 | 26 | 30 | 33 | 36 | 38 | 39 | 41 | 42 |
| Intellect | Option A | 20 | 21 | 22 | 26 | 30 | 33 | 36 | 41 | 46 | 52 | 59 |
| Intellect | Option B | 8 | 9 | 11 | 16 | 24 | 30 | 36 | 40 | 44 | 48 | 53 |
| Spirit | Stock (1-80), old (81-100) | 20 | 23 | 26 | 34 | 45 | 51 | 59 | 63 | 67 | 71 | 75 |
| Spirit | Option A | 20 | 23 | 26 | 34 | 45 | 51 | 59 | 67 | 76 | 85 | 97 |
| Spirit | Option B | 12 | 15 | 18 | 27 | 40 | 48 | 59 | 65 | 72 | 79 | 88 |

### Paladin

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | 22 | 31 | 42 | 70 | 105 | 126 | 151 | 165 | 181 | 198 | 217 |
| Strength | Option A | 22 | 31 | 42 | 70 | 105 | 126 | 151 | 171 | 193 | 219 | 247 |
| Strength | Option B | 32 | 38 | 46 | 68 | 102 | 124 | 151 | 167 | 184 | 203 | 224 |
| Agility | Stock (1-80), old (81-100) | 20 | 25 | 31 | 46 | 65 | 77 | 90 | 97 | 105 | 114 | 123 |
| Agility | Option A | 20 | 25 | 31 | 46 | 65 | 77 | 90 | 102 | 115 | 130 | 147 |
| Agility | Option B | 19 | 23 | 27 | 41 | 61 | 74 | 90 | 99 | 110 | 121 | 134 |
| Stamina | Stock (1-80), old (81-100) | 22 | 30 | 41 | 67 | 100 | 120 | 143 | 156 | 170 | 186 | 203 |
| Stamina | Option A | 22 | 30 | 41 | 67 | 100 | 120 | 143 | 162 | 183 | 207 | 234 |
| Stamina | Option B | 30 | 36 | 44 | 65 | 96 | 117 | 143 | 158 | 174 | 192 | 212 |
| Intellect | Stock (1-80), old (81-100) | 20 | 25 | 32 | 49 | 70 | 83 | 98 | 106 | 116 | 126 | 137 |
| Intellect | Option A | 20 | 25 | 32 | 49 | 70 | 83 | 98 | 111 | 125 | 142 | 161 |
| Intellect | Option B | 21 | 25 | 30 | 44 | 66 | 80 | 98 | 108 | 119 | 132 | 146 |
| Spirit | Stock (1-80), old (81-100) | 21 | 27 | 34 | 52 | 75 | 89 | 105 | 114 | 124 | 135 | 146 |
| Spirit | Option A | 21 | 27 | 34 | 52 | 75 | 89 | 105 | 119 | 134 | 152 | 172 |
| Spirit | Option B | 22 | 26 | 32 | 48 | 71 | 86 | 105 | 116 | 128 | 141 | 156 |

### Hunter

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | 20 | 24 | 29 | 40 | 55 | 64 | 74 | 79 | 84 | 89 | 94 |
| Strength | Option A | 20 | 24 | 29 | 40 | 55 | 64 | 74 | 84 | 95 | 107 | 121 |
| Strength | Option B | 15 | 19 | 23 | 34 | 50 | 61 | 74 | 82 | 90 | 100 | 110 |
| Agility | Stock (1-80), old (81-100) | 23 | 34 | 48 | 81 | 125 | 151 | 181 | 198 | 217 | 238 | 260 |
| Agility | Option A | 23 | 34 | 48 | 81 | 125 | 151 | 181 | 205 | 232 | 262 | 297 |
| Agility | Option B | 38 | 45 | 55 | 82 | 122 | 148 | 181 | 200 | 221 | 244 | 269 |
| Stamina | Stock (1-80), old (81-100) | 21 | 28 | 38 | 61 | 90 | 108 | 128 | 139 | 152 | 165 | 180 |
| Stamina | Option A | 21 | 28 | 38 | 61 | 90 | 108 | 128 | 145 | 164 | 185 | 210 |
| Stamina | Option B | 27 | 32 | 39 | 58 | 86 | 105 | 128 | 141 | 156 | 172 | 190 |
| Intellect | Stock (1-80), old (81-100) | 20 | 25 | 31 | 46 | 65 | 77 | 90 | 97 | 105 | 114 | 123 |
| Intellect | Option A | 20 | 25 | 31 | 46 | 65 | 77 | 90 | 102 | 115 | 130 | 147 |
| Intellect | Option B | 19 | 23 | 27 | 41 | 61 | 74 | 90 | 99 | 110 | 121 | 134 |
| Spirit | Stock (1-80), old (81-100) | 21 | 26 | 33 | 49 | 70 | 83 | 97 | 105 | 113 | 123 | 132 |
| Spirit | Option A | 21 | 26 | 33 | 49 | 70 | 83 | 97 | 110 | 124 | 140 | 159 |
| Spirit | Option B | 20 | 24 | 30 | 44 | 65 | 80 | 97 | 107 | 118 | 131 | 144 |

### Rogue

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | 21 | 27 | 35 | 55 | 80 | 95 | 113 | 123 | 134 | 147 | 160 |
| Strength | Option A | 21 | 27 | 35 | 55 | 80 | 95 | 113 | 128 | 145 | 164 | 185 |
| Strength | Option B | 24 | 28 | 34 | 51 | 76 | 93 | 113 | 125 | 138 | 152 | 168 |
| Agility | Stock (1-80), old (81-100) | 23 | 35 | 49 | 84 | 130 | 158 | 189 | 207 | 226 | 247 | 270 |
| Agility | Option A | 23 | 35 | 49 | 84 | 130 | 158 | 189 | 214 | 242 | 274 | 310 |
| Agility | Option B | 40 | 47 | 58 | 86 | 127 | 155 | 189 | 209 | 230 | 254 | 281 |
| Stamina | Stock (1-80), old (81-100) | 21 | 27 | 34 | 52 | 75 | 89 | 105 | 114 | 124 | 135 | 146 |
| Stamina | Option A | 21 | 27 | 34 | 52 | 75 | 89 | 105 | 119 | 134 | 152 | 172 |
| Stamina | Option B | 22 | 26 | 32 | 48 | 71 | 86 | 105 | 116 | 128 | 141 | 156 |
| Intellect | Stock (1-80), old (81-100) | 20 | 22 | 24 | 29 | 35 | 39 | 43 | 45 | 47 | 49 | 51 |
| Intellect | Option A | 20 | 22 | 24 | 29 | 35 | 39 | 43 | 49 | 55 | 62 | 70 |
| Intellect | Option B | 9 | 11 | 13 | 19 | 29 | 35 | 43 | 47 | 52 | 58 | 64 |
| Spirit | Stock (1-80), old (81-100) | 20 | 23 | 27 | 37 | 50 | 58 | 67 | 72 | 76 | 81 | 85 |
| Spirit | Option A | 20 | 23 | 27 | 37 | 50 | 58 | 67 | 76 | 86 | 97 | 110 |
| Spirit | Option B | 14 | 17 | 20 | 30 | 45 | 55 | 67 | 74 | 82 | 90 | 100 |

### Priest

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | 20 | 22 | 24 | 29 | 35 | 39 | 43 | 45 | 47 | 49 | 51 |
| Strength | Option A | 20 | 22 | 24 | 29 | 35 | 39 | 43 | 49 | 55 | 62 | 70 |
| Strength | Option B | 9 | 11 | 13 | 19 | 29 | 35 | 43 | 47 | 52 | 58 | 64 |
| Agility | Stock (1-80), old (81-100) | 20 | 22 | 25 | 31 | 40 | 45 | 51 | 54 | 57 | 60 | 63 |
| Agility | Option A | 20 | 22 | 25 | 31 | 40 | 45 | 51 | 58 | 65 | 74 | 84 |
| Agility | Option B | 11 | 13 | 16 | 23 | 34 | 42 | 51 | 56 | 62 | 69 | 76 |
| Stamina | Stock (1-80), old (81-100) | 20 | 23 | 27 | 37 | 50 | 58 | 67 | 72 | 76 | 81 | 85 |
| Stamina | Option A | 20 | 23 | 27 | 37 | 50 | 58 | 67 | 76 | 86 | 97 | 110 |
| Stamina | Option B | 14 | 17 | 20 | 30 | 45 | 55 | 67 | 74 | 82 | 90 | 100 |
| Intellect | Stock (1-80), old (81-100) | 22 | 33 | 46 | 78 | 120 | 145 | 174 | 191 | 209 | 229 | 251 |
| Intellect | Option A | 22 | 33 | 46 | 78 | 120 | 145 | 174 | 197 | 223 | 252 | 285 |
| Intellect | Option B | 36 | 44 | 53 | 79 | 117 | 143 | 174 | 192 | 212 | 234 | 259 |
| Spirit | Stock (1-80), old (81-100) | 23 | 34 | 48 | 81 | 125 | 151 | 181 | 198 | 217 | 238 | 260 |
| Spirit | Option A | 23 | 34 | 48 | 81 | 125 | 151 | 181 | 205 | 232 | 262 | 297 |
| Spirit | Option B | 38 | 45 | 55 | 82 | 122 | 148 | 181 | 200 | 221 | 244 | 269 |

### Death Knight

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | - | - | - | - | 120 | 146 | 175 | 192 | 210 | 230 | 251 |
| Strength | Option A | - | - | - | - | 120 | 146 | 175 | 198 | 224 | 253 | 287 |
| Strength | Option B | - | - | - | - | 118 | 144 | 175 | 193 | 213 | 236 | 260 |
| Agility | Stock (1-80), old (81-100) | - | - | - | - | 80 | 95 | 112 | 122 | 132 | 143 | 156 |
| Agility | Option A | - | - | - | - | 80 | 95 | 112 | 127 | 143 | 162 | 184 |
| Agility | Option B | - | - | - | - | 75 | 92 | 112 | 124 | 137 | 151 | 166 |
| Stamina | Stock (1-80), old (81-100) | - | - | - | - | 110 | 133 | 160 | 175 | 192 | 211 | 232 |
| Stamina | Option A | - | - | - | - | 110 | 133 | 160 | 181 | 205 | 232 | 262 |
| Stamina | Option B | - | - | - | - | 108 | 131 | 160 | 177 | 195 | 215 | 238 |
| Intellect | Stock (1-80), old (81-100) | - | - | - | - | 30 | 32 | 35 | 37 | 38 | 40 | 41 |
| Intellect | Option A | - | - | - | - | 30 | 32 | 35 | 40 | 45 | 51 | 57 |
| Intellect | Option B | - | - | - | - | 24 | 29 | 35 | 39 | 43 | 47 | 52 |
| Spirit | Stock (1-80), old (81-100) | - | - | - | - | 45 | 51 | 59 | 63 | 67 | 71 | 75 |
| Spirit | Option A | - | - | - | - | 45 | 51 | 59 | 67 | 76 | 85 | 97 |
| Spirit | Option B | - | - | - | - | 40 | 48 | 59 | 65 | 72 | 79 | 88 |

### Shaman

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | 21 | 28 | 37 | 58 | 85 | 102 | 120 | 130 | 141 | 153 | 166 |
| Strength | Option A | 21 | 28 | 37 | 58 | 85 | 102 | 120 | 136 | 154 | 174 | 197 |
| Strength | Option B | 25 | 30 | 37 | 54 | 81 | 98 | 120 | 132 | 146 | 162 | 178 |
| Agility | Stock (1-80), old (81-100) | 20 | 24 | 29 | 40 | 55 | 64 | 74 | 79 | 84 | 89 | 94 |
| Agility | Option A | 20 | 24 | 29 | 40 | 55 | 64 | 74 | 84 | 95 | 107 | 121 |
| Agility | Option B | 15 | 19 | 23 | 34 | 50 | 61 | 74 | 82 | 90 | 100 | 110 |
| Stamina | Stock (1-80), old (81-100) | 21 | 29 | 39 | 63 | 95 | 114 | 136 | 149 | 162 | 177 | 194 |
| Stamina | Option A | 21 | 29 | 39 | 63 | 95 | 114 | 136 | 154 | 174 | 197 | 223 |
| Stamina | Option B | 28 | 34 | 41 | 62 | 92 | 112 | 136 | 150 | 166 | 183 | 202 |
| Intellect | Stock (1-80), old (81-100) | 21 | 28 | 38 | 61 | 90 | 108 | 128 | 139 | 152 | 165 | 180 |
| Intellect | Option A | 21 | 28 | 38 | 61 | 90 | 108 | 128 | 145 | 164 | 185 | 210 |
| Intellect | Option B | 27 | 32 | 39 | 58 | 86 | 105 | 128 | 141 | 156 | 172 | 190 |
| Spirit | Stock (1-80), old (81-100) | 22 | 30 | 41 | 67 | 100 | 120 | 143 | 156 | 170 | 186 | 203 |
| Spirit | Option A | 22 | 30 | 41 | 67 | 100 | 120 | 143 | 162 | 183 | 207 | 234 |
| Spirit | Option B | 30 | 36 | 44 | 65 | 96 | 117 | 143 | 158 | 174 | 192 | 212 |

### Mage

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | 20 | 21 | 22 | 26 | 30 | 33 | 36 | 38 | 39 | 41 | 42 |
| Strength | Option A | 20 | 21 | 22 | 26 | 30 | 33 | 36 | 41 | 46 | 52 | 59 |
| Strength | Option B | 8 | 9 | 11 | 16 | 24 | 30 | 36 | 40 | 44 | 48 | 53 |
| Agility | Stock (1-80), old (81-100) | 20 | 22 | 24 | 29 | 35 | 39 | 43 | 45 | 47 | 49 | 51 |
| Agility | Option A | 20 | 22 | 24 | 29 | 35 | 39 | 43 | 49 | 55 | 62 | 70 |
| Agility | Option B | 9 | 11 | 13 | 19 | 29 | 35 | 43 | 47 | 52 | 58 | 64 |
| Stamina | Stock (1-80), old (81-100) | 20 | 23 | 26 | 34 | 45 | 51 | 59 | 63 | 67 | 71 | 75 |
| Stamina | Option A | 20 | 23 | 26 | 34 | 45 | 51 | 59 | 67 | 76 | 85 | 97 |
| Stamina | Option B | 12 | 15 | 18 | 27 | 40 | 48 | 59 | 65 | 72 | 79 | 88 |
| Intellect | Stock (1-80), old (81-100) | 23 | 34 | 48 | 81 | 125 | 151 | 181 | 198 | 217 | 238 | 260 |
| Intellect | Option A | 23 | 34 | 48 | 81 | 125 | 151 | 181 | 205 | 232 | 262 | 297 |
| Intellect | Option B | 38 | 45 | 55 | 82 | 122 | 148 | 181 | 200 | 221 | 244 | 269 |
| Spirit | Stock (1-80), old (81-100) | 22 | 33 | 46 | 78 | 120 | 145 | 174 | 191 | 209 | 229 | 251 |
| Spirit | Option A | 22 | 33 | 46 | 78 | 120 | 145 | 174 | 197 | 223 | 252 | 285 |
| Spirit | Option B | 36 | 44 | 53 | 79 | 117 | 143 | 174 | 192 | 212 | 234 | 259 |

### Warlock

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | 20 | 23 | 26 | 34 | 45 | 51 | 59 | 63 | 67 | 71 | 75 |
| Strength | Option A | 20 | 23 | 26 | 34 | 45 | 51 | 59 | 67 | 76 | 85 | 97 |
| Strength | Option B | 12 | 15 | 18 | 27 | 40 | 48 | 59 | 65 | 72 | 79 | 88 |
| Agility | Stock (1-80), old (81-100) | 20 | 23 | 27 | 37 | 50 | 58 | 67 | 72 | 76 | 81 | 85 |
| Agility | Option A | 20 | 23 | 27 | 37 | 50 | 58 | 67 | 76 | 86 | 97 | 110 |
| Agility | Option B | 14 | 17 | 20 | 30 | 45 | 55 | 67 | 74 | 82 | 90 | 100 |
| Stamina | Stock (1-80), old (81-100) | 21 | 26 | 32 | 46 | 65 | 76 | 89 | 96 | 104 | 113 | 122 |
| Stamina | Option A | 21 | 26 | 32 | 46 | 65 | 76 | 89 | 101 | 114 | 129 | 146 |
| Stamina | Option B | 19 | 22 | 27 | 40 | 60 | 73 | 89 | 98 | 108 | 120 | 132 |
| Intellect | Stock (1-80), old (81-100) | 22 | 31 | 43 | 72 | 110 | 133 | 159 | 174 | 190 | 208 | 227 |
| Intellect | Option A | 22 | 31 | 43 | 72 | 110 | 133 | 159 | 180 | 204 | 230 | 261 |
| Intellect | Option B | 33 | 40 | 48 | 72 | 107 | 130 | 159 | 176 | 194 | 214 | 236 |
| Spirit | Stock (1-80), old (81-100) | 22 | 32 | 45 | 75 | 115 | 139 | 166 | 181 | 198 | 217 | 237 |
| Spirit | Option A | 22 | 32 | 45 | 75 | 115 | 139 | 166 | 188 | 212 | 240 | 272 |
| Spirit | Option B | 35 | 42 | 51 | 75 | 112 | 136 | 166 | 183 | 202 | 223 | 247 |

### Druid

| Stat | Option | 1 | 10 | 20 | 40 | 60 | 70 | 80 | 85 | 90 | 95 | 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strength | Stock (1-80), old (81-100) | 21 | 26 | 32 | 46 | 65 | 76 | 89 | 96 | 104 | 113 | 122 |
| Strength | Option A | 21 | 26 | 32 | 46 | 65 | 76 | 89 | 101 | 114 | 129 | 146 |
| Strength | Option B | 19 | 22 | 27 | 40 | 60 | 73 | 89 | 98 | 108 | 120 | 132 |
| Agility | Stock (1-80), old (81-100) | 20 | 24 | 30 | 43 | 60 | 70 | 82 | 89 | 96 | 104 | 113 |
| Agility | Option A | 20 | 24 | 30 | 43 | 60 | 70 | 82 | 93 | 105 | 119 | 134 |
| Agility | Option B | 17 | 21 | 25 | 37 | 55 | 67 | 82 | 91 | 100 | 110 | 122 |
| Stamina | Stock (1-80), old (81-100) | 20 | 25 | 32 | 49 | 70 | 83 | 98 | 106 | 116 | 126 | 137 |
| Stamina | Option A | 20 | 25 | 32 | 49 | 70 | 83 | 98 | 111 | 125 | 142 | 161 |
| Stamina | Option B | 21 | 25 | 30 | 44 | 66 | 80 | 98 | 108 | 119 | 132 | 146 |
| Intellect | Stock (1-80), old (81-100) | 22 | 30 | 41 | 67 | 100 | 120 | 143 | 156 | 170 | 186 | 203 |
| Intellect | Option A | 22 | 30 | 41 | 67 | 100 | 120 | 143 | 162 | 183 | 207 | 234 |
| Intellect | Option B | 30 | 36 | 44 | 65 | 96 | 117 | 143 | 158 | 174 | 192 | 212 |
| Spirit | Stock (1-80), old (81-100) | 22 | 31 | 43 | 72 | 110 | 133 | 159 | 174 | 190 | 208 | 227 |
| Spirit | Option A | 22 | 31 | 43 | 72 | 110 | 133 | 159 | 180 | 204 | 230 | 261 |
| Spirit | Option B | 33 | 40 | 48 | 72 | 107 | 130 | 159 | 176 | 194 | 214 | 236 |

## Choosing between A and B

- **Option A** keeps everything you have already played from 1 to 80 exactly as it is. Only levels 81-100 are new, and they grow by the fixed percentages above. Levels 1-80 still contain the stock WotLK jumps at 60 and 70.

- **Option B** makes the whole game one steady curve with no jumps at 60 or 70. The trade-off: levels 1-80 change. Early levels need much less XP than stock (Option B level 10 needs 869 vs stock 7,600), and level-1 characters start with a bit more base health. Because one rate is used for all five stats, a class's weakest stats (for example a warrior's Intellect) start lower than stock at low levels. Existing characters keep their level, but the XP bar to the next level changes.

## Things to know

- Health and mana in game also grow from Stamina and Intellect (including gear), so real health grows faster than base health.

- Mobs, quests and gear above level 80 are not rescaled by these tables. Northrend mobs stay at their current levels.

- Quest XP rewards come from a client data table indexed by quest level; quests above level 80 may give no XP until that table is extended. Kill XP uses the XP table above.

- Talent points keep growing by one per level (level - 9), so level 100 has 91 points.

- The client XP bar reads the server for levels, but very large XP numbers were not tested in the client.

- Playerbots and dungeon balance above 80 have not been tested.

## Files

- `tools/phase5/generate_level100.py`: regenerates everything in this report.

- `sql/phase5/level100/10_level100_option_a_81_100.sql` (and identical `10_level100_apply.sql`): Option A.

- `sql/phase5/level100/12_level100_option_b_full_1_100.sql`: Option B.

- `sql/phase5/level100/90_level100_rollback.sql`: restores the stock tables.

- `sql/phase5/level100/level100_values.csv`: every level side by side.

- `tools/phase5/verify_level100_clean.sh`: checks both options on a local database copy.

- `sql/phase5/level100/level100.compose.snippet.yml`: `AC_MAX_PLAYER_LEVEL: "100"`.
