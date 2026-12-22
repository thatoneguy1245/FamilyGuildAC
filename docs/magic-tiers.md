# Magic Tiers 1-10 and Super-Tier (Phase 5 prototype)

Family Guild ranks magic in tiers, inspired by tabletop 3.5-style spell levels and the tiered magic
in the light-novel guild setting David likes. Names on NPCs and items stay Adventurers' Guild-themed.

**Status: prototype on a branch. Not applied to Tower.**

## Tier brackets

| Tier | Player levels | Tabletop spell levels | Notes |
|---|---|---|---|
| Tier 1 | 1-4 | 0-1 | starting spells |
| Tier 2 | 5-9 | 1-2 | |
| Tier 3 | 10-16 | 2-3 | **Adventurer Fireball 90002 (and its explosion 90003) is Tier 3** |
| Tier 4 | 17-23 | 3-4 | |
| Tier 5 | 24-30 | 4-5 | |
| Tier 6 | 31-37 | 5-6 | |
| Tier 7 | 38-46 | 6-7 | |
| Tier 8 | 47-56 | 7-8 | |
| Tier 9 | 57-69 | 8-9 | |
| Tier 10 | 70-89 | 9 | highest normal tier |
| Super-Tier | 90-100 | beyond 9 | needs the level-100 tables (preview only) |

The brackets widen slowly so each tier lasts a bit longer than the one before, matching the
smooth level curve. Stock spells are listed as examples by the level the game teaches them.

## What is included

| File | What it does |
|---|---|
| `sql/phase5/magic-tiers/10_magic_tiers.sql` | Creates `fg_magic_tier` and `fg_magic_tier_spell` (tier list and example spells), adds **Archivist Pell**, <Adventurers' Guild Arcane Archivist> (creature 900014), and spawns him in the Legerdemain Lounge next to the innkeeper (map 571, 5843.0, 632.5, 647.6). |
| `sql/phase5/magic-tiers/90_magic_tiers_undo.sql` | Removes the Archivist, his spawn, and the two tables. |
| `scripts/lua/familyguild/fg_magic_tiers.lua` | The `#tier` chat command and the Archivist's gossip menu. |

## How players use it

- Type `#tier` in chat: shows your tier, its level range, the next tier, and whether you know the Adventurer Fireball.
- Type `#tier all`: also lists the example spells for every tier you have reached. Spells you know are marked with `*` and shown in green.
- Talk to Archivist Pell: menu options "What Magic Tier am I?", "Show the spells my tiers have unlocked." and "Explain the Magic Tiers."
- Levelling up into a new tier prints a short message.

## Prototype limits

- Tiers are informational for now. They do not change spell damage, and they do not lock or unlock spells; class trainers still teach spells as usual.
- The example lists focus on mage-style spells plus the custom Fireball and Flare. Other classes can be added to `fg_magic_tier_spell` and the Lua `SPELLS` table.
- Super-Tier can only be reached once the level cap is raised on a test copy.

## Test steps (on a copy)

1. Apply `sql/phase5/magic-tiers/10_magic_tiers.sql` to the copy of the world database.
2. Copy `scripts/lua/familyguild/fg_magic_tiers.lua` into the server's Lua script folder and restart the worldserver.
3. Log in, type `#tier`, then visit the Legerdemain Lounge and talk to Archivist Pell.
