# Family Guild Client Upgrades & AIO Magic Tier HUD

This pack adds four client-side upgrades plus a Magic Tier button inside the Character Info window. Everything here is built and tested on the box only: nothing was deployed to Tower, and no family PC or the main WoW client was touched. Binary pieces (DXVK `d3d9.dll`, DragonUI add-on files, a patched `Wow.exe`) are never committed; they are downloaded or built into a staging folder outside git.

| # | Upgrade | What you get | Files |
|---|---------|--------------|-------|
| 1 | **Magic Tier button in the Character Info window** (AIO) | A small button such as `Tier 3 (Lv 15-21)` on the character sheet (opened with `C`) that shows the highest tier you can cast. Nothing floats on screen during play. Click it to see Core vs Earned spells for every tier. | `scripts/lua/AIO_Server/`, `scripts/lua/familyguild/fg_magic_tier_hud.lua`, `scripts/lua/familyguild/fg_magic_tier_hud_client.lua`, `client-addons/AIO_Client/` |
| 2 | **Clearer `#tier`** | The first line of `#tier`, `#tier all` and `#tier earned` now reads `You can currently cast up to Tier X (levels A-B)`. | `scripts/lua/familyguild/fg_magic_tiers.lua` |
| 3 | **4 GB (LAA) + GlueXML-unlocked `Wow.exe`** | A repeatable patcher that backs up `Wow.exe` first, then turns on the 4 GB flag and unlocks custom GlueXML (needed for the 4-column character creation screen). | `scripts/patch_wow_exe.py`, `scripts/patch_wow_exe.bat` |
| 4 | **DXVK + modern UI** | DXVK 3.2.1 (Direct3D 9 to Vulkan) for smoother play on modern GPUs, plus DragonUI v3.0 (retail / Dragonflight-style UI) and the AIO client add-on. | `scripts/install_client_upgrades.py` |

---

## 1. Magic Tier button in the Character Info window

David asked: *"can you make it so I can see what tier I can cast?"*

