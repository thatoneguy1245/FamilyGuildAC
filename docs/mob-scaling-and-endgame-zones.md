# Mob scaling and Level 81-100 endgame areas (Phase 5)

**Status: prepared for review.** Nothing in this branch has been merged or applied to Tower.

David asked for mobs to be rescaled to match the new level 1-100 player curve, and for areas with level 81-100 mobs so players can actually reach 100. This branch does both.

## 1. The mob curve

Every mob level from 1 to 100 follows one rule: **each level is the level before it plus the same percentage.** Level 1 stays exactly stock.

| Mob value | Growth every level | 5 levels higher | 10 levels higher |
|---|---:|---:|---:|
| Health | **+8.0%** | x1.47 | x2.16 |
| Melee damage, attack power | **+15.0%** | x2.01 | x4.05 |
| Armor | **+8.0%** | x1.47 | x2.16 |
| Mana | **+12.0%** | x1.76 | x3.11 |

For comparison, the player curve on master: base health +15.0%, base mana +12.0%, primary stats +8.0% per level. Player damage comes mostly from primary stats (attack power), so player damage grows about +8% per level.

**Why these two rates:**

- **Mob health +8%**, the same as player damage growth, so a same-level normal mob takes about the same time to kill at every level. If mob health grew +15% per level while player damage grows about +8%, same-level fights would get about 6.5% longer every level and take many minutes at high levels.
- **Mob damage +15%**, the same as player health growth, so a same-level mob stays about as dangerous to the player at every level. If mob damage grew only +8%, same-level mobs would become less and less dangerous as levels rise, because player health grows +15%.

### Level gaps

| Gap | Mob health vs same-level mob | Mob damage vs same-level mob | Time to kill the mob | How hard the mob hits, relative to player health | Overall |
|---|---:|---:|---:|---:|---|
| Mob 5 levels lower | x0.68 | x0.50 | about 2.2x faster | about 4.0x less | easy |
| Mob 10 levels lower | x0.46 | x0.25 | about 4.7x faster | about 16x less | trivial |
| Mob 5 levels higher | x1.47 | x2.01 | about 2.2x longer | about 4.0x more | dangerous |
| Mob 10 levels higher | x2.16 | x4.05 | about 4.7x longer | about 16x more | nearly impossible alone |

How the numbers work: a player 5 levels higher has x1.47 damage and x2.01 health. A mob 5 levels lower has x0.68 health and x0.50 damage. So the lower mob dies 1.47 / 0.68 = 2.2x faster, and the player's health advantage (x2.01) together with the mob's lower damage (x0.50) means the mob is about 4.0x less dangerous. At 10 levels the same sums give 4.7x and about 16x. A mob 10 levels higher hits about 16x harder relative to the player's health, well past the Overlord-style gap David wanted. Kill times change less with the gap (about 2.2x per 5 levels) because mob health follows the slower +8% rate.

If David wants mobs 5 levels lower to be only 2-3x weaker, mob damage could grow at +8% instead, but then same-level mobs would hit softer and softer compared with player health as levels rise.

### Milestones: Warrior-class mob vs Warrior player (no gear)

"Player HP with Stamina" is base health plus health from Stamina, without gear. "Mob HP" is the WotLK value (`basehp2`) for a normal creature with HealthModifier 1. "Mob swing" is the average melee hit. "Est. seconds to kill" = mob health, increased for its armor, divided by player damage per second from attack power.

| Level | Player base HP | Player HP with Stamina | Player attack power | Stock mob HP | New mob HP | New mob swing | New mob armor | Mob HP / player HP | Est. seconds to kill same-level mob |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 20 | 60 | 29 | 42 | 42 | 1 | 8 | 0.70 | 21 |
| 20 | 285 | 1,055 | 238 | 484 | 181 | 14 | 35 | 0.17 | 11 |
| 50 | 18,846 | 28,216 | 2,128 | 2,215 | 1,824 | 952 | 347 | 0.06 | 13 |
| 80 | 1,247,841 | 1,343,801 | 20,322 | 12,600 | 18,354 | 63,015 | 3,496 | 0.01 | 19 |
| 90 | 5,048,214 | 5,255,594 | 43,648 | 1 | 39,624 | 254,929 | 7,548 | 0.01 | 25 |
| 100 | 20,422,843 | 20,870,763 | 93,974 | 1 | 85,546 | 1,031,331 | 16,295 | 0.00 | 36 |

The seconds are an estimate without gear, talents, spells or crits, so real fights are usually shorter. Gear adds health and damage on top.

### Growth is constant every level

| Level | 80 | 81 | 82 | 83 | 84 | 85 | 86 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Warrior-class mob HP | 18,354 | 19,822 | 21,408 | 23,121 | 24,970 | 26,968 | 29,125 |
| Growth | - | 8.00% | 8.00% | 8.00% | 8.00% | 8.00% | 8.00% |

