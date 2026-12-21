// Package sync implements the Family Guild LAN patch sync logic.
// SPDX-License-Identifier: MIT
package sync

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"strings"
	"time"
)

const ConfigName = "familyguild-launcher.json"

// Config is read from familyguild-launcher.json next to the launcher.
type Config struct {
	ServerURL               string `json:"serverUrl"`               // e.g. http://YOUR_SERVER_IP:8088
	RealmHost               string `json:"realmHost"`               // e.g. YOUR_SERVER_IP
	ClientFolder            string `json:"clientFolder"`            // e.g. C:\\Games\\WOW-FamilyGuild
	AllowUnsafeClientFolder bool   `json:"allowUnsafeClientFolder"` // override the main-client guard
}

// File is one custom patch in the manifest. Path is relative to the client folder.
type File struct {
	Path   string `json:"path"`
	URL    string `json:"url"`
	SHA256 string `json:"sha256"`
	Size   int64  `json:"size"`
}

type Manifest struct {
	Version int      `json:"version"`
	Files   []File   `json:"files"`
	Retired []string `json:"retired"`
}

// Only custom letter patches are ever written or deleted.
var customPatch = regexp.MustCompile(`(?i)^(Data/)?(enUS/)?patch(-enUS)?-[4-9a-z]\.mpq$`)

func LoadConfig(p string) (*Config, error) {
	b, err := os.ReadFile(p)
	if err != nil {
		return nil, err
	}
	var c Config
	if err := json.Unmarshal(b, &c); err != nil {
		return nil, fmt.Errorf("%s is not valid JSON: %w", ConfigName, err)
	}
	c.ServerURL = strings.TrimRight(strings.TrimSpace(c.ServerURL), "/")
	c.RealmHost = strings.TrimSpace(c.RealmHost)
	c.ClientFolder = strings.TrimSpace(c.ClientFolder)
	if c.ServerURL == "" || c.RealmHost == "" {
		return nil, errors.New("serverUrl and realmHost must be set in " + ConfigName)
	}
	if strings.Contains(c.ServerURL, "YOUR_SERVER_IP") || strings.Contains(c.RealmHost, "YOUR_SERVER_IP") {
		return nil, errors.New("please replace YOUR_SERVER_IP in " + ConfigName + " with the Family Guild server address")
	}
	u, err := url.Parse(c.ServerURL)
	if err != nil || (u.Scheme != "http" && u.Scheme != "https") || u.Host == "" {
		return nil, errors.New("serverUrl must look like http://YOUR_SERVER_IP:8088")
	}
	return &c, nil
}

// CheckClientFolder validates the selected client folder and guards David's main client.
func CheckClientFolder(dir string, allowUnsafe bool) error {
	if dir == "" {
		return errors.New("clientFolder is not set in " + ConfigName)
	}
	st, err := os.Stat(dir)
	if err != nil || !st.IsDir() {
		return fmt.Errorf("game folder not found: %s", dir)
	}
	base := filepath.Base(filepath.Clean(dir))
	if strings.EqualFold(base, "WOW") && !strings.Contains(strings.ToLower(base), "familyguild") && !allowUnsafe {
		return fmt.Errorf("refusing to use %s: a folder named WOW looks like the main WoW client. Pick the WOW-FamilyGuild copy, or set allowUnsafeClientFolder to true", dir)
	}
	if _, err := os.Stat(filepath.Join(dir, "Wow.exe")); err != nil {
		return fmt.Errorf("Wow.exe not found in %s", dir)
	}
	if _, err := os.Stat(filepath.Join(dir, "Data")); err != nil {
		return fmt.Errorf("Data folder not found in %s", dir)
	}
	return nil
}

func validRel(p string) (string, error) {
	c := path.Clean(strings.ReplaceAll(p, "\\", "/"))
	if strings.HasPrefix(c, "/") || strings.Contains(c, "..") || strings.Contains(c, ":") || !customPatch.MatchString(c) {
		return "", fmt.Errorf("manifest entry %q is not an allowed custom patch path", p)
	}
	return c, nil
}

