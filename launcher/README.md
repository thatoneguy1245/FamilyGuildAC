# Family Guild Launcher (Phase 4)

A tiny Windows launcher for the Family Guild WoW 3.3.5a LAN realm.
Double-click it: it checks the home server for new custom patches, downloads only
what changed, points the game at the Family Guild realm, and has a **Play** button.

- **License:** MIT (see `LICENSE` in this folder). The rest of this repository is AGPL-3.0.
- **Built with:** Go, standard library only, native Windows window. One `.exe`,
  nothing else to install (no .NET, Java, Python, etc.).

## What it does
1. Reads `familyguild-launcher.json` from the same folder as the `.exe`.
2. **Safety guard:** refuses to touch a game folder named `WOW` (the main WoW client)
   unless `allowUnsafeClientFolder` is `true`. Use a copy named `WOW-FamilyGuild`.
   It also checks that `Wow.exe` and `Data` exist in the folder.
3. Downloads `manifest.json` from the patch server on Tower.
4. Compares the SHA-256 of each custom patch (for example `Data/Patch-A.MPQ` or
   `Data/enUS/patch-enUS-A.MPQ`) and downloads only new or changed ones.
   Downloads go to a temporary `.fgdownload` file, are checksum-checked, then renamed
   into place, so a half-finished download never breaks the game.
   To avoid re-reading all ~38 GB on every start, it remembers each patch's size,
   last-write time and SHA-256 in `familyguild-launcher-state.json` in the game folder,
   and only re-hashes a file when its size or date changed. **Check again** forces a
   full re-hash of every patch.
5. Deletes custom patches listed under `retired` in the manifest.
6. Clears the client's `Cache` folder when any patch was added, changed or removed.
7. Makes `Data/enUS/realmlist.wtf` say `set realmlist <realmHost>`.
8. If `manifest.json` has a `clientExe` entry and the local `Wow.exe` is a known stock
   copy (listed in `replaceSha256`), backs it up as `Wow.exe.orig` and installs the
   Family Guild patched `Wow.exe` (GlueXML unlock plus the custom race/class patches).
   Any other `Wow.exe` is left unchanged.
9. Enables **Play**, which starts `Wow.exe` in that client folder.

It only ever writes or deletes custom *letter* patches (`patch-A.MPQ` ... `patch-Z.MPQ`,
`patch-enUS-A.MPQ` ...). Stock files such as `patch-enUS-3.MPQ` are never touched,
even if a manifest asked for it.

## Config file
Copy `familyguild-launcher.example.json` to `familyguild-launcher.json` and edit it:

```json
{
  "serverUrl": "http://YOUR_SERVER_IP:8088",
  "realmHost": "YOUR_SERVER_IP",
  "clientFolder": "C:\\Games\\WOW-FamilyGuild",
  "allowUnsafeClientFolder": false
}
```

`familyguild-launcher.json` is per-PC and should not be committed (it holds the home LAN address).

## Command-line options (optional)
- `--sync-only` update patches and realmlist without opening the window or the game
- `--play` update, then start the game (console)
- `--config <path>` use a different config file
- `--client <folder>` override `clientFolder`
- `--full-check` re-hash every patch instead of using the saved check results
- `--version`

## Build
```bash
cd launcher
go test ./...
bash tests/e2e.sh
GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -ldflags "-H windowsgui -s -w" \
  -o dist/FamilyGuildLauncher.exe ./cmd/familyguild-launcher
```
The GitHub Actions workflow `.github/workflows/launcher-build.yml` runs the tests and
builds `FamilyGuildLauncher-windows-x64.zip` as a downloadable artifact.

## Server side and setup steps
See [`../patchserver/README.md`](../patchserver/README.md).