Small whole numbers at low levels can round a step a little off, but every stored value is the exact curve rounded to the nearest whole number. `sql/phase5/mob-scaling/mob_scaling_values.csv` lists every level.

### What changed compared with stock

- Levels 1-80: stock mob health grew unevenly and jumped with the expansion steps. Now it grows +8.0% every level.
- Levels 81-100: stock AzerothCore already has rows for levels 81-100, but from level 84 up most values are placeholders (health 1, damage 0), so a level 84+ creature would have 1 health and do no damage. They are now filled with the curve.
- Stock uses `1` (health) as "no data" for some expansion columns, and the server then copies the lower expansion's value. The new rows put the real value in all three expansion columns, so Classic, TBC and WotLK creatures of the same level are equal.
- Creature templates keep their own `HealthModifier` / `DamageModifier`, so elites and bosses stay tougher than normal mobs.

### Server limits (AzerothCore 2a2211cd8)

| Column | Database type | Server type | Limit | Largest value | OK? |
|---|---|---|---:|---:|---|
| `basehp0` (and basehp1, basehp2) | int unsigned | uint32 | 4,294,967,295 | 85,546 | yes |
| `basemana` | int unsigned | uint32 | 4,294,967,295 | 8,948,814 | yes |
| `basearmor` | int unsigned | uint32 | 4,294,967,295 | 16,295 | yes |
| `attackpower` | int unsigned | uint32 | 4,294,967,295 | 9,190,279 | yes |
| `rangedattackpower` | int unsigned | uint32 | 4,294,967,295 | 10,211,421 | yes |
| `damage_base`, `damage_exp1`, `damage_exp2` | float | float | ~3e38 | 243,133.9 | yes |

Creature health in game is `basehp x HealthModifier x rank rate`, stored as uint32, so even a boss with a large HealthModifier stays far below 4.29 billion. The server drops creature damage if it is negative or above 1,000,000,000; the largest value here is far below that.

## 2. XP for killing level 81-100 mobs

Checked in AzerothCore 2a2211cd8 `src/server/game/Miscellaneous/Formulas.cpp` (`Acore::XP::BaseGain`), `Formulas.h` and `DBCStores.cpp` (`GetContentLevelsForMapAndZone`):

- Kill XP depends on the **player's** level, the level difference, and the map's expansion. Northrend maps count as WotLK, so the base is `player level x 5 + 580`. It does **not** read `creature_classlevelstats`, and `creature_template` has no XP column (`exp` is the expansion, `ExperienceModifier` is a multiplier).
- So XP keeps growing past 80 automatically: a same-level kill gives about 980 XP at level 80, 1,030 at 90 and 1,075 at 99 (before `Rate.XP.Kill`).
- Gray level for players 60+: player level - 9. A level 90 player gets no XP from mobs of level 81 or lower, so players must keep moving up through the bands.
- `ObjectMgr::GetBaseXP` is only used for exploration XP, not kills.

| Player level | XP to next level | XP per same-level kill (Northrend) | Kills needed (normal mobs) |
|---:|---:|---:|---:|
| 80 | 362,037 | 980 | 370 |
| 85 | 557,039 | 1,005 | 555 |
| 90 | 857,074 | 1,030 | 833 |
| 95 | 1,318,715 | 1,055 | 1,250 |
| 99 | 1,861,473 | 1,075 | 1,732 |

Because player XP needed grows +9% per level while kill XP grows only slowly, each level from 80 to 100 takes more kills than the one before. If that feels too slow, raise `Rate.XP.Kill` in worldserver.conf rather than changing mobs. Elite mobs give double kill XP.

## 3. Level 81-100 leveling path

Four custom Overlord-themed mob packs ("Nazarick" vanguard) are placed in outdoor Northrend areas. Stock creatures, quests, Dalaran and the Adventurers' Guild Dalaran Lounge are not changed. Each spawn is placed 3 yards from an existing stock creature spawn on map 571, so the ground height is known to be valid, and all source spawns are in the default phase (phaseMask 1).

| Band | Zone | Where | Go there with | Mobs |
|---|---|---|---|---|
| 81-85 | Crystalsong Forest | western forest (Unbound / Shandaral grove), south-west of Dalaran | `.go xyz 5259.5 -374.8 172.0 571` | 24 spawns |
| 86-90 | The Storm Peaks | Ice Steppe, open snowfield south of the Storm Peaks teleport | `.go xyz 7500.0 -1260.0 913.6 571` | 24 spawns |
| 91-95 | Icecrown | western Icecrown bone fields (Skeletal Archmage grounds), west of the Argent Vanguard | `.go xyz 6425.1 2245.4 477.5 571` | 24 spawns |
| 96-100 | Sholazar Basin | Sapphire Hive fields in the north-west basin | `.go xyz 4897.6 4969.0 -85.2 571` | 24 spawns |

### Levels 81-85: Crystalsong Forest

