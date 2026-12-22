# Phase 3: Custom Playable Race & Class Prototype (Duskborn & Runecaster)

This folder holds Family Guild's first custom playable **race** and **class** for AzerothCore 3.3.5a, styled around the **Adventurers' Guild** fantasy theme (using original names with no trademarked IP).

---

## 1. What Was Built

### Custom Race: **Duskborn** (Race ID `12`)
- **Fantasy vibe:** Mortals tempered by the eternal lanterns of the Adventurers' Guild — glowing eyes, arcane resilience, and a twilight lantern pulse.
- **Visual model (safe for stock 3.3.5a):** Reuses the built-in **Blood Elf** model by default so robes, helms, and animations work cleanly with zero missing textures. (You can switch to the skeletal **Undead** model with a 5-line edit in `config/races.yaml`.)
- **Starting point:** Spawns at Family Guild's shared **Mulgore** start point (Camp Narache) alongside every other race.
- **Factions:** Horde-aligned under the hood, and friendly to both Horde and Alliance towns in Family Guild.
- **Playable classes:** Runecaster, Warrior, Rogue, Priest, Mage, Warlock.
- **Racial abilities:**
  - **Lantern's Grace** (Spell `90101`, passive): +10 Arcane & Shadow Resistance.
  - **Dusklight Pulse** (Spell `90102`, active): Releases a twilight pulse that silences nearby enemies for 2 sec and restores 6% Mana.

### Custom Class: **Runecaster** (Class ID `10`)
- **Why Class ID 10?** WotLK 3.3.5a has an **unused slot at ID 10** (right between Warlock `9` and Druid `11`). Using ID 10 fits cleanly inside AzerothCore's existing class bitmasks without expanding `MAX_CLASSES`.
- **Fantasy vibe:** An arcane scholar and battle-warden who etches glowing lantern-runes for damage, warding, and light healing.
- **Resource & gear:** Uses **Mana**, wears **Cloth**, and starts with a Bent Staff, Apprentice gear, Hearthstone, food, and water.
- **Playable races:** Duskborn, Human, Undead, Gnome, Blood Elf, and Draenei.
- **Starter spells (Level 1):**
  - **Rune Bolt** (`90110`): Single-target Arcane-fire nuke.
  - **Adventurer's Ward** (`90111`): +40 Armor protective rune buff that chills melee attackers.
  - **Sigil of Mending** (`90112`): Friendly single-target rune heal (great for family solo/duo play).
  - **Arcane Lantern** (`90113`): 10-yard AoE arcane flash around the caster.

---

## 2. How WotLK 3.3.5a Handles Custom Races & Classes (Honest Technical Summary)

A custom race and class touches **three** layers — none of this is hidden magic:

1. **Server Database SQL (`sql/`):**
   - `01_playercreateinfo_duskborn_runecaster.sql` — Mulgore spawn coords, starter spells, gear, action bar, and skills.
   - `02_player_stats_modern.sql` — Level 1–100 stats for modern AzerothCore (`player_race_stats` + `player_class_stats`), verified against commit `2a2211cd8`.
   - `03_player_stats_legacy.sql` — Companion stats file if your Playerbots fork uses the older `player_levelstats` + `player_classlevelstats` tables.
   - `99_rollback_phase3.sql` — Reverts all Phase 3 database rows cleanly.
