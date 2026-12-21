# Family Guild — WotLK 3.3.5a HD Model Packs & `Patch-Z.MPQ` Layering Guide

This guide covers the complete **Family Guild HD Model Pack Bundle** for our non-commercial household WotLK 3.3.5a (build 12340) LAN server:
1. **Cataclysm Full-Armor Goblin (Race ID 9) & Worgen (Race ID 27)** (`Patch-C.MPQ`, DBC-free, derived from `heyitsbench/mod-worgoblin`) — full player armor, helmets, capes, voices, and character customization.
2. **Project Reforged WotLK v1.7.2 Full HD Overhaul** (`Patch-4` through `Patch-S`) — HD characters, upright Orcs, creatures, buildings, doodads, environment, gear/weapons, maps, spell particles, and sounds.
3. **Retail HD Creature Model Upgrades** (`Patch-R.MPQ`, DBC-free, converted via `buildthehomelab/wow-mod-retail-creatures`) — modern retail MD20 v264 models for **Murloc** (ID 26), **Skeleton** (ID 15), **Lich** (optional display `90503`), **Vrykul Male & Female** (ID 16), and **Lizardfolk / Primordial Saurok** (ID 13).
4. **Family Guild Master Patch** (`Patch-Z.MPQ`) — loads **LAST** so all 22 playable races, 15 classes, custom spells, and GlueXML/FrameXML UI always win and are never clobbered.

> **Prerequisite:** Custom MPQs in WotLK 3.3.5a require a signature-check-removed `Wow.exe` (already part of the Family Guild client copy). Never install custom MPQs into your unmodded main WoW client folder.

---

## Exact Load Order (`Data/Patch-4.MPQ` → `Data/Patch-Z.MPQ`)

WoW 3.3.5a loads stock `patch.MPQ`, `patch-2.MPQ`, `patch-3.MPQ`, then custom numbered `Patch-4.MPQ`..`Patch-9.MPQ`, then alphabetical `Patch-A.MPQ`..`Patch-Z.MPQ`. Later files override earlier ones.

