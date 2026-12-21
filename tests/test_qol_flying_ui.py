#!/usr/bin/env python3
"""Unit tests for Family Guild Old-World Flying, QoL configs, and Client UI installer."""

from __future__ import annotations

import pathlib
import struct
import sys
import tempfile
import unittest
import zipfile

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import patch_areatable_flying as paf  # noqa: E402
import install_client_ui_and_extensions as icue  # noqa: E402


def make_synthetic_areatable(rows: list[tuple[int, int, int]]) -> bytes:
    """Build a minimal valid 36-field WDBC AreaTable.dbc from (id, continent_id, flags) tuples."""
    field_count = 36
    rec_size = field_count * 4
    strings = b"\x00Elwynn Forest\x00Durotar\x00Eversong Woods\x00Borean Tundra\x00"
    header = struct.pack("<4s4I", b"WDBC", len(rows), field_count, rec_size, len(strings))
    body = bytearray()
    for aid, cid, flags in rows:
        rec = [0] * field_count
        rec[0] = aid
        rec[1] = cid
        rec[4] = flags
        body.extend(struct.pack(f"<{field_count}I", *rec))
    return header + bytes(body) + strings


class TestPatchAreaTableFlying(unittest.TestCase):
    def test_patches_target_continents_and_preserves_sentinels_and_northrend(self) -> None:
        raw = make_synthetic_areatable([
            (12, 0, 0x00000040),            # EK non-zero -> should patch
            (14, 1, 0x00000040),            # Kalimdor non-zero -> should patch
            (15, 1, 0x00000000),            # Kalimdor zero-flag sentinel -> must stay 0
            (3430, 530, 0x00000040),        # Eversong (BC starter) -> should patch
            (3483, 530, 0x00004440),        # Hellfire (already flyable) -> unchanged
            (3537, 571, 0x00000040),        # Northrend (not targeted) -> must stay untouched
        ])

        patched, stats = paf.patch_areatable_bytes(raw)
        self.assertEqual(len(patched), len(raw))
        self.assertEqual(stats.total_records, 6)
        self.assertEqual(stats.total_patched, 3)
        self.assertEqual(stats.continent_patched[0], 1)
        self.assertEqual(stats.continent_patched[1], 1)
        self.assertEqual(stats.continent_patched[530], 1)
        self.assertEqual(stats.continent_already_flyable[530], 1)

        # Verify individual flags in output
        def get_flags(row_idx: int) -> int:
            offset = 20 + row_idx * (36 * 4) + 4 * 4
            return struct.unpack_from("<I", patched, offset)[0]

        self.assertEqual(get_flags(0), 0x00000040 | paf.FLYING_FLAGS_MASK)
        self.assertEqual(get_flags(1), 0x00000040 | paf.FLYING_FLAGS_MASK)
        self.assertEqual(get_flags(2), 0x00000000)  # zero-flag preserved
        self.assertEqual(get_flags(3), 0x00000040 | paf.FLYING_FLAGS_MASK)
        self.assertEqual(get_flags(4), 0x00004440)  # already flyable preserved
        self.assertEqual(get_flags(5), 0x00000040)  # Northrend untouched

        # Verify idempotency
        patched2, stats2 = paf.patch_areatable_bytes(patched)
        self.assertEqual(patched2, patched)
        self.assertEqual(stats2.total_patched, 0)

    def test_cli_roundtrip_and_dry_run(self) -> None:
        raw = make_synthetic_areatable([(12, 0, 0x40), (14, 1, 0x40)])
        with tempfile.TemporaryDirectory() as tmp:
            in_path = pathlib.Path(tmp) / "AreaTable.dbc"
            out_path = pathlib.Path(tmp) / "out" / "AreaTable.dbc"
            in_path.write_bytes(raw)

            rc_dry = paf.main(["--input", str(in_path), "--dry-run"])
            self.assertEqual(rc_dry, 0)
            self.assertFalse(out_path.exists())

            rc = paf.main(["--input", str(in_path), "--output", str(out_path)])
            self.assertEqual(rc, 0)
            self.assertTrue(out_path.is_file())
            self.assertEqual(len(out_path.read_bytes()), len(raw))

    def test_rejects_invalid_magic(self) -> None:
        with self.assertRaises(ValueError):
            paf.patch_areatable_bytes(b"NOPE" + b"\x00" * 32)


class TestClientUiAndExtensionsInstaller(unittest.TestCase):
    def test_component_catalog_has_expected_entries(self) -> None:
        self.assertEqual(set(icue.COMPONENTS.keys()), {"dragonui", "awesome_wotlk", "wotlk_extensions"})
        self.assertEqual(icue.COMPONENTS["dragonui"].addon_folders, ("DragonUI", "DragonUI_Options"))

    def test_addon_zip_extract_backup_and_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            wow_dir = tmp_path / "WoW"
            wow_dir.mkdir()
            (wow_dir / "Wow.exe").write_bytes(b"FAKE_WOW_EXE")

            # Build a fake DragonUI release zip with a top-level wrapper folder
            zip_path = tmp_path / "DragonUI-3.0.zip"
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("DragonUI-3.0/DragonUI/DragonUI.toc", "## Interface: 30300\n")
                zf.writestr("DragonUI-3.0/DragonUI_Options/DragonUI_Options.toc", "## Interface: 30300\n")

            installed = icue.extract_addon_zip(
                zip_path, wow_dir / "Interface" / "AddOns", ("DragonUI", "DragonUI_Options")
            )
            self.assertEqual(len(installed), 2)
            self.assertTrue((wow_dir / "Interface" / "AddOns" / "DragonUI" / "DragonUI.toc").is_file())
            self.assertTrue((wow_dir / "Interface" / "AddOns" / "DragonUI_Options" / "DragonUI_Options.toc").is_file())

            bak = icue.backup_wow_exe(wow_dir, wow_dir / "_familyguild_backups")
            self.assertIsNotNone(bak)
            self.assertTrue(bak.is_file())
            self.assertEqual(bak.read_bytes(), b"FAKE_WOW_EXE")

            # Uninstall cleanly removes DragonUI folders
            icue.uninstall_components(wow_dir, [icue.COMPONENTS["dragonui"]], dry_run=False)
            self.assertFalse((wow_dir / "Interface" / "AddOns" / "DragonUI").exists())
            self.assertFalse((wow_dir / "Interface" / "AddOns" / "DragonUI_Options").exists())


class TestRepoConfigsAndBuildPins(unittest.TestCase):
    def test_module_confs_exist_and_have_worldserver_header(self) -> None:
        expected = [
            "fly-anywhere.conf",
            "mod_aoe_loot.conf",
            "mod_learnspells.conf",
            "mod_account_mount.conf",
            "mod_guildhouse.conf",
        ]
        for fname in expected:
            path = REPO_ROOT / "config" / "modules" / fname
            self.assertTrue(path.is_file(), f"Missing {path}")
            self.assertIn("[worldserver]", path.read_text(encoding="utf-8"))

    def test_build_script_pins_new_modules(self) -> None:
        script = (REPO_ROOT / "build" / "build-familyguild-phase3.sh").read_text(encoding="utf-8")
        for mod in ("mod-fly-anywhere", "mod-aoe-loot", "mod-guildhouse", "mod-learn-spells", "mod-account-mounts"):
            self.assertIn(f"[{mod}]=", script)
            self.assertIn(mod, script.split("MOD_ORDER=(")[1].split(")")[0])


if __name__ == "__main__":
    unittest.main()
