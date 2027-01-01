// SPDX-License-Identifier: MIT
package sync

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func sum(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }

func fakeClient(t *testing.T, name string) string {
	dir := filepath.Join(t.TempDir(), name)
	os.MkdirAll(filepath.Join(dir, "Data", "enUS"), 0o755)
	os.MkdirAll(filepath.Join(dir, "Cache", "WDB"), 0o755)
	os.WriteFile(filepath.Join(dir, "Cache", "WDB", "x.wdb"), []byte("c"), 0o644)
	os.WriteFile(filepath.Join(dir, "Wow.exe"), []byte("MZ"), 0o644)
	return dir
}

type srv struct {
	files map[string][]byte
	m     Manifest
}

func (s *srv) handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/manifest.json", func(w http.ResponseWriter, r *http.Request) { json.NewEncoder(w).Encode(s.m) })
	mux.HandleFunc("/patches/", func(w http.ResponseWriter, r *http.Request) {
		b, ok := s.files[strings.TrimPrefix(r.URL.Path, "/patches/")]
		if !ok {
			http.NotFound(w, r)
			return
		}
		w.Write(b)
	})
	return mux
}

func TestSyncLifecycle(t *testing.T) {
	client := fakeClient(t, "WOW-FamilyGuild")
	en := filepath.Join(client, "Data", "enUS")
	stock := filepath.Join(en, "patch-enUS-3.MPQ")
	os.WriteFile(stock, []byte("stock"), 0o644)
	os.WriteFile(filepath.Join(en, "patch-enUS-B.MPQ"), []byte("old custom"), 0o644)

	a := []byte("MPQ patch A v1")
	s := &srv{files: map[string][]byte{"patch-enUS-A.MPQ": a}}
	s.m = Manifest{Version: 1,
		Files:   []File{{Path: "Data/enUS/patch-enUS-A.MPQ", URL: "patches/patch-enUS-A.MPQ", SHA256: sum(a), Size: int64(len(a))}},
		Retired: []string{"Data/enUS/patch-enUS-B.MPQ"}}
	ts := httptest.NewServer(s.handler())
	defer ts.Close()
	hc := &http.Client{}

	m, err := FetchManifest(hc, ts.URL)
	if err != nil {
		t.Fatal(err)
	}
	res, err := Sync(client, ts.URL, m, nil)
	if err != nil {
		t.Fatal(err)
	}
	if len(res.Downloaded) != 1 || len(res.Removed) != 1 || !res.CacheCleared {
		t.Fatalf("unexpected result %+v", res)
	}
	if b, _ := os.ReadFile(filepath.Join(en, "patch-enUS-A.MPQ")); string(b) != string(a) {
		t.Fatal("patch A not installed")
	}
	if _, err := os.Stat(filepath.Join(en, "patch-enUS-B.MPQ")); !os.IsNotExist(err) {
		t.Fatal("retired patch B not removed")
	}
	if _, err := os.Stat(filepath.Join(client, "Cache")); !os.IsNotExist(err) {
		t.Fatal("cache not cleared")
	}
	if _, err := os.Stat(filepath.Join(en, "patch-enUS-A.MPQ.fgdownload")); !os.IsNotExist(err) {
		t.Fatal("temp download left behind")
	}

	// Second run: nothing to do, cache untouched.
	os.MkdirAll(filepath.Join(client, "Cache"), 0o755)
	res, err = Sync(client, ts.URL, m, nil)
	if err != nil || len(res.Downloaded)+len(res.Removed) != 0 || res.CacheCleared {
		t.Fatalf("second run should be a no-op: %+v %v", res, err)
	}

	// Changed patch on server: re-download.
	a2 := []byte("MPQ patch A v2 - bigger")
	s.files["patch-enUS-A.MPQ"] = a2
	s.m.Files[0].SHA256, s.m.Files[0].Size = sum(a2), int64(len(a2))
	m, _ = FetchManifest(hc, ts.URL)
	res, err = Sync(client, ts.URL, m, nil)
	if err != nil || len(res.Downloaded) != 1 {
		t.Fatalf("changed patch not updated: %+v %v", res, err)
	}
	if b, _ := os.ReadFile(filepath.Join(en, "patch-enUS-A.MPQ")); string(b) != string(a2) {
		t.Fatal("patch A v2 not installed")
	}
	if b, _ := os.ReadFile(stock); string(b) != "stock" {
		t.Fatal("stock patch modified")
	}
}

