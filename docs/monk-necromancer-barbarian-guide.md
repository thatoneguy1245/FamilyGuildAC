# Monk, Necromancer, and Barbarian Class Guide (Family Guild Phase 3)

Family Guild Phase 3 expands the playable roster to **15 classes across all 11 playable races (165 race/class combinations)** by adding **Monk (Class ID 13)**, **Necromancer (Class ID 14)**, and **Barbarian (Class ID 15)**. All three classes use the Overlord 1–100 smooth exponential stat curve (BaseHP +15%/lvl, BaseMana +12%/lvl, Primary Stats +8%/lvl), start in Mulgore (Camp Narache), and feature reagent-free ability kits with player-proportioned WotLK 3.3.5a visuals.

## Quick Reference

| Class | ID | Resource | Chat Color | Proficiencies | In-Game Commands |
|---|---:|---|---|---|---|
| **Monk** | 13 | Energy (`3`) | Jade Green (`#00FF96`) | Cloth, Leather, Unarmed, Fist Weapons, Staves, 1H Swords/Maces/Axes, Polearms | `#monk list`, `#monk learn` |
| **Necromancer** | 14 | Mana (`0`) | Necrotic Teal (`#5CE1E6`) | Cloth, Staves, Daggers, 1H Swords, Wands | `#necro list`, `#necro learn` |
| **Barbarian** | 15 | Rage (`1`) | Crimson Orange (`#E05A2B`) | Cloth, Leather, Mail, 1H/2H Axes, 1H/2H Maces, 1H/2H Swords, Polearms, Thrown, Bows | `#barb list`, `#barb learn` |

All three classes also receive automatic login and level-up reminders from `scripts/lua/familyguild/fg_extra_classes.lua` whenever new abilities unlock.

---

## Monk (Class ID 13 — Energy, 28 Abilities: `90200`–`90227`)

Blends iconic modern WoW Monk martial arts (*Tiger Palm, Blackout Kick, Rising Sun Kick, Spinning Crane Kick, Roll, Flying Serpent Kick, Fists of Fury, Touch of Karma, Zen Meditation, Soothing Mist, Diffuse Magic, Fortifying Brew, Touch of Death*) with Overlord-inspired inner-ki techniques (*Iron Skin, Instant Counter, Inner Ki Surge, Ki Strike, Palm of Ruin*). All unarmed strikes work with bare fists or equipped weapons.

| Spell ID | Level | Ability | Role / Description |
|---:|---:|---|---|
| `90200` | 1 | **Tiger Palm** | Swift open-palm ki strike (starter) |
| `90201` | 1 | **Soothing Mist** | Restorative jade ki heal (starter) |
| `90202` | 4 | **Roll** | Agile forward tumbling dash |
| `90203` | 8 | **Blackout Kick** | Heavy spinning roundhouse kick |
| `90204` | 12 | **Leg Sweep** | AoE sweeping knockdown stun |
| `90205` | 16 | **Detox** | Cleanse poison, disease, and magic |
| `90206` | 20 | **Spear Hand Strike** | Interrupt enemy spellcasting |
| `90207` | 24 | **Ki Sprint** | Unarmored ki movement speed burst |
| `90208` | 28 | **Stunning Fist** | Focused pressure-point stun |
| `90209` | 32 | **Rising Sun Kick** | High-impact upward ki kick |
| `90210` | 36 | **Spinning Crane Kick** | Whirling AoE melee kick |
| `90211` | 40 | **Paralysis** | Incapacitate target until damaged |
| `90212` | 44 | **Iron Skin** | Harden body with ki to halve damage |
| `90213` | 48 | **Instant Counter** | Fluid martial evasion stance |
| `90214` | 52 | **Chi Wave** | Ranged jade ki bolt |
| `90215` | 56 | **Diffuse Magic** | Shed harmful spells and resist magic |
| `90216` | 60 | **Flying Serpent Kick** | High-speed gap closer behind foe |
| `90217` | 64 | **Zen Meditation** | Rapidly regenerate Energy |
| `90218` | 68 | **Inner Ki Surge** | Attack speed & extra-target cleave |
| `90219` | 72 | **Chi Burst** | Party-wide restorative emerald wave |
| `90220` | 76 | **Fortifying Brew** | Temporarily surge maximum health |
| `90221` | 80 | **Touch of Karma** | Protective ki absorb barrier |
| `90222` | 84 | **Ki Strike** | Sunder enemy armor with compressed ki |
| `90223` | 88 | **Empty Body** | Vanish from combat into stealth |
| `90224` | 91 | **Slow Fall** | Drift gently downward from any height |
| `90225` | 94 | **Fists of Fury** | Blinding cascade of rapid palm strikes |
| `90226` | 97 | **Palm of Ruin** | Devastating compressed-ki shockwave |
| `90227` | 100 | **Touch of Death** | Lethal ki finisher on wounded foes |

---

## Necromancer (Class ID 14 — Mana, 26 Spells: `90230`–`90255`)

A dedicated D&D 3.5e / Overlord dark caster specializing in undead summoning (*Animate Dead*, *Create Greater Undead*), life-drain sustain, necrotic plagues, curses, fear control, and Lich-themed utility (*Lich Form*, *Finger of Death*, *Horrid Wilting*, *Wail of the Banshee*). All spells cost Mana with zero reagents or runes.

