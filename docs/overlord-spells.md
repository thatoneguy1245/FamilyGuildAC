# Overlord-inspired spells (Pack 1 + Pack 2)

Family Guild home server (WoW 3.3.5a / AzerothCore). These are original spells *inspired by*
Overlord-style tiered magic and tabletop 3.5e staples. Names are generic fantasy names.

- **Client:** every spell is a new row in `Spell.dbc`, cloned from a stock 3.3.5a player spell so the
  visuals, cast bar, sounds, icon and targeting behave like a normal spell. Built by
  `patch-pipeline/build_patch.sh` from `patch-pipeline/custom/spells.yaml` into `Patch-A.MPQ`.
- **Server:** the same build writes `sql/custom/30_custom_spells.sql` (`spell_dbc` + `spell_bonus_data`).
  Rollback: `sql/custom/91_custom_spells_undo.sql`.
- **Learning:** `#tier all` in chat lists them, and Archivist Pell (Dalaran, Legerdemain Lounge) teaches
  every Overlord spell up to your tier ("Teach me my unlocked Overlord spells.").
  Tier tables: `scripts/lua/familyguild/fg_magic_tiers.lua` and `sql/phase5/magic-tiers/10_magic_tiers.sql`.

ID ranges: 90001 Flare (pipeline test), 90002-90003 Overlord Fireball, **90010-90021 Pack 1**,
**90030-90057 Pack 2** (90030-90065 reserved for Pack 2), 90101+ Phase 3 / Bard.

All spells cost a percentage of base mana (like Pack 1), have no reagents, and have their spell family
cleared so class talents do not change them.

## Complete spellbook

