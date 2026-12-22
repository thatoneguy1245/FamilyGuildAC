# Family Guild Custom & Retail Playable Races (26 Races Total)

Family Guild AC unlocks **16 custom/retroported races** alongside the 10 stock WotLK 3.3.5a races for **26 playable races total**, all fitting cleanly inside standard 32-bit racemasks (max 31 races; 5 free slots remain: `21, 28, 29, 30, 31`).

Every race can play all **15 classes** (10 stock + Runecaster, Bard, Monk, Necromancer, Barbarian = **390 race/class combinations**), knows both Common and Orcish for cross-faction family play, and spawns at the unified Family Guild starting hub in Mulgore.

---

## 1. New Retroported Retail Races & Upgraded Player Models

Powered by full-armor player models, customization textures, hair/facial-hair geosets, barber shop styles, and voice packs from `Medviten/WHE-common` and `Medviten/WHE-32-bit`:

| Race | ID | Faction | Model Rig | Racials (Passive / Active) |
|------|----|---------|-----------|----------------------------|
| **Pandaren** | `14` | Alliance | Full-armor WHE player model (`40017 / 40018`) | Inner Peace (`90422`), Quaking Palm (`90423`) |
| **Vulpera** | `17` | Horde | Full-armor WHE player model (`40015 / 40016`) | Desert Nomad (`90424`), Bag of Tricks (`90425`) |
| **Void Elf** | `18` | Alliance | Full-armor WHE player model (`40027 / 40028`) | Entropic Embrace (`90426`), Spatial Rift (`90427`) |
| **Kul Tiran** | `20` | Alliance | Full-armor WHE player model (`40021 / 40022`) | Brush It Off (`90428`), Haymaker (`90429`) |
| **Goblin** *(upgraded)* | `9` | Horde | Upgraded from NPC to full-armor WHE GoblinPC (`40033 / 40034`) | Scrapper's Wit (`90400`), Rocket Dash (`90401`) |
| **Worgen** *(upgraded)* | `27` | Alliance | Upgraded from NPC to full-armor WHE Worgen (`29422 / 29423`) | Pack Hunter (`90420`), Feral Frenzy (`90421`) |

### Full 26-Race Roster

- **Alliance (12 races — Columns 1 & 2 on Character Creation):** Human (`1`), Dwarf (`3`), Night Elf (`4`), Gnome (`7`), Draenei (`11`), Worgen (`27`), Pandaren (`14`), Void Elf (`18`), Kul Tiran (`20`), Vrykul (`16`), Frost Dwarf (`25`), Murloc (`26`).
- **Horde (14 races — Columns 3 & 4 on Character Creation):** Orc (`2`), Undead (`5`), Tauren (`6`), Troll (`8`), Blood Elf (`10`), Goblin (`9`), Vulpera (`17`), Duskborn (`12`), Lizardfolk (`13`), Skeleton (`15`), Taunka (`19`), Bloodborn (`22`), Fiendborn (`23`), Dark Elf (`24`).

---

## 2. Expanded 4-Column Character Creation UI (`GlueXML`)

Stock WotLK 3.3.5a's character creation screen only has 10 race buttons (2 columns) and 10 class buttons (2 rows of 5). Our updated `phase3-custom-race-class/client-ui/Interface/GlueXML/` (adapted from `Medviten/WHE-32-bit`) provides:

- **4-column Race Grid** (`CharacterCreateRaceButton1..39`): 2 Alliance columns on the left (12 races, 6×2) and 2 Horde columns on the right (14 races, 7×2), rendered with round race portraits from `Interface\Glues\CharacterCreate\UI-CharacterCreate-RacesRound.blp`.
- **15-Class Grid** (`CharacterCreateClassButton1..15`): 3 clean rows of 5 classes covering all 10 stock classes plus Runecaster, Bard, Monk, Necromancer, and Barbarian, positioned with zero overlap above the character customization controls.
- **Name-first slot & flavor lookup:** `CharacterCreate.lua` resolves slots, icons, and `RACE_INFO_*` / `CLASS_*` lore text by race name first (falling back to `ClientFileString`), so races sharing a base rig (e.g., Blood Elf, Duskborn, Bloodborn) never collide on button slots or tooltips.

---

## 3. Client & Launcher Requirements (Important!)

To use the expanded 4-column Character Creation UI and the 4 new retail races + upgraded Goblin/Worgen models, every household client needs:

1. **GlueXML-Unlocked `Wow.exe` (WotLK 3.3.5a build 12340):**
   - Stock Blizzard `Wow.exe` (build 12340) enforces a built-in signature/checksum check on `Interface\GlueXML\*` and refuses to load custom `CharacterCreate.xml` / `CharacterCreate.lua` from MPQ patches.
   - Use a **GlueXML-signature-unlocked `Wow.exe`** (for example, patched with `anzz1/WoWPatcher335` with GlueXML signature bypass enabled; large-address-aware / 4GB patch is also recommended for HD models).
   - **Launcher note:** Distribute the unlocked `Wow.exe` (or apply the GlueXML byte-patch step) via the Family Guild launcher so every family PC gets the 4-column UI automatically. Never commit `Wow.exe` to this public repository.
2. **Client MPQ Patches (placed in `<WoW 3.3.5a>/Data/`):**
   - **`Patch-W.MPQ`** — WHE-common retail race models (`.m2`/`.skin`/`.anim`), customization textures (`.blp`), voice/sound files, and `UI-CharacterCreate-RacesRound.blp`.
   - **`Patch-Z.MPQ`** — Patched client DBCs (`ChrRaces`, `ChrClasses`, `CharBaseInfo`, `CharStartOutfit`, `CharSections`, `CharHairGeosets`, `CharHairTextures`, `CharacterFacialHairStyles`, `BarberShopStyle`, `CreatureModelData`, `CreatureDisplayInfo`, `SkillRaceClassInfo`, `Spell`) + `Interface/GlueXML/` + `Interface/FrameXML/`.
3. **Server-Side Files (deployed on Tower after PR approval):**
   - Updated DBCs from `Patch-Z.MPQ` copied into the server's `dbc/` folder.
   - Rebuilt AzerothCore `worldserver` with the updated `phase3-custom-race-class/core-patch/azerothcore-duskborn-runecaster.patch` (adds `RACE_PANDAREN = 14`, `RACE_VULPERA = 17`, `RACE_VOIDELF = 18`, `RACE_KULTIRAN = 20`).
   - Updated SQL applied to `acore_world`:
     - `phase3-custom-race-class/sql/01_playercreateinfo_duskborn_runecaster.sql`
     - `phase3-custom-race-class/sql/02_player_stats_modern.sql`
     - `phase3-custom-race-class/sql/04_spell_dbc_phase3.sql`

---

## 4. Building Locally

```bash
python3 phase3-custom-race-class/scripts/generate_sql.py

python3 phase3-custom-race-class/scripts/build_race_class_patch.py \
  --dbc-dir /path/to/stock-335a-dbc \
  --whe-dbc-dir /path/to/whe-export-dbc \
  --whe-assets-dir /path/to/whe-common \
  --out /path/to/staged-output \
  --sql-out phase3-custom-race-class/sql/04_spell_dbc_phase3.sql
```

See `docs/256-bit-upgrade-assessment.md` for our architectural assessment of 32-bit vs. 256-bit racemasks.