### How it works
- **AIO** ([Rochet2/AIO](https://github.com/Rochet2/AIO), GPL-2.0-or-later, commit `087e279`) lets server Lua scripts (mod-ale / Eluna) send small add-on windows to the game client. It is vendored unchanged in `scripts/lua/AIO_Server/` (server) and `client-addons/AIO_Client/` (client add-on).
- `fg_magic_tier_hud.lua` (server) builds a snapshot for each player from the same 7-level ladder as `fg_0_magic_tier_ladder.lua`: Tier 1 = levels 1-7, Tier 2 = 8-14, ... Tier 10 = 64-70, Super-Tier = 71-100 (`tier = min(11, floor((level-1)/7)+1)`).
- `fg_magic_tier_hud_client.lua` (client UI) is stored on the server. AIO sends it to each player's `AIO_Client` add-on and the client caches it, so family PCs only need the `AIO_Client` add-on. Changes to the HUD reach everyone on their next login without copying files.
- The snapshot lists, for each tier, the **Core** spells (learned automatically) and **Earned** spells (Archivist Pell, `#tier learn`, quests, tomes) that apply to the player's class and faction, each marked learned / ready / locked.

### Using it in game
- David asked that nothing sit on screen all the time, so there is **no floating badge**. The tier button is a child of `PaperDollFrame` (the Character tab of the Character Info window), so it is hidden during normal play and appears only while the character sheet is open (`C` key). It sits at the top centre of the sheet, just under the character name. Examples: `Tier 1 (Lv 1-7)`, `Tier 3 (Lv 15-21)`, `Super-Tier (Lv 71+)`.
- If another add-on replaces the character sheet and `PaperDollFrame` is missing, the button falls back to `CharacterFrame`; if neither exists it stays hidden, and `/fgtier` still works.
- **Click** the tier button to open the Magic Tiers window. The headline repeats `You can currently cast up to Tier X (levels A-B)`. Tier buttons switch between tiers.
- `/fgtier` (or `/tierhud`) opens the Magic Tiers window directly; `/fgtier hide` closes it.
- `#tier hud` in chat opens (or closes) the Magic Tiers window directly.
- The tier button refreshes on login, on level-up, when a spell is learned, and about every 10 seconds if an earned spell changed.

### Server install (at deploy time)
1. Copy `scripts/lua/AIO_Server/` and the two `fg_magic_tier_hud*.lua` files so they end up under the server's `lua_scripts/` folder. In this repo, `scripts/lua/` is mounted at `lua_scripts/scripts/`, so the layout becomes `lua_scripts/scripts/AIO_Server/...` and `lua_scripts/scripts/familyguild/fg_magic_tier_hud.lua`.
2. Restart `ac-worldserver` and check the log for Lua errors. If `AIO_Server` is missing, the HUD script prints one warning and turns itself off; the rest of the server keeps running.
3. No SQL changes are needed.

### Client install
Copy `client-addons/AIO_Client` to `<Family Guild client>\Interface\AddOns\AIO_Client` (the installer below does this), then enable **AIO** in the AddOns list at the character screen.

---

## 2. 4 GB Large Address Aware + GlueXML unlock for `Wow.exe`

Stock 3.3.5a build 12340 `Wow.exe` can only use 2 GB of memory, and it refuses modified `Interface\GlueXML` files, which the 4-column character creation screen needs.

`scripts/patch_wow_exe.py` (standard library only) does both changes:
- **4 GB flag:** sets `IMAGE_FILE_LARGE_ADDRESS_AWARE` in the PE header (the stock byte at file offset `0x126` is `0x03`; patched it is `0x23`). On 64-bit Windows this lets the 32-bit client use up to 4 GB.
- **GlueXML unlock:** the six byte patches of the "Allow custom GlueXML" patch (offsets and bytes from the MIT-licensed St0ny patcher).

Safety behaviour:
- Before the first change it saves `Wow.exe.familyguild-original` (never overwritten later) and `Wow.exe.familyguild-prev` (the file as it was just before this run).
- It only writes the GlueXML bytes when every spot holds the known stock bytes or is already patched. If another patcher changed those bytes in a way it does not recognise, it stops and writes nothing.
- It refuses files that are not 32-bit Windows executables.
- Running it twice is safe (already-applied patches are skipped).

### Steps for David (on each family PC, Family Guild client copy only)
1. Close WoW.
2. Copy `scripts/patch_wow_exe.py` and `scripts/patch_wow_exe.bat` into the Family Guild client folder (for example `C:\Games\WOW-FamilyGuild`). Do **not** use your main WoW client in `Downloads\WOW`.
3. Check the current state (changes nothing):
   ```bat
   py scripts\patch_wow_exe.py --wow-dir "C:\Games\WOW-FamilyGuild" --status
   ```
   Or double-click `patch_wow_exe.bat`; it shows the status and asks before applying.
4. Back up and apply both patches:
   ```bat
   py scripts\patch_wow_exe.py --wow-dir "C:\Games\WOW-FamilyGuild" --apply
   ```
   Use `--laa-only` or `--glue-only` to apply just one. If the Family Guild client was already GlueXML-unlocked by another tool, the status shows `GlueXML: unlocked` and only the 4 GB flag is changed.
5. To undo: `py scripts\patch_wow_exe.py --wow-dir "C:\Games\WOW-FamilyGuild" --restore`.

Python 3 for Windows is needed for the `.py` / `.bat` (the `py` launcher). If a PC has no Python, the same two patches can be applied with St0ny's patcher (presets already include 4 GB + custom GlueXML).

> Note: the byte offsets target the stock 12340 layout. If the Family Guild `Wow.exe` has already been changed by a tool that moves or grows the file (for example a DLL-import patcher such as Awesome WotLK or WotLK-Extensions), run `--status` first. If GlueXML shows `unknown / other patcher`, apply `--laa-only`, which only touches the PE header.

---

## 3. DXVK and the modern UI

### DXVK (Direct3D 9 to Vulkan)
- Uses **DXVK 3.2.1** ([doitsujin/dxvk](https://github.com/doitsujin/dxvk), zlib license). The release still ships 32-bit DLLs; the installer takes `x32/d3d9.dll` (WoW 3.3.5a is a 32-bit Direct3D 9 program) and puts it next to `Wow.exe`. Windows loads a DLL from the program folder first, so WoW uses DXVK.
- Needs a GPU driver with Vulkan support (any reasonably modern NVIDIA / AMD / Intel driver).
- If a `d3d9.dll` already exists, it is saved as `d3d9.dll.familyguild-prev`.
- `dxvk.conf` is written with `d3d9.maxFrameLatency = 1`. Uncomment `# dxvk.hud = fps` to show FPS while testing.
- To undo: `--dxvk --uninstall` removes DXVK's `d3d9.dll` and restores the previous one if there was one.

### Modern / Dragonflight-style UI
- Uses **DragonUI v3.0** ([NeticSoul/DragonUI](https://github.com/NeticSoul/DragonUI), MIT), a modular retail-style UI for 3.3.5a. It is already the UI chosen in the earlier QoL bundle, so this pack reuses it instead of adding a second UI that would fight it.
- Alternatives looked at: `yuritsuki/WoW-DragonflightUI` (MIT, marked WIP, only castbar / chat / unit frames) and `s0h2x/pretty_actionbar` (no license listed). They are not installed by default.
- DragonUI only changes in-game frames. It does not touch GlueXML, so the custom character creation screen is unaffected. The AIO tier button lives inside the character sheet and its window is a normal movable dialog, so it works with or without DragonUI. Turn DragonUI on or off per character from the AddOns button; settings are under `/dui`.

### Installer
```bash
# Build the ready-to-copy pack in a staging folder outside git:
python3 scripts/install_client_upgrades.py --stage /workspace/fg-work/client-upgrades/staged/pack --stage-pack

# Or install straight into a Family Guild client copy (Windows: py ...):
python3 scripts/install_client_upgrades.py --wow-dir "C:\Games\WOW-FamilyGuild" --all --dry-run
python3 scripts/install_client_upgrades.py --wow-dir "C:\Games\WOW-FamilyGuild" --all
```
The installer refuses a folder that looks like the main client (`...\Downloads\WOW`) and any folder that is not a WoW client. Downloads are checked against pinned SHA-256 values (DXVK tarball `18798917...405c`, DragonUI zip `2f795999...5b3`).

### Launcher
The Family Guild launcher syncs only custom patch MPQs (`Data/patch-*.MPQ`). Add-ons, `d3d9.dll` and `Wow.exe` are not MPQs, so they are installed once per PC with the scripts above (or by copying the staged `FamilyGuild-ClientUpgrades` folder into the client folder). Adding these files to the launcher manifest would need a launcher change and is left for later.

---

## 4. Tests

```bash
lua5.1 tests/magic_tier_hud_sim.lua          # server HUD snapshot, badge text for levels 1-100, #tier first line
lua5.1 tests/magic_tier_hud_client_sim.lua   # client character-sheet tier button/window against a mocked 3.3.5a UI API
lua5.1 tests/magic_tiers_7level_sim.lua      # existing Magic Tiers tests
python3 tests/test_client_upgrades.py        # Wow.exe patcher + installer
for f in scripts/lua/familyguild/*.lua; do luac -p "$f"; done
```