| Spell ID | Level | Spell | Role / Description |
|---:|---:|---|---|
| `90230` | 1 | **Chill Touch** | Grave-cold necrotic shadow bolt (starter) |
| `90231` | 1 | **Bone Armor** | Protective bone-ward armor & spell power (starter) |
| `90232` | 4 | **Ray of Enfeeblement** | Reduce enemy attack power |
| `90233` | 8 | **Cause Fear** | Send target fleeing in terror |
| `90234` | 12 | **Animate Dead** | Raise an undead servant |
| `90235` | 16 | **Bone Spear** | Instant piercing bone-and-shadow lance |
| `90236` | 20 | **Vampiric Touch** | Drain health from the target |
| `90237` | 24 | **Contagion** | Virulent necrotic disease DoT |
| `90238` | 28 | **Spectral Hand** | Ghostly grasp slowing enemy movement |
| `90239` | 32 | **Blindness** | Disorient enemy in grave darkness |
| `90240` | 36 | **Death Ward** | Absorb incoming shadow damage |
| `90241` | 40 | **Enervation** | Heavy negative-energy shadow blast |
| `90242` | 44 | **Siphon Soul** | Drain mana from target |
| `90243` | 48 | **Corpse Explosion** | Volatile AoE necrotic detonation |
| `90244` | 52 | **Ghoul Touch** | Horrify target and heal caster |
| `90245` | 56 | **Unholy Blight** | Escalating necrotic curse DoT |
| `90246` | 60 | **Create Greater Undead** | Summon a legion of risen undead |
| `90247` | 64 | **Howl of Terror** | AoE fear around caster |
| `90248` | 68 | **Circle of Death** | Channeled AoE shadow devastation |
| `90249` | 72 | **Shadow Shield** | Protective bone-and-shadow barrier |
| `90250` | 76 | **Soul Bind** | Resurrect a fallen ally |
| `90251` | 80 | **Lich Form** | Undead aspect: immune to fear/charm/sleep |
| `90252` | 85 | **Finger of Death** | Shield-piercing lethal necrotic ray |
| `90253` | 90 | **Horrid Wilting** | Ground-targeted AoE necrotic decay |
| `90254` | 95 | **Dark Transformation** | Spell haste and reduced mana costs |
| `90255` | 100 | **Wail of the Banshee** | Capstone AoE shadow burst and stun |

---

## Barbarian (Class ID 15 — Rage, 26 Abilities: `90260`–`90285`)

A ferocious standalone Rage berserker with stance-free weapon abilities, progressive Rage tiers (*Barbarian Rage*, *Greater Rage*, *Mighty Rage*), primal mobility (*Fast Movement*, *Mighty Charge*, *Wild Lunge*), party warcries, defensive instincts (*Uncanny Dodge*, *Iron Hide*, *Indomitable Will*), and devastating AoE finishers.

| Spell ID | Level | Ability | Role / Description |
|---:|---:|---|---|
| `90260` | 1 | **Brutal Strike** | Heavy Rage-empowered melee strike (starter) |
| `90261` | 1 | **Barbarian Rage** | Primal damage boost and fear immunity (starter) |
| `90262` | 4 | **Primal Surge** | Generate immediate Rage |
| `90263` | 8 | **Mighty Charge** | Gap-closing stun that builds Rage |
| `90264` | 12 | **Reckless Cleave** | Two-target sweeping melee cleave |
| `90265` | 16 | **Crippling Blow** | Severely slow enemy movement |
| `90266` | 20 | **Warcry** | Party-wide attack power buff |
| `90267` | 24 | **Sundering Blow** | Shred enemy armor |
| `90268` | 28 | **Fast Movement** | Untamed barbarian sprint burst |
| `90269` | 32 | **Intimidating Roar** | AoE fear around caster |
| `90270` | 36 | **Uncanny Dodge** | Instinctive dodge surge |
| `90271` | 40 | **Overhead Smash** | Crushing blow reducing enemy healing |
| `90272` | 44 | **Whirlwind Frenzy** | Spinning AoE melee cleave |
| `90273` | 48 | **Iron Hide** | Heavy physical damage reduction |
| `90274` | 52 | **Indomitable Will** | Break and resist fear/CC |
| `90275` | 56 | **Wild Lunge** | In-combat gap closer and stun |
| `90276` | 60 | **Greater Rage** | Massive critical strike surge |
| `90277` | 64 | **Bloodlust Frenzy** | Savage strike with self-healing |
| `90278` | 68 | **Seismic Slam** | Frontal cone AoE shockwave stun |
| `90279` | 72 | **Executioner's Axe** | Devastating execute below 20% HP |
| `90280` | 76 | **Rallying Shout** | Party-wide maximum health buff |
| `90281` | 80 | **Second Wind** | Rapid battlefield health regeneration |
| `90282` | 85 | **Savage Blow** | Heavy physical bleed DoT |
| `90283` | 90 | **Mighty Rage** | Massive temporary max health surge |
| `90284` | 95 | **Titan's Grip Strike** | Colossal melee weapon slam |
| `90285` | 100 | **Bladestorm Rampage** | Capstone unstoppable spinning storm |
