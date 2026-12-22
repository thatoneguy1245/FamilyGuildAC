# 256-Bit Racemask Upgrade Assessment

**Status:** Recommendation — **Stay on 32-bit racemasks for now** (26 of 31 playable slots used; 5 free slots remain: IDs `21, 28, 29, 30, 31`).

This document evaluates what it would take to migrate Family Guild AC from standard 32-bit WotLK 3.3.5a racemasks (`uint32`, max 31 races) to the community 256-bit racemask stack (`Medviten/WHE-256-bit` + `Medviten/wowdecomp-256-bit` + `Medviten/azerothcore-wotlk-256-bit` + `Medviten/DBCTool-256-bit`), the engineering trade-offs involved, and the conditions under which a future migration would make sense.

---

## 1. Current 32-Bit Capacity & Headroom

WotLK 3.3.5a (build 12340) stores race bitmasks in 32-bit integers (`1 << (raceId - 1)`), giving a practical ceiling of **31 playable races** (bit 31 / ID 32 is avoided because several SQL columns and C++ bitmasks treat `int32` as signed).

With the 4-race retail pack (Pandaren `14`, Vulpera `17`, Void Elf `18`, Kul Tiran `20`) plus full-armor Goblin (`9`) and Worgen (`27`), Family Guild AC uses **26 of 31 slots**:

| Category | Count | Race IDs |
|----------|-------|----------|
| Stock 3.3.5a playable races | 10 | `1, 2, 3, 4, 5, 6, 7, 8, 10, 11` |
| Family Guild custom & Overlord/D&D races | 12 | `9` (Goblin*), `12` (Duskborn), `13` (Lizardfolk), `15` (Skeleton), `16` (Vrykul), `19` (Taunka), `22` (Bloodborn), `23` (Fiendborn), `24` (Dark Elf), `25` (Frost Dwarf), `26` (Murloc), `27` (Worgen*) |
| Retroported retail WHE races (this pack) | 4 | `14` (Pandaren), `17` (Vulpera), `18` (Void Elf), `20` (Kul Tiran) |
| **Free 32-bit slots remaining** | **5** | **`21, 28, 29, 30, 31`** |

**Goblin (`9`) and Worgen (`27`) are upgraded in this pack from NPC models to full-armor player models from `Medviten/WHE-common`.*

---

## 2. What a 256-Bit Jump Requires

Moving past 31 races is **not** a DBC-only or Lua-only change. The 256-bit stack uses a pseudo-256-bit layout (**four 64-bit columns** replacing every 32-bit `raceMask` field) and requires coordinating four coupled components simultaneously:

1. **Custom C++ Client (`Medviten/wowdecomp-256-bit`)**
   - A modified C++ decompilation of WotLK 3.3.5a `Wow.exe` (build 12340) that reads 256-bit racemasks and supports up to 255 races.
   - Must be compiled from source on Windows 10/11 using Visual Studio 2022 (MSVC v143, Windows SDK, CMake 3.10+, and NASM + `DivxDecoder.dll` for Win32; x64 is the main target).
   - Every household machine must replace its `Wow.exe` via the Family Guild launcher with this custom-compiled binary (and keep it synced whenever upstream fixes client crashes or rendering bugs).

2. **Custom Server Core Fork (`Medviten/azerothcore-wotlk-256-bit`)**
   - Replaces stock AzerothCore's `uint32` `raceMask` across `SharedDefines.h`, `DBCStructure.h`, `ObjectMgr`, `Player`, `SpellMgr`, `ItemTemplate`, `QuestTemplate`, and world database schemas.
   - Cannot be applied as a small patch on top of upstream AzerothCore — it is a deep core fork that diverges from stock AzerothCore and Open Azeroth.

3. **`mod-playerbots` & Family Guild Core Merge**
   - Family Guild relies heavily on `azerothcore-playerbots` plus our own custom core patches (15 classes, level 100 exponential scaling, custom races, Open Azeroth DBC/SQL compatibility, Magic Tiers, etc.).
   - `mod-playerbots` touches `Races`, `RACEMASK_ALL_PLAYABLE`, `PlayerbotFactory`, `RandomPlayerbotMgr`, and `AiFactory` extensively. Rebasing `mod-playerbots` onto `azerothcore-wotlk-256-bit` requires auditing every race-mask check and SQL query in Playerbots, and repeating that merge whenever either upstream moves.
   - Upstream `WHE-256-bit` explicitly warns in its README that it is a **Work in Progress** and that *"Bugs are expected, especially with unusual race/class combinations, ARAC and PlayerBots integration."*