2. **Server & Client DBC Files + `Patch-B.MPQ` (`scripts/build_race_class_patch.py`):**
   - Patches 7 WotLK 3.3.5a DBCs from your own extracted client DBCs (never committed to Git): `ChrRaces.dbc`, `ChrClasses.dbc`, `CharBaseInfo.dbc`, `CharStartOutfit.dbc`, `CharSections.dbc`, `SkillRaceClassInfo.dbc`, and `Spell.dbc`.
   - The same patched DBCs go on the **server** (into AzerothCore's `dbc/` folder) and into the **client copy** (`Data/Patch-B.MPQ`).
3. **AzerothCore C++ Core Patch + Client UI (`core-patch/` & `client-ui/`):**
   - **Server core:** `core-patch/azerothcore-duskborn-runecaster.patch` is verified to apply cleanly (`git apply --check` exits 0) against Tower's pinned AzerothCore Playerbots commit `2a2211cd8`. It adds `RACE_DUSKBORN = 12` and `CLASS_RUNECASTER = 10` to `SharedDefines.h`, `enuminfo_SharedDefines.cpp`, `Player.cpp`, `PlayerTaxi.cpp`, `StatSystem.cpp`, `CharacterHandler.cpp`, `cs_lookup.cpp`, and `cs_misc.cpp` (modern AzerothCore's `RaceMgr::LoadRaces()` already loads `_maxRaces` and Horde/playable race masks dynamically from `ChrRaces.dbc`).
   - **Client UI (`Wow.exe` note):** Stock unmodified `Wow.exe` (build 12340) checks Blizzard's digital signature on `Interface/GlueXML/*` and `Interface/FrameXML/*`. Showing the new Duskborn/Runecaster buttons on the character creation screen requires a standard GlueXML-unlocked 3.3.5a `Wow.exe` on a **copy** of your WoW client. **Never modify your original `WOW` folder.**

> **Quick test before rebuilding the C++ core:** Even before applying the C++ patch or unlocking GlueXML, you can test all 6 Duskborn & Runecaster spells (`90101–90102`, `90110–90113`) on any existing character with `.learn 90110` once the `Spell.dbc` + `spell_dbc` SQL are loaded.

---

## 3. How to Build & Test on a Client Copy

1. **Make a copy of your WoW 3.3.5a client** (leave your main `WOW` folder untouched).
2. **Extract the 7 source DBCs** from your `WOW-FamilyGuild` client copy into a local folder (e.g. `C:\fg-dbc-src` or `~/fg-dbc-src`).
   - **4 DBCs live in `Data\enUS\patch-enUS-3.MPQ`:** `ChrRaces.dbc`, `ChrClasses.dbc`, `CharSections.dbc`, `Spell.dbc`.
   - **3 DBCs live in `Data\enUS\patch-enUS-2.MPQ` / `Data\enUS\locale-enUS.MPQ`:** `CharBaseInfo.dbc`, `CharStartOutfit.dbc`, `SkillRaceClassInfo.dbc`.
   - **One-command extraction (run from your `WOW-FamilyGuild` folder with `mpqcli`):**
     ```bash
     mkdir -p ~/fg-dbc-src && \
       mpqcli extract -j -o ~/fg-dbc-src Data/enUS/locale-enUS.MPQ 'DBFilesClient\CharBaseInfo.dbc' 'DBFilesClient\CharStartOutfit.dbc' 'DBFilesClient\SkillRaceClassInfo.dbc' && \
       mpqcli extract -j -o ~/fg-dbc-src Data/enUS/patch-enUS-2.MPQ 'DBFilesClient\CharBaseInfo.dbc' 'DBFilesClient\CharStartOutfit.dbc' 'DBFilesClient\SkillRaceClassInfo.dbc' 2>/dev/null || true && \
       mpqcli extract -j -o ~/fg-dbc-src Data/enUS/patch-enUS-3.MPQ 'DBFilesClient\ChrRaces.dbc' 'DBFilesClient\ChrClasses.dbc' 'DBFilesClient\CharSections.dbc' 'DBFilesClient\Spell.dbc'
     ```
     *(PowerShell equivalent on Windows: replace `~/fg-dbc-src` with `C:\fg-dbc-src` and run the three `mpqcli extract` lines in order so newer patch MPQs overwrite older ones.)*
