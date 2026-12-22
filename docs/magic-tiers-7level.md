# Magic Tiers on the every-7-levels ladder (Tier 0 to Super-Tier)

**Status: feature branch `magic-tiers-7level`. Not merged, not applied to Tower.**

David asked for Overlord-style tiers where a new tier opens every 7 levels, every spell sits in a
tier and cannot be learned before that tier, most core spells are learned automatically as you
level, and special spells (like Warlock summons or Druid forms) have to be earned.

## The 7-level tier table

| Tier | Player levels | Starts at |
|---|---|---|
| Tier 0 (Cantrips / Starter) | 1-6 | level 1 |
| Tier 1 | 7-13 | level 7 |
| Tier 2 | 14-20 | level 14 |
| Tier 3 | 21-27 | level 21 |
| Tier 4 | 28-34 | level 28 |
| Tier 5 | 35-41 | level 35 |
| Tier 6 | 42-48 | level 42 |
| Tier 7 | 49-55 | level 49 |
| Tier 8 | 56-62 | level 56 |
| Tier 9 | 63-69 | level 63 |
| Tier 10 | 70-76 | level 70 |
| Super-Tier | 77-100 | level 77 |

Formula: tier = floor(level / 7), capped at 11 (Super-Tier). This matches David's "0-6 tier 0,
7-13 tier 1, ..." schedule exactly. The old prototype brackets (Tier 1 = 1-4, Tier 2 = 5-9, ...
Super-Tier = 90-100) are replaced.

## How each spell set is placed

Every spell goes into the tier of the level it is learned at.

| Spell set | Learn level comes from | Tier |
|---|---|---|
| Normal WoW class spells (all 10 classes, 2,068 spells) | `fg_1_stock_class_spells.lua`, generated from Spell.dbc BaseLevel, `trainer_spell.ReqLevel`, SkillLineAbility and the mod-learn-spells lists | tier of that level |
| Overlord tier spells (90001, 90010-90021, 90030-90057) | old prototype tier shifted down by one (old Tier 1 -> Tier 0 cantrips ... old Tier 10 -> Tier 9); old Super-Tier stays Super-Tier; opens at the first level of the new tier | see below |
| D&D 3.5e spellbook (90300-90384, 55 spells) | same shift as Overlord; opens at the first level of its tier | see below |
| Bard (90120-90152), Monk (90200-90227), Necromancer (90230-90255), Barbarian (90260-90285) | their existing unlock levels, unchanged | tier of that level |

Old -> new tier mapping for Overlord and D&D spells:

| Old tier | Old levels | New tier | New opens at |
|---|---|---|---|
| Tier 1 | 1 | Tier 0 (Cantrips) | 1 |
| Tier 2 | 5 | Tier 1 | 7 |
| Tier 3 | 10 | Tier 2 | 14 |
| Tier 4 | 17 | Tier 3 | 21 |
| Tier 5 | 24 | Tier 4 | 28 |
| Tier 6 | 31 | Tier 5 | 35 |
| Tier 7 | 38 | Tier 6 | 42 |
| Tier 8 | 47 | Tier 7 | 49 |
| Tier 9 | 57 | Tier 8 | 56 |
| Tier 10 | 70 | Tier 9 | 63 |
| Super-Tier | 90 | Super-Tier | 77 |

Tier 10 (70-76) has no Overlord or D&D spells after the shift; it holds the high-rank normal WoW
class spells learned at 70-76. Super-Tier spells now open at 77 instead of 90.

## Core vs earned

**Core spells** are learned automatically when you reach their tier:
- Normal WoW class spells: unchanged, mod-learn-spells (`LearnSpells.Enable = 1`) teaches them on level-up.
- Overlord core spells, D&D core spells, and the Bard / Monk / Necromancer / Barbarian core abilities:
  learned automatically on login and on level-up by the Lua scripts. The old `#dnd learn`,
  `#bard learn`, `#monk learn`, `#necro learn`, `#barb learn` commands still work for core spells.

