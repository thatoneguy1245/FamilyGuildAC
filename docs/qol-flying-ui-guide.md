# Family Guild QoL, Old-World Flying, Modern UI & 22+ Race Stability Guide

This bundle adds eight quality-of-life, flying, UI, and client-stability upgrades to **FamilyGuildAC** while keeping every file self-contained and compatible with our pinned AzerothCore core (`2a2211cd8`) and `mod-ale` (`84b85cc`).

---

## Summary of All 8 Upgrades

| # | Upgrade | Implementation | Where It Lives |
|---|---------|---------------|----------------|
| 1 | **Old-World Flying** (EK, Kalimdor, BC starter zones) | `scripts/patch_areatable_flying.py` + pinned `mod-fly-anywhere` (`141b789f9b9c`) | Server + Client `AreaTable.dbc` (`Patch-Z.MPQ`) |
| 2 | **AoE Loot** | Pinned `azerothcore/mod-aoe-loot` (`957f9a1a6861`) | `build/build-familyguild-phase3.sh`, `config/modules/mod_aoe_loot.conf` |
| 3 | **Auto-Learn Class Spells** | Pinned `azerothcore/mod-learn-spells` (`016b92d520f3`) | `build/build-familyguild-phase3.sh`, `config/modules/mod_learnspells.conf` |
| 4 | **Account-Wide Mounts & Pets** | Pinned `azerothcore/mod-account-mounts` (`0a3b4c4cc084`) + `fg_account_pets.lua` | `config/modules/mod_account_mount.conf`, `scripts/lua/familyguild/fg_account_pets.lua` |
| 5 | **Guild House** (Adventurers' Guild) | Pinned `azerothcore/mod-guildhouse` (`0b3cc14e947a`) | `build/build-familyguild-phase3.sh`, `config/modules/mod_guildhouse.conf` |
| 6 | **Flying While Dead** | `fg_flying_while_dead.lua` (`mod-ale` / Eluna, zero C++ patch conflicts) | `scripts/lua/familyguild/fg_flying_while_dead.lua` |
| 7 | **Modern UI (DragonUI v3.0)** | Toggleable WoW AddOn via `scripts/install_client_ui_and_extensions.py` | `<WoW>/Interface/AddOns/DragonUI*` |
| 8 | **22+ Race Stability & Camera/Nameplates** | `WotLK-Extensions` (>21 races crashfix) + `Awesome WotLK` (FOV/nameplates) | Staged via `scripts/install_client_ui_and_extensions.py` |

---

## 1. Old-World Flying (Eastern Kingdoms, Kalimdor & BC Starter Zones)

In AzerothCore `2a2211cd8`, `Player::canFlyInZone` already permits flying in Eastern Kingdoms (`0`), Kalimdor (`1`), and Outland/BC starter zones (`530`) once a player has Expert Riding. What prevents mounting a flying mount there is `AreaTable.dbc` lacking two flags:

- `AREA_FLAG_FLYING` (`0x00000400`)
- `AREA_FLAG_EnableFlightBoundsonMap` (`0x00004000`)

### Patching `AreaTable.dbc`

```bash
python3 scripts/patch_areatable_flying.py \
  --input /path/to/stock/AreaTable.dbc \
  --output /path/to/patched/AreaTable.dbc
```

- Targets Continent IDs `0` (Eastern Kingdoms), `1` (Kalimdor), and `530` (Outland + Blood Elf/Draenei starter zones & Isle of Quel'Danas).
- Skips zero-flag sentinel rows and leaves Northrend (`571`) and instances untouched.
- Deploy the patched `AreaTable.dbc` to:
  1. Server DBC directory (`data/dbc/AreaTable.dbc`), and
  2. Client `Patch-Z.MPQ` under `DBFilesClient\AreaTable.dbc` (so `Patch-Z.MPQ` loads last after any HD model packs).
- Toggle server-side anytime via `config/modules/fly-anywhere.conf` (`FlyAnywhere.Enabled = true|false`).

> **Note on vanilla city roofs:** Outdoor zones across Eastern Kingdoms and Kalimdor look great from the air; only flying high directly over Stormwind or Ironforge shows original vanilla unfinished roofs (if you later want rebuilt city roofs, the community Open Azeroth Project map patches layer cleanly underneath `Patch-Z.MPQ`).

---

## 2. Server QoL Modules & Lua Scripts

### Pinned C++ Modules (`build/build-familyguild-phase3.sh`)
All module commits are pinned and verified against AzerothCore `2a2211cd8` (Oct 2026):
- **`mod-fly-anywhere`** (`141b789f9b9c`) — Server toggle for old-world flying.
- **`mod-aoe-loot`** (`957f9a1a6861`) — Loot all corpses within 55 yards in one click; overflow items mail automatically when bags are full. Players can toggle per character with `.aoeloot on` / `.aoeloot off`.
- **`mod-learn-spells`** (`016b92d520f3`) — Auto-learns stock trainer class spells on level-up (levels 1–80). Safe alongside custom classes 10, 12, 13, 14, and 15 (whose spells are managed by our `scripts/lua/familyguild/` scripts).
- **`mod-account-mounts`** (`0a3b4c4cc084`) — Shares learned mounts across every character on the same account (`Account.Mounts.LimitRace = 0` so custom races can share mounts).
- **`mod-guildhouse`** (`0b3cc14e947a`) — Gives the Adventurers' Guild a private customizable hall with portals, trainers, bank, auctioneer, and vendors. Tuned in `config/modules/mod_guildhouse.conf` to family-friendly costs (100g base house, 5g–10g NPCs/portals).

Copy the tuned configs from `config/modules/*.conf` into your server's `etc/modules/` directory when deploying.

### Zero-Conflict `mod-ale` Lua Scripts (`scripts/lua/familyguild/`)
- **`fg_flying_while_dead.lua`** (Flying While Dead):
  - Why Lua instead of `mindsear/Enable_Flying_While_Dead_AC`? The 2019 C++ repo uses deprecated AC APIs and a core patch that conflicts with modern AzerothCore. Our `mod-ale` script uses verified bindings (`PLAYER_EVENT_ON_REPOP`, `PLAYER_EVENT_ON_RESURRECT`, `Mount`, `Dismount`, `SetCanFly`, `SetSpeed`) with zero C++ patch conflicts.
  - Grants a Spectral Gryphon (Alliance) or Spectral Wind Rider (Horde) at 280% flight speed upon releasing spirit, automatically skipped in Battlegrounds/Arenas, and cleanly restored upon resurrection.
  - Per-character toggle: `#ghostfly on`, `#ghostfly off`, `#ghostfly status`.
- **`fg_account_pets.lua`** (Account-Wide Companion Pets):
  - Complements `mod-account-mounts` by sharing vanity companion pets across all characters on the same account.
  - Dynamically reads every 3.3.5a companion pet teach-spell from `acore_world.item_template` (`class = 15, subclass = 2`) and syncs across `acore_characters.character_spell` on login.
  - Commands: `#pets sync`, `#pets count`.

---

## 3. Modern UI (DragonUI) & 22+ Race Stability Extensions

### Turning DragonUI Off or On
**DragonUI** is a standard WoW AddOn (`Interface\AddOns\DragonUI` and `DragonUI_Options`) with **zero MPQ or DBC modifications**.
- To turn it off (or back on) for any character: click the **AddOns** button in the bottom-left of the character-select screen and uncheck **DragonUI**.
- Or uninstall completely with `--uninstall`.

### Running the Client Installer

```bash
# 1. Verify all upstream download URLs return HTTP 200 (no files modified):
python3 scripts/install_client_ui_and_extensions.py --dry-run

# 2. Install DragonUI AddOn only:
python3 scripts/install_client_ui_and_extensions.py --wow-dir "C:\Games\WoW 3.3.5a" --dragonui

# 3. Install DragonUI + stage Awesome WotLK & WotLK-Extensions (backs up Wow.exe first):
python3 scripts/install_client_ui_and_extensions.py --wow-dir "C:\Games\WoW 3.3.5a" --all

# 4. Uninstall cleanly:
python3 scripts/install_client_ui_and_extensions.py --wow-dir "C:\Games\WoW 3.3.5a" --all --uninstall
```

### Coexistence with Signature-Patched `Wow.exe`
- Both **Awesome WotLK** (`AwesomeWotlkPatch.exe`) and **WotLK-Extensions** (`Patcher.exe`) append a DLL import entry to `Wow.exe` using the same PE import-table approach and coexist cleanly with a signature-check-removed `Wow.exe` (such as St0ny's patcher).
- **WotLK-Extensions** (`Sylian1337/WotLK-Extensions`, branch `new-version`) ships as source (no prebuilt GitHub release binary yet): enable the **More than 21 races crashfix** (supports up to 31 playable races — ideal for our 22-race roster!) and **More than 12 classes in LFD** flags in `PatchConfig.h`, compile `WotLKExtensions.dll` + `Patcher.exe` as Win32 (x86) with CMake/MSVC, and run `Patcher.exe` against your backed-up `Wow.exe`.