func TestCorruptDownloadRejected(t *testing.T) {
	client := fakeClient(t, "WOW-FamilyGuild")
	good := []byte("good")
	s := &srv{files: map[string][]byte{"Patch-A.MPQ": []byte("tampered")}}
	s.m = Manifest{Files: []File{{Path: "Data/Patch-A.MPQ", SHA256: sum(good), Size: int64(len(good))}}}
	ts := httptest.NewServer(s.handler())
	defer ts.Close()
	m, err := FetchManifest(http.DefaultClient, ts.URL)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := Sync(client, ts.URL, m, nil); err == nil {
		t.Fatal("expected checksum/size error")
	}
	if _, err := os.Stat(filepath.Join(client, "Data", "Patch-A.MPQ")); !os.IsNotExist(err) {
		t.Fatal("bad file installed")
	}
}

func TestManifestRejectsUnsafePaths(t *testing.T) {
	for _, p := range []string{"../../evil.mpq", "Data/enUS/patch-enUS-3.MPQ", "Wow.exe", "Data/enUS/locale-enUS.MPQ", "C:/x/patch-A.MPQ", "/Data/patch-A.MPQ"} {
		s := &srv{m: Manifest{Retired: []string{p}}}
		ts := httptest.NewServer(s.handler())
		_, err := FetchManifest(http.DefaultClient, ts.URL)
		ts.Close()
		if err == nil {
			t.Errorf("path %q should be rejected", p)
		}
	}
	for _, p := range []string{"Data/Patch-4.MPQ", "Data/Patch-5.MPQ", "Data/Patch-6.MPQ", "Data/Patch-A.MPQ", "Data/Patch-Z.MPQ", "Data/enUS/patch-enUS-A.MPQ", "patch-B.mpq", "enUS/patch-enUS-Z.MPQ"} {
		if _, err := validRel(p); err != nil {
			t.Errorf("path %q should be allowed: %v", p, err)
		}
	}
}

func TestClientFolderGuard(t *testing.T) {
	main := fakeClient(t, "WOW")
	if err := CheckClientFolder(main, false); err == nil || !strings.Contains(err.Error(), "refusing") {
		t.Fatalf("main WOW folder should be refused, got %v", err)
	}
	if err := CheckClientFolder(main, true); err != nil {
		t.Fatalf("override should allow: %v", err)
	}
	if err := CheckClientFolder(fakeClient(t, "WOW-FamilyGuild"), false); err != nil {
		t.Fatal(err)
	}
	if err := CheckClientFolder(filepath.Join(t.TempDir(), "missing"), false); err == nil {
		t.Fatal("missing folder should fail")
	}
}

func TestRealmlist(t *testing.T) {
	c := fakeClient(t, "WOW-FamilyGuild")
	p := filepath.Join(c, "Data", "enUS", "realmlist.wtf")
	ch, err := EnsureRealmlist(c, "realm.lan")
	if err != nil || !ch {
		t.Fatalf("create: %v %v", ch, err)
	}
	if b, _ := os.ReadFile(p); string(b) != "set realmlist realm.lan\r\n" {
		t.Fatalf("got %q", b)
	}
	os.WriteFile(p, []byte("SET realmlist old.host\r\nset realmlist dup\r\nset patchlist x\r\n"), 0o644)
	ch, _ = EnsureRealmlist(c, "realm.lan")
	b, _ := os.ReadFile(p)
	if !ch || string(b) != "set realmlist realm.lan\r\nset patchlist x\r\n" {
		t.Fatalf("update got %q", b)
	}
	ch, _ = EnsureRealmlist(c, "realm.lan")
	if ch {
		t.Fatal("should be unchanged")
	}
}

func TestLoadConfig(t *testing.T) {
	d := t.TempDir()
	p := filepath.Join(d, ConfigName)
	os.WriteFile(p, []byte(`{"serverUrl":"http://YOUR_SERVER_IP:8088","realmHost":"YOUR_SERVER_IP","clientFolder":"x"}`), 0o644)
	if _, err := LoadConfig(p); err == nil {
		t.Fatal("placeholder should be rejected")
	}
	os.WriteFile(p, []byte(`{"serverUrl":"http://10.0.0.5:8088/","realmHost":"10.0.0.5","clientFolder":"x"}`), 0o644)
	c, err := LoadConfig(p)
	if err != nil || c.ServerURL != "http://10.0.0.5:8088" {
		t.Fatalf("load: %+v %v", c, err)
	}
}