3. **Run the Phase 3 builder:**
   ```bash
   cd phase3-custom-race-class
   bash scripts/build_phase3.sh --dbc-dir ~/fg-dbc-src
   ```
   *(Add `--no-mpq` if `mpqcli` isn't installed yet and you just want to inspect the staged DBCs and SQL.)*
4. **Install on your test client copy:**
   - Drop `build/Patch-B.MPQ` into your test client's `Data/` folder.
   - Clear the test client's `Cache/` folder before launching.
5. **Build and test on Tower safely (leaves live `:familyguild` untouched):**
   - Run the pinned Phase 3 builder on Tower — it checks out the exact working October 2026 commits, applies the C++ patch, and tags the new images as **`:familyguild-phase3`** (never overwriting `:familyguild`):
     ```bash
     bash build/build-familyguild-phase3.sh --dry-run   # verify checkouts + patch first
     bash build/build-familyguild-phase3.sh             # build :familyguild-phase3 images
     ```
   - Copy `build/stage/DBFilesClient/*.dbc` to the server's `dbc/` folder (back up the original 7 DBCs first).
   - Back up `acore_world` to the array, then run `sql/01_playercreateinfo_duskborn_runecaster.sql`, `sql/02_player_stats_modern.sql`, and `build/04_spell_dbc_phase3.sql` against `acore_world`.
   - Switch `DOCKER_IMAGE_TAG=familyguild-phase3` in `.env` and run `docker compose up -d` when ready to test. Rolling back is just switching back to `DOCKER_IMAGE_TAG=familyguild` and running `sql/99_rollback_phase3.sql`.
6. **Run the automated unit tests** (no Blizzard files needed):
   ```bash
   python3 -m unittest discover -s phase3-custom-race-class/tests -v
   ```

---

## 4. Choices for David to Confirm Before Merging / Deploying

1. **Names:** Do you like **Duskborn** (race) and **Runecaster** (class), or would you prefer different names (e.g., *Lampforged* / *Arcane Warden*)?
2. **Duskborn look:** Keep the **Blood Elf** model (intact robes + glowing eyes) or switch to the **Undead** model (skeletal Overlord vibe)?
3. **Starter spells:** Keep the 4 level-1 Runecaster spells (nuke + armor ward + minor heal + AoE flash), or tweak their feel/damage?
4. **Race/Class combos:** Right now Duskborn can be 6 classes and 6 races can be Runecaster — want all races to be able to pick Runecaster?


---

## 5. Any Race Can Be Any Class (David, Dec 21, 2026)

David chose: **any race can be any class**, and **Duskborn keeps the Blood Elf look**.

- **121 combinations** = 11 playable races (10 stock + Duskborn 12) x 11 playable classes (10 stock + Runecaster 10).
- Client/server DBCs (build_race_class_patch.py): CharBaseInfo.dbc gets all 121 pairs; CharStartOutfit.dbc gets a starting outfit for every pair and gender (242 rows), cloned from the same race's outfit for that class (Runecaster copies Mage outfits; Duskborn copies Blood Elf outfits); SkillRaceClassInfo.dbc opens class, weapon, armor and profession skills to all 11 races, and gives Runecaster the Mage weapon/armor skills (not the Mage talent trees). Racials, languages and racial mounts stay race-locked; Duskborn gets Orcish + Common from SQL.
- Server SQL (01_playercreateinfo_duskborn_runecaster.sql): adds playercreateinfo rows for every missing combination (non-DK start in shared Mulgore; Death Knights keep the stock Acherus start on map 609), Runecaster starter gear/bar for every race, and action bars for new combinations copied from a race that already had that class (without that race's racial buttons). Five class weapon skill rows that were limited to some races are opened to all races; their original masks are saved in fg_phase3_skill_backup.
- Stats: this server uses player_race_stats (per race) + player_class_stats (per class), so no per-combination stat rows are needed. Duskborn race stats and Runecaster class stats (levels 1-100) are in 02_player_stats_modern.sql.
- 99_rollback_phase3.sql removes exactly the added rows and restores the saved skill masks.
- Note: showing every class button for every race on the character creation screen also needs the client GlueXML (client-ui/Interface/GlueXML/FamilyGuild_RaceClass.lua) on a GlueXML-unlocked Wow.exe in a client copy.
