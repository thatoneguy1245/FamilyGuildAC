# Boss & NPC Spells for Players (90070-90085)

David asked: *"Are there any spells cast by NPCs or bosses that should be usable by players to match this new world?"*

Yes. This pack adds **16 player-safe versions of iconic boss and NPC spells** from Classic, TBC and WotLK.
Spell IDs **90070-90085** are reserved for this pack. It does not touch Pack 1 (90010-90021), Pack 2 (90030-90057) or Phase 3/Bard (90101-90155).

## How the audit was done

``Spell.dbc`` was extracted from the box copy of ``patch-enUS-3.MPQ`` (3.3.5a, 49,839 rows) and searched by name for the
boss abilities in the brief. For each candidate the effects, implicit targets, attributes, triggered spells,
visual and icon were checked.

Boss spells are usually **not** safe to hand to players as-is:

- Many are encounter helpers: summons (Shadow Fissure 27810/57579 summon a fissure creature), script effects,
  force-casts, teleports, or trigger chains (Cosmic Smash 62301 -> 62304 -> 62311).
- Many do raid-scaled damage (20,000-40,000), have no mana cost, cast time or cooldown, or carry effects that only
  make sense for a boss (Harvest Soul's end-of-channel follow-up trigger 68986).
- Some names in the brief do not exist in 3.3.5a ``Spell.dbc``: *Lava Wave*, *Gravity Crush*, *Maddening Gaze*,
  *Deep Breath* (only "Deep Breath Timer") and *Chains of the Lich*. Closest real spells were used instead
  (see the table).

So every entry **clones a clean stock player spell** (player targeting, enemy-only AoE, player GCD/range) and
**borrows the boss spell's SpellVisualID and SpellIconID**, then sets player damage, mana cost, cast time and cooldown.
All entries also clear the clone's shapeshift masks (Mind Blast needs Shadowform), level requirements, category
cooldowns, rune power type (Death and Decay) and spell family flags (so class talents/glyphs do not alter them).

## The 16 spells

| ID | Name | Tier (unlock level) | Boss / NPC visual source (Spell.dbc ID, visual) | Player clone (mechanics) | Effect |
|---|---|---|---|---|---|
| 90070 | Lichbound Chains | Tier 4 (17) | Chains of Ice (45524, vis 14) - stand-in for "Chains of the Lich" | Entangling Roots 53308 | Roots one enemy up to 8 s + light Frost damage over time |
| 90071 | Frost Breath | Tier 5 (24) | Frost Breath, Sindragosa (73061, vis 14711) | Cone of Cold 42931 | Frontal cone Frost damage + 50% slow |
| 90072 | Deep Flame Breath | Tier 6 (31) | Flame Breath, dragon NPCs (8873, vis 1483) - stand-in for "Deep Breath" | Dragon's Breath 42950 | Frontal cone Fire damage + disorient |
| 90073 | Harvest Soul | Tier 6 (31) | Harvest Soul, Lich King (68980, vis 14539) | Drain Life 47857 | 6 s channel, Shadow damage each second, heals you |
| 90074 | Frost Blast | Tier 7 (38) | Frost Blast, Kel'Thuzad (27808, vis 7545) | Mind Blast 48127 + stun | Frost damage + 3 s stun (icy tomb) |
| 90075 | Eye Beam | Tier 7 (38) | Eye Beam, Tharon'ja (49544, vis 10902) | Drain Life 47857 | 5 s channel, Nature damage each second, heals you |
| 90076 | Soul Reaper | Tier 8 (47) | Soul Reaper, Lich King (69409, vis 14661) | Immolate 47811 | Instant Shadow hit + Shadow damage every second for 5 s |
| 90077 | Arcane Storm | Tier 8 (47) | Arcane Storm, Malygos (57459, vis 12425) | Arcane Explosion 42921 | Arcane damage to enemies within 10 yd of you |
| 90078 | Shadow Fissure | Tier 8 (47) | Shadow Fissure, Obsidian Sanctum (57579, vis 13332) | Death and Decay 49938 | Ground area, Shadow damage every second for 10 s |
| 90079 | Remorseless Winter | Tier 9 (57) | Remorseless Winter, Lich King (68981, vis 14540) | Frost Nova 42917 | Frost damage to enemies within 10 yd + freeze |
| 90080 | Shadow Trap | Tier 9 (57) | Shadow Trap, Lich King encounter (73529, vis 15488) | Blast Wave 42945 | Shadow damage around you + knockback + slow |
| 90081 | Lava Surge | Tier 9 (57) | Lava Burst (51505, vis 11565) - stand-in for "Lava Wave" | Blast Wave 42945 | Fire damage around you + knockback + slow |
| 90082 | Defile | Tier 10 (70) | Defile, Lich King (72754, vis 15359) | Death and Decay 49938 | Ground area, Shadow damage every second for 10 s |
| 90083 | Plasma Blast | Tier 10 (70) | Plasma Blast, Mimiron (62997, vis 13313) | Drain Life 47857 | 6 s channel, Spellfire (Fire+Arcane) damage each second, heals you |
| 90084 | Gravity Crush | Tier 10 (70) | Gravity Bomb, XT-002 (63024, vis 13323) - stand-in for "Gravity Crush" | Mind Blast 48127 + stun | Arcane damage + 3 s stun |
| 90085 | Cosmic Smash | Super-Tier (90) | Cosmic Smash, Algalon (62311, vis 12747) | Flamestrike 42926 | Ground-targeted Fire blast + burning ground, 2 min cooldown |

Not included: *Lunatic Gaze* (Yogg-Saron, 64163), the closest match for "Maddening Gaze". A plain version would
just duplicate Arcane Storm / Shadow Trap. It can be added later as 90086.

Damage is tuned to sit alongside the existing Overlord tier spells of the same tier. Like those spells, the numbers
are **not yet rescaled to the new level-100 exponential curve**.

### Differences from the boss originals (intentional)

- Harvest Soul, Eye Beam and Plasma Blast heal the caster for the damage drained (Drain Life mechanic) and do not
  execute or banish the target at the end of the channel.
- Remorseless Winter is an instant nova with a freeze, not a 60 s storm.
- Shadow Fissure and Defile are persistent ground areas (Death and Decay mechanic) rather than summoned creatures.
- Soul Reaper deals its extra damage as a 5-second Shadow damage-over-time instead of one delayed hit.
- Gravity Crush stuns rather than lifting the target into the air.

## Files

- ``patch-pipeline/custom/boss_spells.yaml`` - declarative definitions.
- ``patch-pipeline/build_patch.py`` - now also loads every other ``custom/*_spells.yaml`` into the same ``Spell.dbc``.
  Each extra pack's SQL is written to its own file (``boss_spells.yaml`` -> ``sql/custom/31_boss_spells.sql``),
  so ``sql/custom/30_custom_spells.sql`` and ``custom/spells.yaml`` are unchanged and this branch does not conflict with PR #15.
- ``sql/custom/31_boss_spells.sql`` - generated server rows (``spell_dbc`` + ``spell_bonus_data``), safe to run twice.
- ``sql/custom/32_boss_spells_undo.sql`` - rollback, removes only 90070-90085.
- ``scripts/lua/familyguild/fg_boss_spells.lua`` - ``#boss`` / ``#boss list`` and ``#boss learn``, plus a level-up notice.

### Learning the spells

- ``#boss`` or ``#boss list``: lists all 16 spells with tier, unlock level and whether you know them.
- ``#boss learn``: teaches every boss spell unlocked at or below your Magic Tier.

Archivist Pell: Eluna keeps only one gossip handler per creature event, and ``fg_magic_tiers.lua`` already owns
Pell's gossip menu. A second gossip handler in ``fg_boss_spells.lua`` would replace the Magic Tiers menu, so the
Pell option is **not** wired up in this PR. The clean way is one extra menu line inside ``fg_magic_tiers.lua``
("Teach me my unlocked boss spells."), which PR #15 is also editing; add it after PR #15 merges.

The client also needs a ``Patch-A.MPQ`` built with this branch so the new spells have names, icons and visuals.

## Verification

See ``docs/boss-spells-verification.log``.