**Earned spells** are never auto-learned. Once you reach their tier you learn them from
Archivist Pell (Dalaran, Legerdemain Lounge), with "Teach me the special (earned) spells I have
unlocked", or by typing `#tier learn`. Quests, spell tomes and trainers can grant them through
`FG_Tiers.GrantEarned(player, spellId, source)` or `FG_Tiers.GrantEarnedGroup(player, group, source)`.

### Earned list

Normal WoW class spells (all ranks of each):
- Warlock demons, summons and mounts: Summon Imp, Summon Voidwalker, Summon Succubus, Summon Felhunter,
  Summon Felguard, Inferno, Ritual of Doom, Ritual of Summoning, Eye of Kilrogg, Felsteed, Dreadsteed.
- Druid forms and teleport: Bear Form, Dire Bear Form, Cat Form, Aquatic Form, Travel Form, Moonkin Form,
  Flight Form, Swift Flight Form, Teleport: Moonglade.
- Paladin mounts: Warhorse / Summon Warhorse (20), Charger / Summon Charger (40).
- Death Knight: Acherus Deathcharger, Raise Dead (ghoul), Army of the Dead.
- Mage teleports and portals: every "Teleport: ..." and "Portal: ..." spell (faction-specific ones only
  for that faction).
- Resurrections: Resurrection (Priest), Redemption (Paladin), Ancestral Spirit (Shaman), Rebirth and
  Revive (Druid), Raise Ally (Death Knight).

Overlord signature spells: Fly (Tier 2), Teleportation and Raise Dead (Tier 4), Wall of Skeleton (Tier 5),
Greater Teleportation (Tier 6), Grasp Heart (Tier 8), Reality Slash (Tier 9), and the Super-Tier rituals
Fallen Down, Creation, Tribute of the Abyss, Wish of the Stars.

D&D 3.5e signature spells: Disintegrate, Flesh to Stone, Creeping Doom (Tier 5); Prismatic Spray,
Finger of Death, Destruction, Sunbeam (Tier 6); Sunburst, Horrid Wilting, Holy Word, Holy Aura,
Earthquake (Tier 7); Power Word: Stun, Power Word: Kill, Whirlwind (Tier 8); Storm of Vengeance (Super-Tier).

Bard: Dimension Door, Reviving Aria.
Necromancer: Animate Dead, Create Greater Undead, Soul Bind, Lich Form.
Monk and Barbarian: none marked earned (all core).

To change the split, edit the `earned` flag in the spell lists (custom spells) or the
`EARNED_BASES` / `EARNED_PREFIXES` lists in `tools/gen_stock_class_spells.py` and regenerate
`fg_1_stock_class_spells.lua`.

### How earned stock spells are held back

mod-learn-spells and the class trainers still hand out summons, forms, ports and resurrections.
`fg_magic_tiers.lua` takes such a spell back (on learning it, on login and on level-up) unless the
character has earned it. Earned spells are recorded per character in `characters.fg_earned_spell`.
Once the first rank of a ranked earned spell (for example Resurrection Rank 1) is earned, its later
ranks are kept automatically when their level is reached. Playerbots are never touched.
If the `fg_earned_spell` table is missing, the script leaves everyone's spells alone.

Existing characters: on their next login, earned stock spells they already had are taken back until
they learn them from Archivist Pell (one click, if they have reached the tier). Earned custom spells
they already learned are kept.

## Chat commands

| Command | Shows |
|---|---|
| `#tier` | current tier and level range, next tier and its level, core spells learned / unlocked, earned spells learned / ready / at higher tiers |
| `#tier all` | every unlocked spell by tier, split into Core and Earned, with learned marks (stock list = your own class) |
| `#tier earned` | every earned spell for your class by tier: learned, ready to earn, or the tier and level it needs, plus where to learn it |
| `#tier learn` | learn every earned spell that is ready (same as Archivist Pell) |

