# Magic Tiers on the every-7-levels ladder (Tier 1 to Super-Tier)

**Status: feature branch `magic-tiers-7level` (PR #24). Not merged, not applied to Tower.**

David asked for Overlord-style tiers where a new tier opens every 7 levels, every spell sits in a
tier and cannot be learned before that tier, most core spells are learned automatically as you
level, and special spells (like Warlock summons or Druid forms) have to be earned.

David confirmed the ladder is Overlord's own 1-indexed one: Tier 1 starts at level 1, and there is
no Tier 0.

## The 7-level tier table

| Tier | Player levels | Starts at |
|---|---|---|
| Tier 1 | 1-7 | level 1 |
| Tier 2 | 8-14 | level 8 |
| Tier 3 | 15-21 | level 15 |
| Tier 4 | 22-28 | level 22 |
| Tier 5 | 29-35 | level 29 |
| Tier 6 | 36-42 | level 36 |
| Tier 7 | 43-49 | level 43 |
| Tier 8 | 50-56 | level 50 |
| Tier 9 | 57-63 | level 57 |
| Tier 10 | 64-70 | level 64 |
| Super-Tier | 71-100 | level 71 |

Formula: `tier = min(11, floor((level - 1) / 7) + 1)`, where 11 is Super-Tier. The old prototype
brackets (Tier 1 = 1-4, Tier 2 = 5-9, ... Super-Tier = 90-100) are replaced.

## How each spell set is placed

| Spell set | Learn level comes from | Tier |
|---|---|---|
| Overlord tier spells (90001, 90010-90021, 90030-90057) | keep their original Overlord tier (Tier 1-10, Super-Tier); open at the first level of that tier | original tier |
| D&D 3.5e spellbook (90300-90384, 55 spells) | keep their original tier; open at the first level of that tier | original tier |
| D&D 3.5e cantrips (90385-90392, 8 spells) | Tier 1, level 1, Core (auto-learned), 5 mana each | Tier 1 |
| Normal WoW class spells (all 10 classes, 2,068 spells) | `fg_1_stock_class_spells.lua`, generated from Spell.dbc BaseLevel, `trainer_spell.ReqLevel`, SkillLineAbility and the mod-learn-spells lists | tier of that level, by the formula |
| Bard (90120-90152), Monk (90200-90227), Necromancer (90230-90255), Barbarian (90260-90285) | their existing unlock levels, unchanged | tier of that level, by the formula |

Overlord and D&D spells by tier:

| Tier | Opens at | Overlord spells | D&D 3.5e spells |
|---|---|---|---|
| Tier 1 | 1 | Magic Arrow, Lesser Shield, Lesser Healing, Flare | Shocking Grasp, Color Spray, Grease, Sleep, Doom, plus the 8 cantrips below |
| Tier 2 | 8 | Acid Arrow, Greater Resistance, Arcane Sight | Ray of Enfeeblement, Expeditious Retreat, Glitterdust, Blur, Acidic Sphere, Chromatic Orb, Chill Touch, Aid, Divine Favor, Sanctuary, Flame Blade, Heat Metal |
| Tier 3 | 15 | Fireball (Overlord), Lightning, Fly (earned), Slow | Web, Haste, Stinking Cloud, Ghoul Touch, Sound Burst, Poison, Spike Growth |
| Tier 4 | 22 | Crystal Lance, Hold Person, Greater Magic Seal | Stoneskin, Black Tentacles, Contagion, Shield Other, Death Ward, Sleet Storm |
| Tier 5 | 29 | Dragon Lightning, Teleportation (earned), Greater Heal, Raise Dead (earned) | Cloudkill, Cone of Enervation, Righteous Might |
| Tier 6 | 36 | Wall of Force, Wall of Skeleton (earned), Call Greater Thunder | Disintegrate (earned), Globe of Invulnerability, Flesh to Stone (earned), Waves of Exhaustion, Harm, Blade Barrier, Creeping Doom (earned) |
| Tier 7 | 43 | Vermilion Nova, Greater Teleportation (earned), Hell Flame | Prismatic Spray (earned), Finger of Death (earned), Waves of Fatigue, Destruction (earned), Sunbeam (earned) |
| Tier 8 | 50 | Astral Smite, Energy Drain, Greater Lethal, Cry of the Banshee, Body of Effulgent Beryl | Polar Ray, Sunburst (earned), Horrid Wilting (earned), Holy Word (earned), Holy Aura (earned), Earthquake (earned) |
| Tier 9 | 57 | Grasp Heart (earned), Nuclear Blast, Black Hole | Power Word: Stun (earned), Power Word: Kill (earned), Whirlwind (earned) |
| Tier 10 | 64 | Reality Slash (earned), Implosion, True Death, Temporal Stasis, Maximize Magic, Meteor Fall | none (plus normal WoW class spells learned at 64-70) |
| Super-Tier | 71 | Fallen Down, Creation, Tribute of the Abyss, Wish of the Stars (all earned) | Storm of Vengeance (earned) |

Compared with the old prototype, an Overlord or D&D spell keeps its tier number but opens at the
first level of that tier on the 7-level ladder (for example old Tier 3 opened at level 10 and now
opens at level 15; Super-Tier opens at 71 instead of 90).

## Tier 1 cantrips (D&D 3.5e, level 1, Core)

The 8 classic D&D 3.5e cantrips are Tier 1 spells that open at level 1. They are **Core**, so they are
learned automatically on login and level-up (and by #dnd learn). Each costs a flat **5 mana**
(ManaCost = 5, ManaCostPct = 0), which is very low but not zero. The other D&D spells cost a
percentage of base mana.

| ID | Cantrip | Tradition | Effect | Cloned from |
|---|---|---|---|---|
| 90385 | Ray of Frost | Arcane | 4-6 Frost damage to the target (Frostbolt's slow removed) | Frostbolt Rank 1 (116) |
| 90386 | Acid Splash | Arcane | 4-6 Nature damage to the target | Wrath Rank 1 (5176) |
| 90387 | Light | Arcane/Divine | friendly target gains +2 Intellect for 2 min | Arcane Intellect Rank 1 (1459) |
| 90388 | Guidance | Divine | friendly target gains +5 melee and ranged attack power for 30 sec | Blessing of Might Rank 1 (19740) |
| 90389 | Resistance | Arcane/Divine | friendly target gains +5 to all resistances for 2 min | Mark of the Wild Rank 1 (1126) |
| 90390 | Virtue | Divine | shield on a friendly target that absorbs 15 damage for up to 30 sec | Power Word: Shield Rank 1 (17) |
| 90391 | Detect Magic | Arcane | reveals magical auras on the target for 2 min | Detect Magic (2855) |
| 90392 | Mending | Arcane/Divine | instant heal of 10-14 health on a friendly target | Lesser Heal Rank 1 (2050) |

Values are before spell power. Ray of Frost, Acid Splash and Mending have a small 0.1 spell-power coefficient.

IDs 90385-90392 were unused in this repo, on every remote branch, and in the live Spell.dbc. They sit
inside the D&D pack's reserved range 90300-90399. The spells are defined in
patch-pipeline/custom/dnd35_spells.yaml, and sql/custom/33_dnd35_spells.sql is regenerated from it.
sql/custom/34_dnd35_spells_undo.sql now also removes the 8 cantrips.

The cantrips only work in game after the client patch (Patch-A.MPQ) is rebuilt from the YAML and
33_dnd35_spells.sql is applied to the world DB, so the server and client both know spells 90385-90392.
Until then the Lua scripts list them and try to teach them, but they do not exist as spells.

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

Overlord signature spells: Fly (Tier 3), Teleportation and Raise Dead (Tier 5), Wall of Skeleton (Tier 6),
Greater Teleportation (Tier 7), Grasp Heart (Tier 9), Reality Slash (Tier 10), and the Super-Tier rituals
Fallen Down, Creation, Tribute of the Abyss, Wish of the Stars.

D&D 3.5e signature spells: Disintegrate, Flesh to Stone, Creeping Doom (Tier 6); Prismatic Spray,
Finger of Death, Destruction, Sunbeam (Tier 7); Sunburst, Horrid Wilting, Holy Word, Holy Aura,
Earthquake (Tier 8); Power Word: Stun, Power Word: Kill, Whirlwind (Tier 9); Storm of Vengeance (Super-Tier).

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
