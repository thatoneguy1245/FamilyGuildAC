#!/usr/bin/env python3
"""Tests for scripts/patch_wow_exe.py using synthetic PE32 files (no Blizzard binaries).

Run from the repo root:  python3 tests/test_client_upgrades.py
"""
import importlib.util
import os
import struct
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


pw = load("patch_wow_exe", "scripts/patch_wow_exe.py")


def make_pe(path, laa=False, glue="original", machine=0x014C, magic=0x010B, size=0x420000):
    data = bytearray(b"\x00" * size)
    data[:2] = b"MZ"
    pe_off = 0x110  # stock 12340: characteristics at 0x126
    struct.pack_into("<I", data, 0x3C, pe_off)
    data[pe_off:pe_off + 4] = b"PE\0\0"
    struct.pack_into("<H", data, pe_off + 4, machine)
    struct.pack_into("<H", data, pe_off + 22, 0x0103 | (0x20 if laa else 0))
    struct.pack_into("<H", data, pe_off + 24, magic)
    for off, orig, patched in pw.GLUE_PATCHES:
        if glue == "original":
            data[off:off + len(orig)] = orig
        elif glue == "patched":
            data[off:off + len(patched)] = patched
        elif glue == "foreign":
            data[off:off + len(orig)] = b"\x90" * len(orig)
    with open(path, "wb") as f:
        f.write(data)
    return bytes(data)


class PatcherTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.exe = os.path.join(self.tmp.name, "Wow.exe")

    def tearDown(self):
        self.tmp.cleanup()

    def read(self, p=None):
        with open(p or self.exe, "rb") as f:
            return f.read()

    def test_characteristics_offset_matches_stock(self):
        make_pe(self.exe)
        pe = pw.parse_pe(self.read())
        self.assertEqual(pe.characteristics_offset, 0x126)
        self.assertTrue(pe.is_32bit)
        self.assertFalse(pe.laa)

    def test_apply_backs_up_and_patches(self):
        orig = make_pe(self.exe)
        pw.apply(self.exe)
        st = pw.status(self.exe)
        self.assertTrue(st["laa"])
        self.assertEqual(st["glue"], "patched")
        self.assertEqual(self.read(self.exe + pw.BACKUP_SUFFIX), orig)
        patched = self.read()
        self.assertEqual(patched[0x126], 0x23)
        # only the intended bytes changed
        diff = [i for i in range(len(orig)) if orig[i] != patched[i]]
        allowed = {0x126}
        for off, _, p in pw.GLUE_PATCHES:
            allowed.update(range(off, off + len(p)))
        self.assertTrue(set(diff) <= allowed, diff)

    def test_idempotent_and_backup_preserved(self):
        orig = make_pe(self.exe)
        pw.apply(self.exe)
        first = self.read()
        msgs = pw.apply(self.exe)
        self.assertEqual(self.read(), first)
        self.assertIn("Nothing to change.", msgs)
        self.assertEqual(self.read(self.exe + pw.BACKUP_SUFFIX), orig)

    def test_already_glue_unlocked_only_sets_laa(self):
        make_pe(self.exe, glue="patched")
        pw.apply(self.exe)
        st = pw.status(self.exe)
        self.assertTrue(st["laa"])
        self.assertEqual(st["glue"], "patched")

    def test_unknown_glue_refused_without_writing(self):
        orig = make_pe(self.exe, glue="foreign")
        self.assertEqual(pw.status(self.exe)["glue"], "unknown")
        with self.assertRaises(pw.PatchError):
            pw.apply(self.exe)
        self.assertEqual(self.read(), orig)
        self.assertFalse(os.path.exists(self.exe + pw.BACKUP_SUFFIX))
        # LAA-only still allowed
        pw.apply(self.exe, glue=False)
        self.assertTrue(pw.status(self.exe)["laa"])
        self.assertEqual(pw.status(self.exe)["glue"], "unknown")

    def test_dry_run_writes_nothing(self):
        orig = make_pe(self.exe)
        pw.apply(self.exe, dry_run=True)
        self.assertEqual(self.read(), orig)
        self.assertFalse(os.path.exists(self.exe + pw.BACKUP_SUFFIX))

    def test_restore(self):
        orig = make_pe(self.exe)
        pw.apply(self.exe)
        self.assertNotEqual(self.read(), orig)
        pw.restore(self.exe)
        self.assertEqual(self.read(), orig)

    def test_rejects_64bit_and_non_pe(self):
        make_pe(self.exe, machine=0x8664, magic=0x020B)
        with self.assertRaises(pw.PatchError):
            pw.apply(self.exe)
        with open(self.exe, "wb") as f:
            f.write(b"not an exe")
        with self.assertRaises(pw.PatchError):
            pw.status(self.exe)

    def test_cli(self):
        make_pe(self.exe)
        self.assertEqual(pw.main(["--wow-dir", self.tmp.name, "--apply"]), 0)
        self.assertTrue(pw.status(self.exe)["laa"])
        self.assertEqual(pw.main(["--exe", self.exe, "--restore"]), 0)
        self.assertFalse(pw.status(self.exe)["laa"])


