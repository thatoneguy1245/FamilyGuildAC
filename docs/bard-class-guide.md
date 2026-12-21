# Family Guild — Bard Class Guide (D&D 3.5e / Overlord)

The **Bard** (Class ID `12`, chat color `#F5C242` warm gold/amber) brings the classic D&D 3.5e and *Overlord* arcane minstrel & battlefield commander into Family Guild's WotLK 3.3.5a server.

## Overview

- **Playable Races:** **All 11 playable races** (all 10 stock WotLK races + **Duskborn** — 132 total race/class combinations across the server).
- **Resource:** Mana (`power_type: 0`).
- **Armor:** Cloth & Leather.
- **Weapons:** One-Handed Swords, Daggers, Bows, Crossbows, Wands, and Staves.
- **Role:** Hybrid party buffer, sonic spellcaster, secondary healer, and crowd-control specialist.
- **Starting Location:** Family Guild shared Mulgore start (Camp Narache).
- **Level 1–100 Scaling:** Follows the Family Guild Overlord smooth exponential curve (**BaseHP +15.0%/lvl**, **BaseMana +12.0%/lvl**, **Primary Stats +8.0%/lvl**, peaking at 46,847 Intellect at level 100 — safely below AzerothCore's 65,535 `uint16` limit).

## Learning Bard Spells In-Game

New Bards start at level 1 with **Sonic Chord**, **Inspire Courage**, and **Soothing Melody** already on their action bar. As you level up, `fg_bard_spells.lua` notifies you whenever new songs unlock:

- `#bard` or `#bard list` — View all 16 Bard spells, their unlock levels, and which ones you already know.
- `#bard learn` — Instantly learn every Bard spell unlocked at or below your current level.

## Full Bard Spell Kit (`90120`–`90135`)

| Spell ID | Level | Name | Category | D&D 3.5e / Overlord Inspiration & Effect |
|---:|---:|---|---|---|
| `90120` | 1 | **Sonic Chord** | Sonic Offense | Starter sonic bolt dealing crisp harmonic damage (24–30 base). |
| `90121` | 1 | **Inspire Courage** | Bardic Music | Iconic battle anthem: increases all ally attributes by **+10%** for 10 min (scales cleanly to level 100). |
| `90122` | 1 | **Soothing Melody** | Healing | *Cure Light Wounds* — melodic heal restoring 54–63 base health. |
| `90123` | 6 | **Fascinate** | Control | Entrances a target in a musical trance, incapacitating them until damaged. |
| `90124` | 10 | **Countersong** | Bardic Music | Resonant counter-harmony that dispels up to 2 magical effects. |
| `90125` | 14 | **Shatter** | Sonic Offense | Instant discordant shockwave blasting the target for 85–102 sonic damage. |
| `90126` | 18 | **Inspire Competence** | Bardic Music | Quickens an ally's focus: **+20% spell casting speed** and **-20% mana cost** for 15 sec. |
| `90127` | 22 | **Sound Burst** | Sonic Offense | Concussive AoE chord dealing 350–399 sonic damage and **stunning** enemies within 8 yards for 3 sec. |
| `90128` | 28 | **Resonant Mend** | Healing | *Cure Serious Wounds* — rich harmonic heal (380–429 base) that chains to nearby wounded allies. |
| `90129` | 34 | **Haste Tempo** | Bardic Music | Blistering war-march: **+30% melee, ranged, and spell haste** for the entire party for 40 sec. |
| `90130` | 40 | **Dirge of Doom** | Control | Ominous funeral chord that strikes nearby enemies with dread, causing them to flee. |
| `90131` | 46 | **Inspire Greatness** | Bardic Music | Epic heroic saga: increases an ally's **Stamina by +200** for 30 min. |
| `90132` | 52 | **Song of Freedom** | Bardic Music | Breaks roots and snares and grants **immunity to movement-impairing effects** for 6 sec. |
| `90133` | 58 | **Inspire Heroics** | Bardic Music | Grand heroic symphony: **+1,000 Armor**, **+50 all attributes**, and **+75 all resistances** for 30 min. |
| `90134` | 66 | **Greater Shout** | Sonic Offense | Thunderous frontal sonic cone dealing 700–799 damage and **disorienting** foes in front of the Bard. |
| `90135` | 75 | **Irresistible Rhythm** | Control | Forces an unstoppable beat onto an enemy, locking them in a helpless **6-second stun**. |

## Technical Notes

- **Core Patch:** `phase3-custom-race-class/core-patch/azerothcore-duskborn-runecaster.patch` adds `CLASS_BARD = 12`, bumps `MAX_CLASSES` from `12` to `13`, updates all `MAX_CLASSES` arrays (`Player.cpp`, `StatSystem.cpp`, `spell_item.cpp`), updates `EnumUtils<Classes>`, `CLASSMASK_ALL_PLAYABLE`, and `CLASSMASK_WAND_USERS`, and safely maps custom classes to valid stock GameTable (`gt*.dbc`) slots for crit, dodge, combat rating, and regen calculations.
- **Client Patch:** Included automatically when building `Patch-B.MPQ` with `phase3-custom-race-class/scripts/build_race_class_patch.py`.
