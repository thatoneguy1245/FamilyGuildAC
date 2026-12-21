# Family Guild — Bard Class Guide (D&D 3.5e / Overlord)

The **Bard** (Class ID `12`, chat color `#F5C242` warm gold/amber) brings the classic D&D 3.5e and *Overlord* arcane minstrel & battlefield commander into Family Guild's WotLK 3.3.5a server.

## Overview

- **Playable Races:** **All 11 playable races** (all 10 stock WotLK races + **Duskborn** — 132 total race/class combinations across the server).
- **Resource:** Mana (`power_type: 0`).
- **Armor Proficiencies:** Cloth & Leather.
- **Weapon Proficiencies:** One-Handed Swords, One-Handed Maces, Daggers, Bows, Crossbows, Wands, and Staves (plus Defense, Unarmed, Riding, and all shared professions in `SkillRaceClassInfo.dbc`).
- **Starter Gear:** Worn Shortsword, Worn Shortbow + 200 Rough Arrows, Thug Shirt/Pants/Boots, Hearthstone, Refreshing Spring Water, and Darnassian Bleu (with valid starting outfits for all 11 races × 2 genders in `CharStartOutfit.dbc`).
- **Role:** Hybrid party buffer, sonic spellcaster, secondary healer/resurrector, illusionist, and crowd-control specialist.
- **Starting Location:** Family Guild shared Mulgore start (Camp Narache).
- **Level 1–100 Scaling:** Follows the Family Guild Overlord smooth exponential curve (**BaseHP +15.0%/lvl**, **BaseMana +12.0%/lvl**, **Primary Stats +8.0%/lvl**, peaking at 46,847 Intellect at level 100 — safely below AzerothCore's 65,535 `uint16` limit).

## Learning Bard Spells In-Game

New Bards start at level 1 with **Sonic Chord**, **Inspire Courage**, and **Soothing Melody** already on their action bar. As you level up (and whenever you log in with unlearned songs available), `fg_bard_spells.lua` notifies you automatically:

- `#bard` or `#bard list` — View all **33 Bard spells**, their unlock levels, categories, and which ones you already know.
- `#bard learn` — Instantly learn every Bard spell unlocked at or below your current level.

### Talents, Glyphs & Level 1–100 Progression

Because custom Class ID `12` does not have a stock 3.3.5a client talent tree or class-specific glyph set, Bard progression is driven by:
1. **33-spell D&D 3.5e / Overlord repertoire (`#bard learn`)** spanning Levels 1–80 across every role (offense, party buffs, single-target & AoE healing, resurrection, defensives, illusion, mobility, and CC).
2. **Overlord Magic Tiers (`#tier all` / Archivist Pell in Dalaran)**, which unlock Tier 1 through Tier 10 and Super-Tier magic all the way to Level 100.
3. *(Optional future addition)* A dedicated Dalaran Bard Trainer NPC can be added later if you want an in-world trainer alongside `#bard learn`.

## Full Bard Spell Kit (`90120`–`90152`, 33 Spells)

| Spell ID | Level | Name | Category | D&D 3.5e / Overlord Inspiration & Effect |
|---:|---:|---|---|---|
| `90120` | 1 | **Sonic Chord** | Sonic Offense | Starter sonic bolt dealing crisp harmonic damage (24–30 base). |
| `90121` | 1 | **Inspire Courage** | Bardic Music | Iconic battle anthem: increases all ally attributes by **+10%** for 10 min (scales cleanly to level 100). |
| `90122` | 1 | **Soothing Melody** | Healing | *Cure Light Wounds* — melodic heal restoring 54–63 base health. |
| `90149` | 3 | **Dissonant Chord** | Sonic Offense | Instant lingering discordant DoT dealing sonic damage over 18 sec. |
| `90136` | 4 | **Feather Fall** | Utility | Slows falling speed for 30 sec (reagent-free). |
| `90123` | 6 | **Fascinate** | Control | Entrances a target in a musical trance, incapacitating them until damaged. |
| `90140` | 8 | **Shadow Walk** | Mobility | Steps along the edge of shadow, increasing movement speed by **+70%** for 15 sec. |
| `90124` | 10 | **Countersong** | Bardic Music | Resonant counter-harmony that dispels up to 2 magical effects. |
| `90137` | 12 | **Blur** | Defensive | Illusory haze increasing **Dodge by +50%** and reducing ranged hit chance against you by 25% for 15 sec. |
| `90125` | 14 | **Shatter** | Sonic Offense | Instant discordant shockwave blasting the target for 85–102 sonic damage. |
| `90145` | 16 | **Heroism** | Bardic Music | Inspires martial prowess in an ally: **+550 melee & ranged Attack Power** for 10 min. |
| `90126` | 18 | **Inspire Competence** | Bardic Music | Quickens an ally's focus: **+20% spell casting speed** and **-20% mana cost** for 15 sec. |
| `90141` | 20 | **Dimension Door** | Mobility | Teleports the Bard **20 yards forward**, breaking stuns and bonds. |
| `90127` | 22 | **Sound Burst** | Sonic Offense | Concussive AoE chord dealing 350–399 sonic damage and **stunning** enemies within 8 yards for 3 sec. |
| `90138` | 24 | **Mirror Ward** | Defensive | Shimmering illusory duplicates forming an arcane shield that **absorbs 2,500 damage** for 1 min. |
| `90142` | 26 | **Dispel Magic** | Utility | Unravels hostile enchantments on an enemy, purging up to **2 beneficial magic buffs**. |
| `90128` | 28 | **Resonant Mend** | Healing | *Cure Serious Wounds* — rich harmonic heal (380–429 base) that chains to nearby wounded allies. |
| `90146` | 30 | **Reviving Aria** | Healing | Solemn bardic resurrection song that brings a fallen ally back to life (out of combat). |
| `90143` | 32 | **Silence** | Control | Zone of dead air that **silences** an enemy for 5 sec and interrupts spellcasting. |
| `90129` | 34 | **Haste Tempo** | Bardic Music | Blistering war-march: **+30% melee, ranged, and spell haste** for the entire party for 40 sec. |
| `90139` | 36 | **Invisibility** | Illusion | Fades from sight over 3 sec, turning invisible for 20 sec and dropping threat. |
| `90144` | 38 | **Song of Rest** | Bardic Music | Restorative lullaby surging a friendly target's **mana regeneration by 225%** over 10 sec. |
| `90130` | 40 | **Dirge of Doom** | Control | Ominous funeral chord that strikes nearby enemies with dread, causing them to flee. |
| `90147` | 44 | **Mass Soothing Melody** | Healing | *Mass Cure Moderate Wounds* — sweeping party chorus healing all party members within 30 yards for 2,091–2,208. |
| `90131` | 46 | **Inspire Greatness** | Bardic Music | Epic heroic saga: increases an ally's **Stamina by +200** for 30 min. |
| `90150` | 48 | **Slow Tempo** | Control | Warps battle rhythm: **-60% movement speed**, **-60% melee attack speed**, and **+30% cast time** for 15 sec. |
| `90132` | 52 | **Song of Freedom** | Bardic Music | Breaks roots and snares and grants **immunity to movement-impairing effects** for 6 sec. |
| `90148` | 56 | **Good Hope** | Bardic Music | Radiant party morale anthem: **+120 Intellect** to the entire party for 1 hour (reagent-free). |
| `90133` | 58 | **Inspire Heroics** | Bardic Music | Grand heroic symphony: **+1,000 Armor**, **+50 all attributes**, and **+75 all resistances** for 30 min. |
| `90151` | 62 | **Paralytic Note** | Control | *Hold Person* — piercing harmonic chord that **roots** an enemy in place and deals sonic damage over 27 sec. |
| `90134` | 66 | **Greater Shout** | Sonic Offense | Thunderous frontal sonic cone dealing 700–799 damage and **disorienting** foes in front of the Bard. |
| `90135` | 75 | **Irresistible Rhythm** | Control | Forces an unstoppable beat onto an enemy, locking them in a helpless **6-second stun**. |
| `90152` | 80 | **Crescendo** | Sonic Offense | Devastating capstone sonic detonation dealing **2,000–2,249 instant sonic damage**. |

## Technical Notes

- **Core Patch:** `phase3-custom-race-class/core-patch/azerothcore-duskborn-runecaster.patch` adds `CLASS_BARD = 12`, bumps `MAX_CLASSES` from `12` to `13`, updates all `MAX_CLASSES` arrays (`Player.cpp`, `StatSystem.cpp`, `spell_item.cpp`), updates `EnumUtils<Classes>`, `CLASSMASK_ALL_PLAYABLE`, and `CLASSMASK_WAND_USERS`, and safely maps custom classes to valid stock GameTable (`gt*.dbc`) slots for crit, dodge, combat rating, and regen calculations.
- **Client Patch:** Included automatically when building `Patch-B.MPQ` with `phase3-custom-race-class/scripts/build_race_class_patch.py`.