| Tier | Levels | ID | Spell | Type | Effect | Cloned from |
|---|---|---|---|---|---|---|
| Tier 1 | 1-4 | 90010 | Magic Arrow | Nuke (Pack 1) | 22-28 Arcane damage | Arcane Barrage |
| Tier 1 | 1-4 | 90001 | Flare | Nuke (test) | small Fire damage | Fireball |
| Tier 1 | 1-4 | 90030 | Lesser Shield | Shield | Absorbs 40 damage for 60 sec, 8 sec cooldown | Ice Barrier |
| Tier 1 | 1-4 | 90031 | Lesser Healing | Heal | Heals a friendly target for 40-50 | Lesser Heal |
| Tier 2 | 5-9 | 90011 | Acid Arrow | Nuke + DoT (Pack 1) | Nature hit + corrosion over 8 sec | Fireball |
| Tier 2 | 5-9 | 90032 | Greater Resistance | Buff | +40 all resistances for 30 min (friendly target) | Mark of the Wild |
| Tier 2 | 5-9 | 90033 | Arcane Sight | Buff | +8 Intellect for 30 min (friendly target) | Arcane Intellect |
| Tier 3 | 10-16 | 90002/90003 | Fireball (Overlord) | Nuke + AoE | Fire hit, explosion and burn | Fireball |
| Tier 3 | 10-16 | 90012 | Lightning | Nuke (Pack 1) | 125-155 Nature damage | Lightning Bolt |
| Tier 3 | 10-16 | 90034 | Fly | Mobility | +40% movement speed and slow fall for 30 sec, 30 sec cooldown | Levitate |
| Tier 3 | 10-16 | 90035 | Slow | Debuff | -50% movement speed and -30% attack speed for 8 sec | Chains of Ice |
| Tier 4 | 17-23 | 90013 | Crystal Lance | Nuke (Pack 1) | 210-250 Frost damage, instant | Ice Lance |
| Tier 4 | 17-23 | 90036 | Hold Person | CC | Stuns the target for 4 sec, 30 sec cooldown | Hammer of Justice |
| Tier 4 | 17-23 | 90037 | Greater Magic Seal | CC | Roots the target for up to 8 sec (damage may break it) | Entangling Roots |
| Tier 5 | 24-30 | 90014 | Dragon Lightning | Chain nuke (Pack 1) | Nature damage, arcs to 2 more enemies | Chain Lightning |
| Tier 5 | 24-30 | 90038 | Teleportation | Mobility | Blinks forward, clears stuns and roots, 15 sec cooldown | Blink |
| Tier 5 | 24-30 | 90039 | Greater Heal | Heal | Heals a friendly target for 750-900 (3 sec cast) | Greater Heal |
| Tier 5 | 24-30 | 90057 | Raise Dead | Resurrection | Brings a dead player back to life with 2,200 health and 1,650 mana (targets the corpse, cannot be cast in combat) | Resurrection (Rank 7) |
| Tier 6 | 31-37 | 90015 | Wall of Force | Shield (Pack 1) | Absorbs 1,200 damage | Ice Barrier |
| Tier 6 | 31-37 | 90040 | Wall of Skeleton | Defensive | +1,500 armor and 120 damage to melee attackers, 10 min | Thorns |
| Tier 6 | 31-37 | 90041 | Call Greater Thunder | AoE | 500-600 Nature damage around you + knockback | Thunderstorm |
| Tier 7 | 38-46 | 90016 | Vermilion Nova | AoE (Pack 1) | Fire AoE + burn | Flamestrike |
| Tier 7 | 38-46 | 90042 | Greater Teleportation | Mobility | Blinks forward, clears stuns/roots, +50% speed for 5 sec, 12 sec cooldown | Blink |
| Tier 7 | 38-46 | 90043 | Hell Flame | Nuke + DoT | 900-1,050 Fire damage + 800 Fire over 15 sec | Immolate |
| Tier 8 | 47-56 | 90017 | Astral Smite | Nuke + DoT (Pack 1) | Holy damage + sear | Holy Fire |
| Tier 8 | 47-56 | 90018 | Energy Drain | Drain (Pack 1) | Shadow damage, heals you | Death Coil |
| Tier 8 | 47-56 | 90044 | Greater Lethal | Heal | Heals a friendly target for 2,400-2,800 | Greater Heal |
| Tier 8 | 47-56 | 90045 | Cry of the Banshee | AoE + CC | 800-950 Shadow damage around you, enemies flee up to 8 sec | Psychic Scream |
| Tier 8 | 47-56 | 90046 | Body of Effulgent Beryl | Shield | Absorbs 3,000 damage for 60 sec, 30 sec cooldown | Ice Barrier |
| Tier 9 | 57-69 | 90019 | Grasp Heart | Nuke + stun (Pack 1) | Shadow damage + 3 sec stun | Mind Blast |
| Tier 9 | 57-69 | 90047 | Nuclear Blast | AoE | 2,200-2,600 Fire damage around you, -50% slow, knockback | Blast Wave |
| Tier 9 | 57-69 | 90048 | Black Hole | AoE + CC | 2,000-2,400 Shadow damage at target area, 3 sec stun | Shadowfury |
| Tier 10 | 70-89 | 90020 | Reality Slash | Nuke (Pack 1) | 3,100-3,600 Arcane damage | Starfire |
| Tier 10 | 70-89 | 90049 | Implosion | Nuke | 3,800-4,400 Shadow damage, 12 sec cooldown | Mind Blast |
| Tier 10 | 70-89 | 90050 | True Death | Nuke + curse | 4,000-4,600 Shadow damage, -50% healing received for 10 sec | Holy Fire |
| Tier 10 | 70-89 | 90051 | Temporal Stasis | AoE + CC | 2,500-3,000 Arcane damage at target area, 6 sec stun, 45 sec cooldown | Shadowfury |
| Tier 10 | 70-89 | 90052 | Maximize Magic | Buff | +30% spell damage for 15 sec, 2 min cooldown | Arcane Power |
| Tier 10 | 70-89 | 90053 | Meteor Fall | AoE | 3,000-3,500 Fire damage at target area + 1,200 burning over 8 sec | Flamestrike |
| Super-Tier | 90-100 | 90021 | Fallen Down | AoE (Pack 1) | Holy pillar + burn, 3 min cooldown | Flamestrike |
| Super-Tier | 90-100 | 90054 | Creation | AoE + CC | 6,000-7,000 Frost damage around you, frozen up to 8 sec, 3 min cooldown | Frost Nova |
| Super-Tier | 90-100 | 90055 | Tribute of the Abyss | AoE + CC | 7,000-8,000 Shadow damage at target area, 5 sec stun, 3 min cooldown | Shadowfury |
| Super-Tier | 90-100 | 90056 | Wish of the Stars | Heal | Restores up to 100,000 health to you and party members within 10 yd (full heal), 5 min cooldown | Holy Nova |

Totals: Pack 1 = 12 spells, Pack 2 = 28 spells, 40 Overlord spells in all
(plus Flare and the Overlord Fireball pair from earlier phases).

## Design notes

- Damage, healing and absorbs follow Pack 1's tier ladder, with AoE spells a bit lower per target than
  single-target nukes of the same tier. Spell-power scaling is set per spell in `spell_bonus_data`.
- Values are base damage/healing before spell power.
- Raise Dead (90057) is included in Tier 5 alongside Greater Heal. It is a clone of the stock Priest
  Resurrection (Rank 7, 48171), so it keeps the corpse target flag and the resurrect effect; there was no
  mechanical reason to leave it out. It returns the target with the stock 2,200 health / 1,650 mana.
- Black Hole stuns enemies in the area instead of pulling them in (3.3.5a has no simple "pull" spell effect).
- Wish of the Stars is a full party heal; it does not also add a stat buff.
- The Overlord summoning spell with a mythos name is renamed **Tribute of the Abyss**.

## Build

```bash
cd patch-pipeline
./build_patch.sh --client "/path/to/WoW copy"      # writes build/Patch-A.MPQ and sql/custom/30_custom_spells.sql
python3 -m unittest                                # pipeline tests
```