| Slot | Source | Size | Purpose & Conflict Safety |
|---|---|---|---|
| `Patch-4.MPQ` | Reforged `patch-A.mpq` | ~2.55 GB | HD player characters & NPCs (upgrades Human, Elf, Dwarf, Draenei, Tauren, Undead, Troll, Bloodborn, Fiendborn, Dark Elf, Frost Dwarf, Duskborn) |
| `Patch-5.MPQ` | Reforged `patch-U.mpq` | ~24 MB | Upright Orcs (`Character\Orc\Male\OrcMale.m2`) |
| `Patch-6.MPQ` | Reforged `patch-C.mpq` | ~2.45 GB | HD creatures |
| `Patch-B.MPQ` | Reforged `patch-B.mpq` | ~1.90 GB | HD buildings |
| `Patch-C.MPQ` | **FamilyGuild Worgoblin** | ~222 MB | **DBC-free** Cataclysm Goblin & Worgen full-armor `.m2` models + 3,100+ helm fits + voices (loads AFTER `Patch-4` so full-armor Goblin overrides Reforged's NPC Goblin) |
| `Patch-D.MPQ` | Reforged `patch-D.mpq` | ~3.11 GB | HD doodads |
| `Patch-E.MPQ` | Reforged `patch-E.mpq` | ~2.02 GB | HD environment |
| `Patch-G.MPQ` | Reforged `patch-G.mpq` | ~3.16 GB | HD gear & weapons |
| `Patch-M.MPQ` | Reforged `patch-M.mpq` | ~2.69 GB | HD maps |
| `Patch-P.MPQ` | Reforged `patch-P.mpq` | ~88 MB | HD spell particles |
| `Patch-R.MPQ` | **FamilyGuild Retail Creatures** | ~15 MB | **DBC-free** converted retail HD creatures: Murloc, Skeleton, Lich, Vrykul (M/F), Lizardfolk (Saurok) |
| `Patch-S.MPQ` | Reforged `patch-S.mpq` | ~394 MB | HD sounds |
| `Patch-Z.MPQ` | **FamilyGuild Master Patch** | ~15 MB | **LOADS LAST:** All FamilyGuild DBCs (22 races, 15 classes, spells, Worgen renumbered `12 -> 27`, missing textures filtered) + GlueXML/FrameXML |

### Explicitly Skipped
- **`patch-I.mpq` (Reforged Interface):** **NEVER install.** It ships its own `GlueXML.toc`, `CharacterCreate.lua/.xml`, and `GlueParent.lua`, which would break Family Guild's 22-race / 15-class character creation screen.

### Disk Space Requirements
- **Full bundle (`--bundle full`):** ~**18.6 GB** total (18.4 GB Project Reforged v1.7.2 + ~252 MB FamilyGuild `Patch-C`, `Patch-R`, `Patch-Z`).
- **Characters-only (`--bundle characters-only`):** ~**2.8 GB** (`Patch-4`, `Patch-5`, `Patch-C`, `Patch-Z`).
- **Worgoblin-only (`--bundle worgoblin-only`):** ~**240 MB** (`Patch-C`, `Patch-Z`).

---

## Building `Patch-Z.MPQ` with Model Packs & Reforged Base-DBC Overlay

Project Reforged `patch-A` (`Patch-4.MPQ`) ships HD `CharSections.dbc`, `CharHairGeosets.dbc`, and `CharacterFacialHairStyles.dbc`, and `patch-C` (`Patch-6.MPQ`) ships HD `CreatureModelData.dbc` and `CreatureDisplayInfo.dbc`.

To preserve **both** Reforged's HD DBC edits **and** Family Guild's custom races/classes/spells when `Patch-Z.MPQ` loads last:
1. (Optional when Reforged `patch-A`/`patch-C` are downloaded) Extract their `DBFilesClient/*.dbc` into a local overlay folder (e.g. `/tmp/reforged-dbcs`).
2. Run `build_race_class_patch.py`:

```bash
python3 phase3-custom-race-class/scripts/build_race_class_patch.py \
  --dbc-dir /path/to/stock-335a-dbcs \
  --overlay-dbc-dir /path/to/reforged-dbcs \
  --worgoblin-dbc-dir /path/to/mod-worgoblin/data/patch/DBFilesClient \
  --worgoblin-assets-dir /path/to/staged-worgoblin-models-pathfix \
  --enable-retail-creatures \
  --out /path/to/output
```

What this guarantees automatically:
- **Duskborn stays on Race ID 12** — Worgen from `mod-worgoblin` is cleanly renumbered from `12 -> 27` across `ChrRaces.dbc`, `CharSections.dbc`, `CharHairGeosets.dbc`, `CharHairTextures.dbc`, `CharacterFacialHairStyles.dbc`, and `BarberShopStyle.dbc`.
- **Zero blank/green textures** — Every `CharSections.dbc` texture path for Goblin (ID 9) and Worgen (ID 27) is verified against `--worgoblin-assets-dir`, automatically dropping the 7 missing male Goblin underwear rows and 40 missing male Worgen facial-hair rows (80 missing BLPs).
- **Retail HD creature displays** — Wires `CreatureModelData.dbc` (`9501..9506`) and `CreatureDisplayInfo.dbc` (`90501..90506`) for Murloc (ID 26), Skeleton (ID 15), Vrykul M/F (ID 16), Lizardfolk (ID 13), and optional Lich display `90503`.

---

## Installing / Serving via Tower Patchserver (`:8088`) & Family Guild Launcher

1. **Dry-run & verify upstream Reforged URLs:**
   ```bash
   python3 scripts/install_hd_model_packs.py --dry-run --bundle full --staged-dir /path/to/built-mpqs
   ```
2. **Download & stage into the patchserver `patches/Data/` directory** (supports HTTP Range resume on interruption):
   ```bash
   python3 scripts/install_hd_model_packs.py \
     --bundle full \
     --staged-dir /path/to/built-mpqs \
     --dest /path/to/patchserver/patches/Data
   ```
3. **Retire old `Patch-A.MPQ` / `Patch-B.MPQ` (if previously used for FamilyGuild custom DBCs):**
   Add `Data/Patch-A.MPQ` to `patchserver/patches/retired.txt` so Family Guild launchers automatically delete the old single-file patch.
4. **Regenerate `manifest.json`:**
   ```bash
   ./patchserver/generate-patch-manifest.sh /path/to/patchserver
   ```
   Both `generate-patch-manifest.sh` and the Family Guild Launcher allow custom `Patch-4.MPQ`..`Patch-9.MPQ` and `Patch-A.MPQ`..`Patch-Z.MPQ` while continuing to block stock `patch.MPQ`, `patch-2.MPQ`, and `patch-3.MPQ`.
5. **Clear client `Cache/`** before launching so WoW reloads the updated DBCs and models cleanly.

---

## Rollback

- **Disable HD world/gear packs only:** Remove `Patch-4.MPQ`, `Patch-5.MPQ`, `Patch-6.MPQ`, `Patch-B.MPQ`, `Patch-D.MPQ`, `Patch-E.MPQ`, `Patch-G.MPQ`, `Patch-M.MPQ`, `Patch-P.MPQ`, `Patch-S.MPQ` from `Data/` (and regenerate `manifest.json` / add them to `retired.txt`). Keep `Patch-C.MPQ`, `Patch-R.MPQ`, and `Patch-Z.MPQ`.
- **Revert to stock 3.3.5a models completely:** Remove `Patch-C.MPQ` and `Patch-R.MPQ`, rebuild `Patch-Z.MPQ` without `--worgoblin-dbc-dir` / `--enable-retail-creatures`, clear client `Cache/`, and restart.
