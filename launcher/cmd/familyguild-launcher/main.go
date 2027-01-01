// Family Guild LAN launcher.
// SPDX-License-Identifier: MIT
package main

import (
	"flag"
	"fmt"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	sync "familyguild/launcher/internal/sync"
)

var version = "dev"

func exeDir() string {
	p, err := os.Executable()
	if err != nil {
		d, _ := os.Getwd()
		return d
	}
	if rp, err := filepath.EvalSymlinks(p); err == nil {
		p = rp
	}
	return filepath.Dir(p)
}

// runSync does config load, safety check, patch sync and realmlist. Returns the config.
func runSync(cfgPath string, clientOverride string, prog sync.Progress) (*sync.Config, []string, error) {
	return runSyncOpt(cfgPath, clientOverride, prog, false)
}

// runSyncOpt is runSync; forceVerify re-hashes every patch instead of trusting the local state file.
func runSyncOpt(cfgPath string, clientOverride string, prog sync.Progress, forceVerify bool) (*sync.Config, []string, error) {
	var notes []string
	cfg, err := sync.LoadConfig(cfgPath)
	if err != nil {
		return nil, notes, err
	}
	if clientOverride != "" {
		cfg.ClientFolder = clientOverride
	}
	if !filepath.IsAbs(cfg.ClientFolder) && cfg.ClientFolder != "" {
		cfg.ClientFolder = filepath.Join(filepath.Dir(cfgPath), cfg.ClientFolder)
	}
	if err := sync.CheckClientFolder(cfg.ClientFolder, cfg.AllowUnsafeClientFolder); err != nil {
		return cfg, notes, err
	}
	prog("Contacting the Family Guild server...", 0.02)
	m, err := sync.FetchManifest(&http.Client{Timeout: 20 * time.Second}, cfg.ServerURL)
	if err != nil {
		return cfg, notes, err
	}
	res, err := sync.SyncWithOptions(cfg.ClientFolder, cfg.ServerURL, m, prog, forceVerify)
	if err != nil {
		return cfg, notes, err
	}
	if len(res.Downloaded) > 0 {
		notes = append(notes, "Updated: "+strings.Join(res.Downloaded, ", "))
	}
	if len(res.Removed) > 0 {
		notes = append(notes, "Removed old: "+strings.Join(res.Removed, ", "))
	}
	if res.CacheCleared {
		notes = append(notes, "Cleared game cache")
	}
	if res.ExeInstalled {
		notes = append(notes, "Installed the Family Guild patched Wow.exe")
	}
	if res.ExeNote != "" {
		notes = append(notes, res.ExeNote)
	}
	changed, err := sync.EnsureRealmlist(cfg.ClientFolder, cfg.RealmHost)
	if err != nil {
		return cfg, notes, fmt.Errorf("could not update realmlist.wtf: %w", err)
	}
	if changed {
		notes = append(notes, "Set realmlist to "+cfg.RealmHost)
	}
	return cfg, notes, nil
}

func launchGame(clientFolder string) error {
	cmd := exec.Command(filepath.Join(clientFolder, "Wow.exe"))
	cmd.Dir = clientFolder
	return cmd.Start()
}

func main() {
	console := flag.Bool("console", false, "run in console mode (no window)")
	syncOnly := flag.Bool("sync-only", false, "update patches and realmlist, do not launch the game (console)")
	play := flag.Bool("play", false, "console mode: update, then launch the game")
	cfgFlag := flag.String("config", "", "path to "+sync.ConfigName+" (default: next to the launcher)")
	client := flag.String("client", "", "override clientFolder")
	fullCheck := flag.Bool("full-check", false, "re-hash every patch instead of using the saved check results")
	showVer := flag.Bool("version", false, "print version")
	flag.Parse()

	cfgPath := *cfgFlag
	if cfgPath == "" {
		cfgPath = filepath.Join(exeDir(), sync.ConfigName)
	}
	if abs, err := filepath.Abs(cfgPath); err == nil {
		cfgPath = abs
	}

	if *showVer {
		attachConsole()
		fmt.Println("Family Guild launcher", version)
		return
	}
	if *console || *syncOnly || *play || !hasGUI {
		attachConsole()
		cfg, notes, err := runSyncOpt(cfgPath, *client, func(msg string, f float64) {
			fmt.Printf("[%3.0f%%] %s\n", f*100, msg)
		}, *fullCheck)
		for _, n := range notes {
			fmt.Println(" -", n)
		}
		if err != nil {
			fmt.Fprintln(os.Stderr, "ERROR:", err)
			os.Exit(1)
		}
		fmt.Println("Ready to play.")
		if *play {
			if err := launchGame(cfg.ClientFolder); err != nil {
				fmt.Fprintln(os.Stderr, "ERROR launching Wow.exe:", err)
				os.Exit(1)
			}
		}
		return
	}
	runGUI(cfgPath)
}
