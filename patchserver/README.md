# Family Guild LAN patch server (Phase 4)

Serves `manifest.json` and the custom MPQ patches to the Family Guild launcher
over the home network. MIT licensed (see `LICENSE`). Nothing here is deployed
automatically; David approves starting it on Tower.

Files:
- `generate-patch-manifest.sh` scans `patches/` and writes `manifest.json` (SHA-256 + size).
- `docker-compose.patchserver.yml` runs `nginx:alpine`, read-only, on LAN port **8088**.
- `nginx.conf` nginx settings (no folder listing, scripts not served).
- `patches/` put custom MPQs here.

## Tower setup (one time)
1. Copy this `patchserver` folder to the Family Guild project on Tower, e.g.
   `/mnt/user/projects/FamilyGuild/patchserver`.
2. Put the custom patches in `patches/`:
   - `patches/Data/Patch-A.MPQ` goes to the client's `Data` folder
   - `patches/patch-enUS-A.MPQ` (or `patches/Data/enUS/...`) goes to `Data/enUS`
3. Build the manifest:
   ```bash
   cd /mnt/user/projects/FamilyGuild/patchserver
   bash generate-patch-manifest.sh
   ```
4. Start the server (after David OKs it):
   ```bash
   docker compose -f docker-compose.patchserver.yml up -d
   ```
5. Check from any PC browser: `http://YOUR_SERVER_IP:8088/manifest.json` should show the manifest.

## Publishing a new patch later
1. Copy the new/changed MPQ into `patches/`.
2. If a custom patch should be removed from everyone's game, add its client path
   (e.g. `Data/enUS/patch-enUS-B.MPQ`) on its own line in `patches/retired.txt`,
   and delete that MPQ from `patches/`.
3. Run `bash generate-patch-manifest.sh` again. No restart needed.

## Family PC setup (one time per PC)
1. Copy the Family Guild client folder (named `WOW-FamilyGuild`) to the PC.
   Do not use the main `WOW` folder.
2. Download `FamilyGuildLauncher-windows-x64.zip` from the GitHub Actions run of
   "Family Guild launcher build" and unzip it into its own folder, e.g. `C:\Games\FamilyGuildLauncher`.
3. Rename `familyguild-launcher.example.json` to `familyguild-launcher.json`.
4. Open it in Notepad and replace `YOUR_SERVER_IP` (both places) with the Tower address,
   and set `clientFolder` to the `WOW-FamilyGuild` folder. Use double backslashes, e.g.
   `"clientFolder": "C:\\Games\\WOW-FamilyGuild"`.
5. Double-click `FamilyGuildLauncher.exe`. If Windows SmartScreen warns about an
   unknown app, click **More info** then **Run anyway** (it is unsigned).
6. Wait for "Ready to play!" and click **Play**.

Next time, just double-click the launcher again.