func HashFile(p string) (string, error) {
	f, err := os.Open(p)
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := sha256.New()
	if _, err := io.Copy(h, f); err != nil {
		return "", err
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func FetchManifest(client *http.Client, server string) (*Manifest, error) {
	resp, err := client.Get(server + "/manifest.json")
	if err != nil {
		return nil, fmt.Errorf("cannot reach the Family Guild patch server: %w", err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		return nil, fmt.Errorf("patch server returned %s for manifest.json", resp.Status)
	}
	var m Manifest
	if err := json.NewDecoder(io.LimitReader(resp.Body, 1<<20)).Decode(&m); err != nil {
		return nil, fmt.Errorf("manifest.json is invalid: %w", err)
	}
	for i := range m.Files {
		c, err := validRel(m.Files[i].Path)
		if err != nil {
			return nil, err
		}
		m.Files[i].Path = c
		if len(m.Files[i].SHA256) != 64 {
			return nil, fmt.Errorf("manifest entry %s has no valid sha256", c)
		}
	}
	for i := range m.Retired {
		c, err := validRel(m.Retired[i])
		if err != nil {
			return nil, fmt.Errorf("retired: %w", err)
		}
		m.Retired[i] = c
	}
	return &m, nil
}

// Progress is called with a short status line and 0..1 fraction.
type Progress func(msg string, frac float64)

// Result summarises a sync.
type Result struct {
	Downloaded   []string
	Removed      []string
	CacheCleared bool
}

func download(client *http.Client, server string, f File, dst string) error {
	u := f.URL
	if u == "" {
		u = "patches/" + path.Base(f.Path)
	}
	if !strings.HasPrefix(u, "http://") && !strings.HasPrefix(u, "https://") {
		u = server + "/" + strings.TrimLeft(u, "/")
	}
	resp, err := client.Get(u)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		return fmt.Errorf("download %s: %s", u, resp.Status)
	}
	if err := os.MkdirAll(filepath.Dir(dst), 0o755); err != nil {
		return err
	}
	tmp := dst + ".fgdownload"
	out, err := os.Create(tmp)
	if err != nil {
		return err
	}
	h := sha256.New()
	n, err := io.Copy(io.MultiWriter(out, h), resp.Body)
	cerr := out.Close()
	if err == nil {
		err = cerr
	}
	if err == nil && f.Size > 0 && n != f.Size {
		err = fmt.Errorf("%s: size mismatch (got %d, want %d)", f.Path, n, f.Size)
	}
	if err == nil && !strings.EqualFold(hex.EncodeToString(h.Sum(nil)), f.SHA256) {
		err = fmt.Errorf("%s: checksum mismatch after download", f.Path)
	}
	if err != nil {
		os.Remove(tmp)
		return err
	}
	os.Remove(dst) // Windows rename does not overwrite
	return os.Rename(tmp, dst)
}

// Sync brings the client folder in line with the manifest.
func Sync(clientFolder string, server string, m *Manifest, prog Progress) (*Result, error) {
	if prog == nil {
		prog = func(string, float64) {}
	}
	client := &http.Client{Timeout: 30 * time.Minute}
	res := &Result{}
	total := len(m.Files) + len(m.Retired)
	step := 0
	for _, f := range m.Files {
		step++
		dst := filepath.Join(clientFolder, filepath.FromSlash(f.Path))
		if h, err := HashFile(dst); err == nil && strings.EqualFold(h, f.SHA256) {
			prog("Up to date: "+f.Path, float64(step)/float64(total+1))
			continue
		}
		prog("Downloading "+f.Path, float64(step)/float64(total+1))
		if err := download(client, server, f, dst); err != nil {
			return res, err
		}
		res.Downloaded = append(res.Downloaded, f.Path)
	}
	for _, r := range m.Retired {
		step++
		p := filepath.Join(clientFolder, filepath.FromSlash(r))
		if _, err := os.Stat(p); err == nil {
			if err := os.Remove(p); err != nil {
				return res, err
			}
			res.Removed = append(res.Removed, r)
		}
		prog("Checking retired "+r, float64(step)/float64(total+1))
	}
	if len(res.Downloaded) > 0 || len(res.Removed) > 0 {
		cache := filepath.Join(clientFolder, "Cache")
		if _, err := os.Stat(cache); err == nil {
			if err := os.RemoveAll(cache); err != nil {
				return res, fmt.Errorf("could not clear Cache (is the game running?): %w", err)
			}
			res.CacheCleared = true
		}
	}
	prog("Patches are up to date", 1)
	return res, nil
}

var realmRe = regexp.MustCompile(`(?i)^\s*set\s+realmlist\s+`)

// EnsureRealmlist makes Data/enUS/realmlist.wtf point at host. Returns true if changed.
func EnsureRealmlist(clientFolder, host string) (bool, error) {
	dir := filepath.Join(clientFolder, "Data", "enUS")
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return false, err
	}
	p := filepath.Join(dir, "realmlist.wtf")
	want := "set realmlist " + host
	b, err := os.ReadFile(p)
	if err != nil && !os.IsNotExist(err) {
		return false, err
	}
	var lines []string
	found := false
	changed := false
	if err == nil {
		for _, l := range strings.Split(strings.ReplaceAll(string(b), "\r\n", "\n"), "\n") {
			if realmRe.MatchString(l) {
				if found {
					changed = true
					continue
				}
				found = true
				if strings.TrimSpace(l) != want {
					changed = true
				}
				lines = append(lines, want)
				continue
			}
			lines = append(lines, l)
		}
	}
	if !found {
		changed = true
		lines = append([]string{want}, lines...)
	}
	if !changed {
		return false, nil
	}
	out := strings.TrimRight(strings.Join(lines, "\r\n"), "\r\n") + "\r\n"
	tmp := p + ".fgtmp"
	if err := os.WriteFile(tmp, []byte(out), 0o644); err != nil {
		return false, err
	}
	os.Remove(p)
	return true, os.Rename(tmp, p)
}
