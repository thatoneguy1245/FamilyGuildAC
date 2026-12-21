# Family Guild Custom Playable Races Guide (Phase 3)

Family Guild unlocks **12 custom & NPC-model playable races** alongside the 10 stock WotLK 3.3.5a races for a total of **22 playable races**. Combined with all **15 playable classes** (10 stock + Runecaster, Bard, Monk, Necromancer, Barbarian), every race can play every class (**330 race/class combinations**, **660 gender outfits**).

All 22 playable race IDs stay at or below **27** so every race bit (`1 << (raceId - 1)`) fits cleanly inside AzerothCore's 32-bit `RACEMASK` (`0x07E4DFFF`).

## Full Roster (Duskborn + 11 Overlord & D&D Races)

| Race ID | Race | Faction | Model / Rig (M / F Display IDs) | Armor Display | Stat Modifiers (Str/Agi/Sta/Int/Spi) | Passive Racial | Active Racial |
|---:|---|---|---|---|---|---|---|
| 12 | **Duskborn** | Horde | Blood Elf rig (`15476` / `15475`) | **Full armor** | -2 / 0 / +1 / +3 / +1 | `90101` **Lantern's Grace** | `90102` **Dusklight Pulse** |
| 9 | **Goblin** | Horde | Stock Goblin (`6894` / `6895`) | NPC model (weapons show) | -3 / +2 / 0 / +3 / 0 | `90400` **Scrapper's Wit** (+5% Intellect) | `90401` **Rocket Dash** (+70% speed burst) |
| 13 | **Lizardfolk** | Horde | Stock Naga (`17402` / `17403`) | NPC model (weapons show) | +2 / +1 / +2 / -1 / -1 | `90402` **Armored Scales** (+5% Base Health) | `90403` **Tideborn Lungs** (water breathing) |
| 15 | **Skeleton** | Horde | Stock Skeleton (`17578` / `17579`) | NPC model (weapons show) | -1 / -1 / +1 / +3 / +3 | `90404` **Deathless Frame** (Shadow resist) | `90405` **Undying Resolve** (break Charm/Fear/Sleep) |
| 16 | **Vrykul** | Alliance | Stock Vrykul (`21685` / `21686`) | NPC model (weapons show) | +5 / -2 / +3 / -3 / 0 | `90406` **Giantkin Might** (Stun duration -15%) | `90407` **Nordic Warcry** (Attack Power burst) |
| 19 | **Taunka** | Horde | Stock Taunka (`26316` / `26317`) | **Full armor** | +4 / -3 / +3 / -3 / +2 | `90408` **Tundra Endurance** (Frost resist) | `90409` **Glacial Stomp** (AoE stun) |
| 22 | **Bloodborn** | Horde | Blood Elf / Darkfallen (`15476` / `15475`) | **Full armor** | 0 / +2 / +1 / +2 / -1 | `90410` **Crimson Vitality** (+10% HP regen) | `90411` **Sanguine Siphon** (drain life) |
| 23 | **Fiendborn** | Horde | Draenei / Eredar (`16125` / `16126`) | **Full armor** | +1 / -1 / +1 / +2 / +1 | `90412` **Infernal Ward** (Magic resist) | `90413` **Hellfire Surge** (AoE silence + mana) |
| 24 | **Dark Elf** | Horde | Night Elf / Ashen (`55` / `56`) | **Full armor** | -2 / +4 / -1 / +2 / 0 | `90414` **Underdark Reflexes** (melee/ranged dodge) | `90415` **Veil of Shadows** (stealth in place) |
| 25 | **Frost Dwarf** | Alliance | Dwarf / Frostborn (`53` / `54`) | **Full armor** | +4 / -3 / +3 / -1 / 0 | `90416` **Rimeborn Blood** (Frost resist) | `90417` **Glacierform** (cleanse + armor) |
| 26 | **Murloc** | Alliance | Stock Murloc (`441` / `486`) | NPC model (weapons show) | -2 / +4 / 0 / +1 / +1 | `90418` **Slippery Fin** (melee/ranged dodge) | `90419` **Tidal Wriggle** (break roots/snares) |
| 27 | **Worgen** | Alliance | Stock Bloodmoon Worgen (`26787` / `26788`) | NPC model (weapons show) | +3 / +3 / +1 / -2 / -2 | `90420` **Pack Hunter** (+5% dmg vs Beasts) | `90421` **Feral Frenzy** (+20% attack/cast speed) |

## Armor Display Notes

- **Full-armor races (6 custom/unlocked + 10 stock = 16 races):** Duskborn, Taunka, Bloodborn, Fiendborn, Dark Elf, and Frost Dwarf use full player character rigs with all armor geosets and animations. Bloodborn, Dark Elf, and Frost Dwarf also unlock their built-in pale/dark/Frostborn skin variants in `CharSections.dbc`.
- **NPC-model races (6 races):** Goblin, Lizardfolk (Naga), Skeleton, Vrykul, Murloc, and Worgen use stock WotLK 3.3.5a models. Equipping armor still grants **100% of its stats**, and weapons/shields display normally, while chest/leg/glove armor textures stay hidden on the model. If you later drop a community armor-rigged `.m2` MPQ into the patch server, you can point any race's display ID to it without changing server SQL.

## Gameplay & Shared Starting Point

- **Cross-faction play:** Every custom race starts with both **Orcish (109)** and **Common (98)** at skill 300.
- **Starting zones:** All non-Death Knight characters start at Family Guild's shared **Mulgore** starting point (with the Mulgore taxi node unlocked automatically); all 22 Death Knight combinations start in **Acherus** (map `609`, zone `4298`).
- **Racial abilities:** All 22 new racial spells (`90400`–`90421`) are reagent-free, zero power cost (usable by Mana, Rage, Energy, and Runic Power classes alike), and use player-proportioned 3.3.5a visuals. Every new character automatically receives both racial spells on creation and has their active racial placed on their starter action bar.