Archivist Pell's menu has the same options, including "Show the special spells I must earn."

## Files

| File | Purpose |
|---|---|
| `scripts/lua/familyguild/fg_0_magic_tier_ladder.lua` | shared tier math, tier table, registry used by the other spell scripts |
| `scripts/lua/familyguild/fg_1_stock_class_spells.lua` | generated list of normal class spells with learn level, class, earned flag, faction |
| `scripts/lua/familyguild/fg_magic_tiers.lua` | `#tier` commands, Archivist Pell, core auto-learn, earned enforcement and grants, tome/quest hooks |
| `scripts/lua/familyguild/fg_dnd35_spells.lua` | D&D spellbook on the new ladder, earned flags, core auto-learn |
| `scripts/lua/familyguild/fg_bard_spells.lua`, `fg_extra_classes.lua` | Bard / Monk / Necromancer / Barbarian registered with the ladder, earned flags, core auto-learn |
| `sql/magic-tiers-7level/10_world_magic_tiers_7level.sql` | world DB: tier table on the new ladder, `Earned` column, optional source table |
| `sql/magic-tiers-7level/20_characters_earned_spells.sql` | characters DB: `fg_earned_spell` |
| `sql/magic-tiers-7level/90_undo_magic_tiers_7level.sql`, `91_undo_characters_earned_spells.sql` | undo |
| `tools/gen_stock_class_spells.py` | regenerates the stock list (needs client DBCs and base SQL, which are not committed) |
| `tests/magic_tiers_7level_sim.lua` | dry-run test with a mocked Lua engine |

The Lua files are named so they load in order: `fg_0_` (ladder) before `fg_1_` (stock list) before
`fg_magic_tiers.lua`.

## Adding quest or tome rewards later

In `fg_magic_tiers.lua`:
- Spell tomes: add `[itemEntry] = spellId` to `T.TOMES`. Using the tome grants the earned spell if the
  tier is reached.
- Quests: add `[questId] = { spellId, ... }` to `T.QUEST_REWARDS`. The spells are granted on the next
  login or level-up after the quest is turned in (and right away if the tier is reached later).
- Trainers / other scripts: call `FG_Tiers.GrantEarned(player, spellId, "trainer")`.

## Deploy to Tower (only after David approves and the PR is merged)

1. Back up the world and characters databases.
2. World DB: apply `sql/magic-tiers-7level/10_world_magic_tiers_7level.sql` (Archivist Pell from
   `sql/phase5/magic-tiers/10_magic_tiers.sql` must already exist).
3. Characters DB: apply `sql/magic-tiers-7level/20_characters_earned_spells.sql`.
4. Copy all files in `scripts/lua/familyguild/` into the server's Lua script folder
   (`scripts/lua` in the repo, mounted at `lua_scripts/scripts`).
5. Restart the worldserver and check the log for Lua errors.
6. In game: log in, type `#tier`, `#tier all`, `#tier earned`; level a test Warlock and check that
   Summon Imp is not kept until Archivist Pell teaches it.

Rollback: restore the previous Lua files, then apply `91_undo_characters_earned_spells.sql` and
`90_undo_magic_tiers_7level.sql` (then re-run `sql/phase5/magic-tiers/10_magic_tiers.sql` to restore
the prototype spell rows).

## Known limits

- Normal class spells keep their normal learn levels; the tier is derived from that level. They are
  not moved to the first level of their tier.
- The stock list is built from the same rules as mod-learn-spells, but without Talent.dbc it also
  lists some talent abilities (for example Mortal Strike, Bloodthirst). They only show in `#tier all`;
  nothing teaches or removes them.
- mod-learn-spells stops auto-learning at level 80 (`LearnSpells.MaxLevel = 80`), as before.
- Trainers can still sell earned spells, but the script takes them back unless the spell was earned.