ic = load("install_client_upgrades", "scripts/install_client_upgrades.py")
STAGE = os.environ.get("FG_CLIENT_UPGRADES_STAGE", "/workspace/fg-work/client-upgrades/staged/pack")


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.wow = os.path.join(self.tmp.name, "WOW-FamilyGuild")
        os.makedirs(os.path.join(self.wow, "Data"))
        open(os.path.join(self.wow, "Wow.exe"), "wb").close()

    def tearDown(self):
        self.tmp.cleanup()

    def test_aio_install_and_uninstall(self):
        self.assertEqual(ic.main(["--wow-dir", self.wow, "--aio"]), 0)
        self.assertTrue(os.path.isfile(os.path.join(self.wow, "Interface", "AddOns", "AIO_Client", "AIO_Client.toc")))
        self.assertEqual(ic.main(["--wow-dir", self.wow, "--aio", "--uninstall"]), 0)
        self.assertFalse(os.path.isdir(os.path.join(self.wow, "Interface", "AddOns", "AIO_Client")))

    @unittest.skipUnless(os.path.isdir(STAGE), "staged downloads not present")
    def test_dxvk_and_dragonui(self):
        with open(os.path.join(self.wow, "d3d9.dll"), "wb") as f:
            f.write(b"old wrapper")
        self.assertEqual(ic.main(["--wow-dir", self.wow, "--all", "--stage", STAGE, "--dry-run"]), 0)
        self.assertFalse(os.path.exists(os.path.join(self.wow, "Interface")))
        self.assertEqual(ic.main(["--wow-dir", self.wow, "--all", "--stage", STAGE]), 0)
        addons = os.path.join(self.wow, "Interface", "AddOns")
        for d in ("AIO_Client", "DragonUI", "DragonUI_Options"):
            self.assertTrue(os.path.isdir(os.path.join(addons, d)), d)
        with open(os.path.join(self.wow, "d3d9.dll"), "rb") as f:
            self.assertEqual(f.read(2), b"MZ")
        with open(os.path.join(self.wow, "d3d9.dll.familyguild-prev"), "rb") as f:
            self.assertEqual(f.read(), b"old wrapper")
        self.assertTrue(os.path.isfile(os.path.join(self.wow, "dxvk.conf")))
        self.assertEqual(ic.main(["--wow-dir", self.wow, "--dxvk", "--uninstall"]), 0)
        with open(os.path.join(self.wow, "d3d9.dll"), "rb") as f:
            self.assertEqual(f.read(), b"old wrapper")

    def test_main_client_guard(self):
        main = os.path.join(self.tmp.name, "Downloads", "WOW")
        os.makedirs(os.path.join(main, "Data"))
        self.assertEqual(ic.main(["--wow-dir", main, "--aio"]), 2)
        self.assertFalse(os.path.exists(os.path.join(main, "Interface")))

    def test_not_a_client(self):
        empty = os.path.join(self.tmp.name, "empty")
        os.makedirs(empty)
        self.assertEqual(ic.main(["--wow-dir", empty, "--aio"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
