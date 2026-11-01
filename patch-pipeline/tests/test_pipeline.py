"""Runs the pipeline on a synthetic 234-field Spell.dbc (no Blizzard data)."""
import os, shutil, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import build_patch as bp
from wdbc import DBC

def synthetic(path, ids=(133, 116)):
    d = DBC(bp.SPELL_FIELDS, [], b"\0")
    for i in ids:
        r = [0] * bp.SPELL_FIELDS; r[0] = i
        r[bp.F_NAME] = d.add_string("Fireball" if i == 133 else "Frostbolt")
        r[bp.F_BASEPTS] = 13; r[bp.F_DIESIDES] = 9; r[71] = 2  # SCHOOL_DAMAGE
        r[72], r[87], r[96], r[99], r[75] = 6, 6, 3, 2000, 1  # burn aura in eff1
        r[47] = bp.to_field(47, 24.0); r[133] = 185; r[225] = 4; r[208] = 3
        d.records.append(r)
    d.save(path)

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.src = os.path.join(self.tmp, "Spell.dbc")
        synthetic(self.src); self.sql = os.path.join(self.tmp, "flare.sql")
    def tearDown(self): shutil.rmtree(self.tmp)

    def run_build(self, *extra):
        bp.main(["--spell-dbc", self.src, "--out", os.path.join(self.tmp, "b"), "--sql-out", self.sql, *extra])

    def test_flare_added_and_source_untouched(self):
        before = open(self.src, "rb").read()
        self.run_build("--no-mpq")
        self.assertEqual(before, open(self.src, "rb").read())
        d = DBC.load(os.path.join(self.tmp, "b", "stage", "DBFilesClient", "Spell.dbc"))
        f, fb = d.find(90001), d.find(133)
        self.assertEqual(d.get_string(f[bp.F_NAME]), "Flare")
        self.assertEqual((f[bp.F_BASEPTS], f[bp.F_DIESIDES]), (19, 9))
        self.assertEqual(f[71], fb[71])  # effect cloned from Fireball
        self.assertEqual(fb[bp.F_BASEPTS], 13)
        sql = open(self.sql).read()
        self.assertIn("'Flare'", sql); self.assertEqual(sql.count("INSERT INTO `spell_dbc`"), 3)
        import re
        for ins in [l for l in sql.splitlines() if l.startswith("INSERT INTO `spell_dbc`")]:
            self.assertEqual(re.sub(r"'(?:[^']|'')*'", "S", ins).count(",") + 1, bp.SPELL_FIELDS)
            self.assertIn(", 24.0, ", ins) if "(90003," not in ins else None  # floats rendered as floats

    def test_overlord_fireball(self):
        self.run_build("--no-mpq")
        d = DBC.load(os.path.join(self.tmp, "b", "stage", "DBFilesClient", "Spell.dbc"))
        f, x = d.find(90002), d.find(90003)
        self.assertEqual(d.get_string(f[bp.F_NAME]), "Fireball")
        self.assertEqual((f[71], f[86]), (2, 6))                    # direct hit
        self.assertEqual((f[72], f[87], f[96], f[99], f[80 + 1]), (0, 0, 0, 0, 0))  # eff1 cleared
        self.assertNotIn("$o2", d.get_string(f[bp.F_DESC])); self.assertEqual(f[bp.F_TIP], 0)
        self.assertEqual((f[73], f[88], f[118]), (64, 6, 90003))    # trigger explosion
        self.assertEqual((f[131], f[133], f[225], f[208]), (4921, 185, 4, 3))
        self.assertEqual((x[71], x[86], x[89], x[92]), (2, 53, 16, 13))  # AoE damage
        self.assertEqual((x[72], x[87], x[90], x[93], x[96], x[99]), (6, 53, 16, 13, 3, 2000))  # AoE burn
        self.assertEqual((x[73], x[28], x[47], x[209], x[211]), (0, 1, 0, 0, 0))
        sql = open(self.sql).read()
        self.assertIn("VALUES (90002, 0.123, 0.0", sql); self.assertIn("VALUES (90003, 0.123, 0.0", sql)

    def test_rejects_missing_trigger(self):
        import yaml
        spec = os.path.join(self.tmp, "s.yaml")
        yaml.safe_dump({"spells": [{"id": 90010, "clone_from": 133,
                        "effects": [{"index": 2, "effect": 64, "trigger_spell": 99999}]}]}, open(spec, "w"))
        with self.assertRaises(SystemExit): self.run_build("--no-mpq", "--spec", spec)

    def test_rejects_used_id(self):
        synthetic(self.src, ids=(133, 90002))
        with self.assertRaises(SystemExit): self.run_build("--no-mpq")

    @unittest.skipUnless(os.path.exists(bp.os.path.join(bp.HERE, "tools", "mpqcli")) or shutil.which("mpqcli"), "mpqcli missing")
    def test_mpq_contains_spell_dbc(self):
        self.run_build()
        mpq = os.path.join(self.tmp, "b", "Patch-A.MPQ")
        cli = shutil.which("mpqcli") or os.path.join(bp.HERE, "tools", "mpqcli")
        out = subprocess.run([cli, "list", mpq], capture_output=True, text=True, check=True).stdout
        self.assertIn("DBFilesClient\\Spell.dbc", out.replace("/", "\\"))

if __name__ == "__main__": unittest.main()