Go to: `.go xyz 5259.5 -374.8 172.0 571` (map 571, near 5260, -375, 172). Western forest (Unbound / Shandaral grove), south-west of Dalaran.

| Entry | Name | Levels | Type | Spawns |
|---:|---|---|---|---:|
| 900200 | Nazarick Forest Watcher | 81-82 | normal | 7 |
| 900201 | Nazarick Spirit Wisp | 82-83 | normal | 7 |
| 900202 | Nazarick Corrupted Ent | 83-85 | normal | 7 |
| 900203 | Verdant Warden of the Grove | 85 | rare (2x health) | 2 |
| 900204 | Shizu, Keeper of the Grove | 85 | elite (4x health) | 1 |

### Levels 86-90: The Storm Peaks

Go to: `.go xyz 7500.0 -1260.0 913.6 571` (map 571, near 7498, -1262, 914). Ice Steppe, open snowfield south of the Storm Peaks teleport.

| Entry | Name | Levels | Type | Spawns |
|---:|---|---|---|---:|
| 900210 | Nazarick Steppe Revenant | 86-87 | normal | 7 |
| 900211 | Nazarick Iron Footman | 87-88 | normal | 7 |
| 900212 | Nazarick Jormungar Brood | 88-90 | normal | 7 |
| 900213 | Frost-Eye of the Steppe | 90 | rare (2x health) | 2 |
| 900214 | Cocytus, the Frozen Warlord | 90 | elite (4x health) | 1 |

### Levels 91-95: Icecrown

Go to: `.go xyz 6425.1 2245.4 477.5 571` (map 571, near 6425, 2245, 477). Western Icecrown bone fields (Skeletal Archmage grounds), west of the Argent Vanguard.

| Entry | Name | Levels | Type | Spawns |
|---:|---|---|---|---:|
| 900220 | Nazarick Bone Legionnaire | 91-92 | normal | 7 |
| 900221 | Nazarick Frostskull Magus | 92-93 | normal | 7 |
| 900222 | Nazarick Ravaged Ghoul | 93-95 | normal | 7 |
| 900223 | Bonelord of the Pale Court | 95 | rare (2x health) | 2 |
| 900224 | Iguva, Death Knight of Nazarick | 95 | elite (4x health) | 1 |

### Levels 96-100: Sholazar Basin

Go to: `.go xyz 4897.6 4969.0 -85.2 571` (map 571, near 4898, 4969, -85). Sapphire Hive fields in the north-west basin.

| Entry | Name | Levels | Type | Spawns |
|---:|---|---|---|---:|
| 900230 | Nazarick Sapphire Hive Wasp | 96-97 | normal | 7 |
| 900231 | Nazarick Hive Drone | 97-98 | normal | 7 |
| 900232 | Nazarick Emperor Cobra | 98-100 | normal | 7 |
| 900233 | Hive Queen of the Sapphire Depths | 100 | rare (2x health) | 2 |
| 900234 | Ainz Ooal Gown's Deathguard | 100 | elite (4x health) | 1 |

All custom mobs use faction 14 (stock "Monster", hostile to players), `exp` 2 (WotLK stats), no SmartAI or scripts, and no loot or gold. Rare and elite bosses have more health and damage through `HealthModifier` and `DamageModifier`.

## 4. Apply and undo

Apply to the world database, then restart worldserver:

1. `sql/phase5/mob-scaling/10_mob_scaling_apply.sql`
2. `sql/phase5/mob-scaling/20_level81_100_zones_apply.sql`

Undo:

- `sql/phase5/mob-scaling/91_level81_100_zones_rollback.sql` removes the custom mobs and spawns.
- `sql/phase5/mob-scaling/90_mob_scaling_rollback.sql` restores the `creature_classlevelstats` saved before the first apply.

The level-100 player tables (`sql/phase5/level100/`) must be applied for levels 81-100 to exist.

## Things to know

- Existing stock mobs of every level 1-80 change too, so low-level zones get the same smooth curve.
- Pets, guardians and some special creatures use the same table, so they scale as well.
- Quest XP for quests above level 80 may still be missing (client quest XP table), as noted in the level-100 preview.
- Gear above item level 80 is not added; player power from 81 to 100 comes from the base stats curve and talents.

## Files

- `tools/phase5/generate_mob_scaling.py`
- `tools/phase5/mob_scaling_zones.py`
- `tools/phase5/stock/creature_classlevelstats.sql`
- `sql/phase5/mob-scaling/10_mob_scaling_apply.sql`
- `sql/phase5/mob-scaling/90_mob_scaling_rollback.sql`
- `sql/phase5/mob-scaling/20_level81_100_zones_apply.sql`
- `sql/phase5/mob-scaling/91_level81_100_zones_rollback.sql`
- `sql/phase5/mob-scaling/mob_scaling_values.csv`
- `tools/phase5/verify_mob_scaling.sh`