func TestStateCacheSkipsRehashAndDetectsChanges(t *testing.T) {
	client := fakeClient(t, "WOW-FamilyGuild")
	a := []byte("MPQ patch A v1")
	s := &srv{files: map[string][]byte{"Patch-A.MPQ": a}}
	s.m = Manifest{Version: 1, Files: []File{{Path: "Data/Patch-A.MPQ", URL: "patches/Patch-A.MPQ", SHA256: sum(a), Size: int64(len(a))}}}
	ts := httptest.NewServer(s.handler())
	defer ts.Close()
	m, err := FetchManifest(http.DefaultClient, ts.URL)
	if err != nil {
		t.Fatal(err)
	}
	// First run downloads and records state.
	res, err := Sync(client, ts.URL, m, nil)
	if err != nil || len(res.Downloaded) != 1 {
		t.Fatalf("first: %+v %v", res, err)
	}
	if _, err := os.Stat(filepath.Join(client, StateName)); err != nil {
		t.Fatal("state file not written")
	}
	// Second run: unchanged file accepted from state without hashing.
	res, err = Sync(client, ts.URL, m, nil)
	if err != nil || res.FromCache != 1 || res.Hashed != 0 || len(res.Downloaded) != 0 {
		t.Fatalf("cached run: %+v %v", res, err)
	}
	// Full verify re-hashes.
	res, err = SyncWithOptions(client, ts.URL, m, nil, true)
	if err != nil || res.Hashed != 1 || res.FromCache != 0 || len(res.Downloaded) != 0 {
		t.Fatalf("forced run: %+v %v", res, err)
	}
	// Local corruption with a changed size/mtime is detected and repaired.
	p := filepath.Join(client, "Data", "Patch-A.MPQ")
	os.WriteFile(p, []byte("corrupt content!!"), 0o644)
	res, err = Sync(client, ts.URL, m, nil)
	if err != nil || len(res.Downloaded) != 1 {
		t.Fatalf("corrupt local not repaired: %+v %v", res, err)
	}
	if b, _ := os.ReadFile(p); string(b) != string(a) {
		t.Fatal("patch not restored")
	}
	// Server publishes a new version; cached local file is replaced without rehashing.
	a2 := []byte("MPQ patch A v2")
	s.files["Patch-A.MPQ"] = a2
	s.m.Files[0].SHA256, s.m.Files[0].Size = sum(a2), int64(len(a2))
	m, _ = FetchManifest(http.DefaultClient, ts.URL)
	res, err = Sync(client, ts.URL, m, nil)
	if err != nil || len(res.Downloaded) != 1 || res.FromCache != 1 {
		t.Fatalf("server update: %+v %v", res, err)
	}
	if b, _ := os.ReadFile(p); string(b) != string(a2) {
		t.Fatal("patch v2 not installed")
	}
}

func TestClientExeInstalledOnlyOverStock(t *testing.T) {
	client := fakeClient(t, "WOW-FamilyGuild")
	exe := filepath.Join(client, "Wow.exe")
	stock := []byte("MZ stock exe")
	patched := []byte("MZ patched exe")
	os.WriteFile(exe, stock, 0o644)
	s := &srv{files: map[string][]byte{"client/Wow.exe": patched}}
	s.m = Manifest{Version: 1, ClientExe: &ClientExe{Path: "Wow.exe", URL: "patches/client/Wow.exe", SHA256: sum(patched), Size: int64(len(patched)), ReplaceSHA256: []string{sum(stock)}, BackupAs: "Wow.exe.orig"}}
	ts := httptest.NewServer(s.handler())
	defer ts.Close()
	m, err := FetchManifest(http.DefaultClient, ts.URL)
	if err != nil {
		t.Fatal(err)
	}
	res, err := Sync(client, ts.URL, m, nil)
	if err != nil || !res.ExeInstalled {
		t.Fatalf("stock exe not replaced: %+v %v", res, err)
	}
	if b, _ := os.ReadFile(exe); string(b) != string(patched) {
		t.Fatal("patched exe not installed")
	}
	if b, _ := os.ReadFile(exe + ".orig"); string(b) != string(stock) {
		t.Fatal("stock exe not backed up")
	}
	res, err = Sync(client, ts.URL, m, nil)
	if err != nil || res.ExeInstalled {
		t.Fatalf("second run should leave patched exe: %+v %v", res, err)
	}
	// Unknown exe is left alone.
	os.WriteFile(exe, []byte("MZ something else"), 0o644)
	res, err = Sync(client, ts.URL, m, nil)
	if err != nil || res.ExeInstalled || res.ExeNote == "" {
		t.Fatalf("unknown exe handling: %+v %v", res, err)
	}
	if b, _ := os.ReadFile(exe); string(b) != "MZ something else" {
		t.Fatal("unknown exe overwritten")
	}
	// Bad clientExe path rejected.
	s.m.ClientExe.Path = "Data/Wow.exe"
	m, _ = FetchManifest(http.DefaultClient, ts.URL)
	if _, err := Sync(client, ts.URL, m, nil); err == nil {
		t.Fatal("bad clientExe path accepted")
	}
}