4. **Custom DBC & SQL Tooling (`DBCTool-256-bit` + `WHE-256-bit`)**
   - Standard 3.3.5a DBC editors and our Python `wdbc_ext.py` pipeline expect standard 3.3.5a column layouts.
   - `WHE-256-bit` relies on `DBCTool-256-bit` (MySQL-backed DBC import/export with custom meta files) and replaces the world DB and DBCs wholesale, which conflicts with our clean, repeatable, git-tracked YAML/Python pipeline (`phase3-custom-race-class/scripts/build_race_class_patch.py`).

---

## 3. Side-by-Side Comparison

| Dimension | Stay on 32-Bit (Current Stack) | Upgrade to 256-Bit (`WHE-256-bit` + `wowdecomp`) |
|-----------|--------------------------------|---------------------------------------------------|
| **Max playable races** | 31 (26 used, **5 free**) | Up to 255 |
| **Client executable** | Stock 3.3.5a `Wow.exe` + GlueXML signature unlock (tiny, battle-tested) | Custom-compiled `wowdecomp-256-bit` C++ binary (MSVC 2022 build) |
| **AzerothCore + Playerbots** | Stock AzerothCore + `mod-playerbots` + small clean patch | Deep fork merge with `azerothcore-wotlk-256-bit`; known Playerbots/ARAC WIP bugs |
| **Open Azeroth compatibility** | Preserved 100% | Broken without porting Open Azeroth's DBCs/SQL to 4×64-bit masks |
| **DBC build pipeline** | Repeatable Python YAML pipeline (`wdbc_ext.py`, CI-tested) | Requires `DBCTool-256-bit` MySQL meta schema |
| **Maintenance burden** | Low (few hours per new race) | High (custom client builds + core/Playerbots rebases) |

---

## 4. Why We Are Sticking with 32-Bit Now

1. **Zero unmet demand today:** 26 playable races already covers all 10 stock races, our 12 Family Guild / Overlord / D&D races, and 4 flagship retail races (Pandaren, Vulpera, Void Elf, Kul Tiran) with full-armor Goblin & Worgen models — and we still have **5 open slots** (`21, 28, 29, 30, 31`) for future favorites (e.g., High Elf, Nightborne, Zandalari Troll, Lightforged Draenei, or Ogre) without touching the racemask width.
2. **Stability for family play:** Stock 3.3.5a `Wow.exe` (with GlueXML unlocked) + stock AzerothCore + `mod-playerbots` is rock-solid for household LAN sessions. Adopting a WIP decompiled client + WIP 256-bit core fork would trade proven stability for headroom we don't need yet.
3. **Clean separation of assets:** Our `Patch-W.MPQ` (models/textures/sounds from `WHE-common`) and `Patch-Z.MPQ` (DBCs + 4-column GlueXML) already use the exact same retail assets that `WHE-256-bit` uses, so none of this work is throwaway if we ever migrate later.

---

## 5. When to Revisit (Migration Triggers & Plan)

Reconsider a 256-bit upgrade **only if** all three of the following become true:
1. Family Guild fills all 5 remaining 32-bit slots (reaching 31 playable races) and wants another batch of races (e.g., Dracthyr, Earthen, Haranir, Mechagnome, Dark Iron Dwarf, Highmountain Tauren, Mag'har Orc, etc.).
2. `Medviten/WHE-256-bit` exits WIP status with confirmed `mod-playerbots` + ARAC stability.
3. `Medviten/wowdecomp-256-bit` has stable prebuilt or CI-automated Windows x64 releases that our Family Guild launcher can distribute cleanly.

If those triggers are met in the future, the migration path is straightforward:
1. Stand up a separate staging container on Tower running `azerothcore-wotlk-256-bit` + rebased `mod-playerbots` + our 15-class/level-100 patches.
2. Extend `wdbc_ext.py` (or adopt `DBCTool-256-bit` export) to emit 4×64-bit racemask columns while keeping `races.yaml` / `classes.yaml` / `spells.yaml` as the single source of truth.
3. Distribute the compiled `wowdecomp-256-bit` x64 `Wow.exe` via the Family Guild launcher and keep existing character GUIDs intact (IDs `1..27` map 1:1 into the low bits of the 256-bit mask).
