"""Runs the pipeline on a synthetic 234-field Spell.dbc (no Blizzard data)."""
import os, shutil, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import build_patch as bp
from wdbc import DBC

def synthetic(path, ids=(133, 116, 403, 421, 11426, 30455, 42926, 44425, 47860, 48127, 48135, 48465, 48171,
             1126, 1459, 1706, 1953, 2050, 339, 8122, 10308, 12042, 42917, 42945, 45524,
             47811, 47847, 48063, 48076, 51490, 66068,
             # D&D 3.5e Playable Spellbook clone sources (custom/dnd35_spells.yaml)
             2094, 2983, 5277, 6940, 8042, 10060, 10308, 12323, 12826, 25898, 30482, 31884, 33206,
             42873, 42897, 42914, 42931, 42950, 44572, 45438, 47436, 47788, 47809, 48072, 48078,
             48158, 48168, 48467, 48468, 48470, 48707, 48819, 48827, 48932, 49222, 49233, 50511,
             53227, 61295, 42842, 47864, 49271,
             # Tier 1 cantrip clone sources (90385-90392)
             5176, 19740, 17, 2855)):
    d = DBC(bp.SPELL_FIELDS, [], b"\0")
    for i in ids:
        r = [0] * bp.SPELL_FIELDS; r[0] = i
        r[bp.F_NAME] = d.add_string("Fireball" if i == 133 else "Frostbolt")
        r[bp.F_BASEPTS] = 13; r[bp.F_DIESIDES] = 9; r[71] = 2  # SCHOOL_DAMAGE
        r[72], r[87], r[96], r[99], r[75] = 6, 6, 3, 2000, 1  # burn aura in eff1
        r[47] = bp.to_field(47, 24.0); r[133] = 185; r[225] = 4; r[208] = 3
        d.records.append(r)
    d.save(path)

def synthetic_kind(kind, path, rows):
    """rows: {id: {field: value}} ; string fields get plain strings."""
    k = bp.DBC_KINDS[kind]
    d = DBC(k["fields"], [], b"\0")
    strf = set(k["text"].values()) | set(k["loc"].values())
    for rid, vals in rows.items():
        r = [0] * k["fields"]; r[0] = rid
        for f, v in vals.items():
            r[f] = d.add_string(v) if f in strf else v
        for f in k["loc"].values():
            r[f + 16] = 0xFF
        d.records.append(r)
    d.save(path)

def write(path, text):
    with open(path, "w") as fh:
        fh.write(text)

MPQCLI = shutil.which("mpqcli") or os.path.join(bp.HERE, "tools", "mpqcli")

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.src = os.path.join(self.tmp, "Spell.dbc")
        synthetic(self.src); self.sql = os.path.join(self.tmp, "flare.sql")
        self.empty = os.path.join(self.tmp, "empty")
        os.makedirs(self.empty)
    def tearDown(self): shutil.rmtree(self.tmp)

    def run_build(self, *extra):
        # point optional specs at missing files unless the test supplies them
        args = []
        for kind in bp.DBC_KINDS:
            if f"--{kind}-spec" not in extra:
                args += [f"--{kind}-spec", os.path.join(self.tmp, f"none-{kind}.yaml")]
        if "--extra-dir" not in extra:
            args += ["--extra-dir", self.empty]
        if "--items-sql-out" not in extra:
            args += ["--items-sql-out", os.path.join(self.tmp, "items.sql")]
        bp.main(["--spell-dbc", self.src, "--out", os.path.join(self.tmp, "b"), "--sql-out", self.sql, *args, *extra])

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
        self.assertIn("'Flare'", sql); self.assertEqual(sql.count("INSERT INTO `spell_dbc`"), 43)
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

    def test_overlord_spell_pack(self):
        self.run_build("--no-mpq")
        d = DBC.load(os.path.join(self.tmp, "b", "stage", "DBFilesClient", "Spell.dbc"))
        expected = {
            90010: ("Magic Arrow", "Tier 1", 64),
            90011: ("Acid Arrow", "Tier 2", 8),
            90012: ("Lightning", "Tier 3", 8),
            90013: ("Crystal Lance", "Tier 4", 16),
            90014: ("Dragon Lightning", "Tier 5", 8),
            90015: ("Wall of Force", "Tier 6", 64),
            90016: ("Vermilion Nova", "Tier 7", 4),
            90017: ("Astral Smite", "Tier 8", 2),
            90018: ("Energy Drain", "Tier 8", 32),
            90019: ("Grasp Heart", "Tier 9", 32),
            90020: ("Reality Slash", "Tier 10", 64),
            90021: ("Fallen Down", "Super-Tier", 2),
        }
        for sid, (name, rank, school) in expected.items():
            row = d.find(sid)
            self.assertIsNotNone(row, f"missing spell {sid}")
            self.assertEqual(d.get_string(row[bp.F_NAME]), name)
            self.assertEqual(d.get_string(row[bp.F_RANK]), rank)
            self.assertEqual(row[225], school)
            self.assertEqual(row[1], 0)  # category cleared
        gh = d.find(90019)
        self.assertEqual((gh[72], gh[96], gh[87]), (6, 12, 6))  # Grasp Heart stun aura
        fd = d.find(90021)
        self.assertEqual(fd[29], 180000)  # Fallen Down 3-min cooldown
        sql = open(self.sql).read()
        self.assertEqual(sql.count("INSERT INTO `spell_bonus_data`"), 32)

    def test_overlord_spell_pack2(self):
        self.run_build("--no-mpq")
        d = DBC.load(os.path.join(self.tmp, "b", "stage", "DBFilesClient", "Spell.dbc"))
        expected = {
            90030: ("Lesser Shield", "Tier 1"), 90031: ("Lesser Healing", "Tier 1"),
            90032: ("Greater Resistance", "Tier 2"), 90033: ("Arcane Sight", "Tier 2"),
            90034: ("Fly", "Tier 3"), 90035: ("Slow", "Tier 3"),
            90036: ("Hold Person", "Tier 4"), 90037: ("Greater Magic Seal", "Tier 4"),
            90038: ("Teleportation", "Tier 5"), 90039: ("Greater Heal", "Tier 5"),
            90040: ("Wall of Skeleton", "Tier 6"), 90041: ("Call Greater Thunder", "Tier 6"),
            90042: ("Greater Teleportation", "Tier 7"), 90043: ("Hell Flame", "Tier 7"),
            90044: ("Greater Lethal", "Tier 8"), 90045: ("Cry of the Banshee", "Tier 8"),
            90046: ("Body of Effulgent Beryl", "Tier 8"),
            90047: ("Nuclear Blast", "Tier 9"), 90048: ("Black Hole", "Tier 9"),
            90049: ("Implosion", "Tier 10"), 90050: ("True Death", "Tier 10"),
            90051: ("Temporal Stasis", "Tier 10"), 90052: ("Maximize Magic", "Tier 10"),
            90053: ("Meteor Fall", "Tier 10"),
            90054: ("Creation", "Super-Tier"), 90055: ("Tribute of the Abyss", "Super-Tier"),
            90056: ("Wish of the Stars", "Super-Tier"),
            90057: ("Raise Dead", "Tier 5"),
        }
        self.assertEqual(len(expected), 28)
        for sid, (name, rank) in expected.items():
            self.assertTrue(90030 <= sid <= 90065, f"{sid} outside Pack 2 range")
            row = d.find(sid)
            self.assertIsNotNone(row, f"missing spell {sid}")
            self.assertEqual(d.get_string(row[bp.F_NAME]), name)
            self.assertEqual(d.get_string(row[bp.F_RANK]), rank)
            self.assertEqual(row[1], 0)  # category cleared
        # Pack 1 untouched
        for sid in range(90010, 90022):
            self.assertIsNotNone(d.find(sid), f"Pack 1 spell {sid} missing")
        fly = d.find(90034)
        self.assertEqual((fly[72], fly[96]), (6, 31))      # Fly: +speed aura
        td = d.find(90050)
        self.assertEqual((td[72], td[96]), (6, 118))       # True Death: healing-received debuff
        wish = d.find(90056)
        self.assertEqual(d.find(90055)[29], 180000)        # Tribute of the Abyss 3-min cooldown
        sql = open(self.sql).read()
        for sid in expected:
            self.assertIn(f"INSERT INTO {chr(96)}spell_dbc{chr(96)} VALUES ({sid},", sql)
        rd = d.find(90057)
        self.assertEqual(rd[208], 0)                   # Raise Dead: spell family cleared

    def test_rejects_missing_trigger(self):
        import yaml
        spec = os.path.join(self.tmp, "s.yaml")
        yaml.safe_dump({"spells": [{"id": 90010, "clone_from": 133,
                        "effects": [{"index": 2, "effect": 64, "trigger_spell": 99999}]}]}, open(spec, "w"))
        with self.assertRaises(SystemExit): self.run_build("--no-mpq", "--spec", spec)

    def test_rejects_used_id(self):
        synthetic(self.src, ids=(133, 90002))
        with self.assertRaises(SystemExit): self.run_build("--no-mpq")

    def test_custom_item_race_class_and_extra_files(self):
        item = os.path.join(self.tmp, "Item.dbc")
        synthetic_kind("items", item, {25: {1: 2, 2: 7, 5: 1542, 6: 21}})
        races = os.path.join(self.tmp, "ChrRaces.dbc")
        synthetic_kind("races", races, {1: {6: "Hu", 11: "Human", 14: "Human", 13: 0}})
        classes = os.path.join(self.tmp, "ChrClasses.dbc")
        synthetic_kind("classes", classes, {8: {4: "Mage", 55: "MAGE", 57: 3}})
        ispec, rspec, cspec = (os.path.join(self.tmp, n) for n in ("i.yaml", "r.yaml", "c.yaml"))
        write(ispec, "items:\n  - id: 900301\n    clone_from: 25\n    display_id: 99\n"
                     "    server: {name: \"Lampwright's Blade\", Quality: 2}\n")
        write(rspec, "races:\n  - id: 22\n    clone_from: 1\n    name: Lampwright\n")
        write(cspec, "classes:\n  - id: 12\n    clone_from: 8\n    name: Runecaller\n    filename: RUNECALLER\n")
        extra = os.path.join(self.tmp, "files", "Interface", "Icons")
        os.makedirs(extra); write(os.path.join(extra, "fg.blp"), "x")
        isql = os.path.join(self.tmp, "items.sql")
        self.run_build("--no-mpq", "--item-dbc", item, "--race-dbc", races, "--class-dbc", classes,
                       "--items-spec", ispec, "--races-spec", rspec, "--classes-spec", cspec,
                       "--extra-dir", os.path.join(self.tmp, "files"), "--items-sql-out", isql)
        st = os.path.join(self.tmp, "b", "stage")
        d = DBC.load(os.path.join(st, "DBFilesClient", "Item.dbc"))
        self.assertEqual(d.find(900301)[1:], [2, 7, 0, 0, 99, 21, 0])
        d = DBC.load(os.path.join(st, "DBFilesClient", "ChrRaces.dbc"))
        r = d.find(22)
        self.assertEqual((d.get_string(r[14]), d.get_string(r[11])), ("Lampwright", "Human"))
        d = DBC.load(os.path.join(st, "DBFilesClient", "ChrClasses.dbc"))
        c = d.find(12)
        self.assertEqual((d.get_string(c[4]), d.get_string(c[55]), c[57]), ("Runecaller", "RUNECALLER", 3))
        self.assertTrue(os.path.exists(os.path.join(st, "Interface", "Icons", "fg.blp")))
        sql = open(isql).read()
        self.assertIn("WHERE `entry` = 25", sql)
        self.assertIn("`entry` = 900301, `name` = 'Lampwright''s Blade', `Quality` = 2", sql)

    def test_rejects_used_race_id_and_unknown_key(self):
        races = os.path.join(self.tmp, "ChrRaces.dbc")
        synthetic_kind("races", races, {1: {14: "Human"}, 12: {14: "Fel Orc"}})
        spec = os.path.join(self.tmp, "r.yaml")
        write(spec, "races:\n  - id: 12\n    clone_from: 1\n")
        with self.assertRaises(SystemExit):
            self.run_build("--no-mpq", "--race-dbc", races, "--races-spec", spec)
        write(spec, "races:\n  - id: 22\n    clone_from: 1\n    colour: red\n")
        with self.assertRaises(SystemExit):
            self.run_build("--no-mpq", "--race-dbc", races, "--races-spec", spec)

    def test_extra_file_cannot_overwrite_generated(self):
        files = os.path.join(self.tmp, "files", "DBFilesClient")
        os.makedirs(files); write(os.path.join(files, "Spell.dbc"), "x")
        with self.assertRaises(SystemExit):
            self.run_build("--no-mpq", "--extra-dir", os.path.join(self.tmp, "files"))

    @unittest.skipUnless(os.path.exists(MPQCLI), "mpqcli missing")
    def test_dnd35_spellbook_pack_merged_into_separate_sql(self):
        # custom/dnd35_spells.yaml (90300-90399) is merged into Spell.dbc automatically, but its
        # server SQL goes to 33_dnd35_spells.sql so 30_custom_spells.sql stays unchanged.
        self.run_build("--no-mpq")
        d = DBC.load(os.path.join(self.tmp, "b", "stage", "DBFilesClient", "Spell.dbc"))
        import yaml
        pack = yaml.safe_load(open(os.path.join(bp.HERE, "custom", "dnd35_spells.yaml")))["spells"]
        ids = [int(s["id"]) for s in pack]
        self.assertEqual(len(ids), 63)  # 55 spells + 8 Tier 1 cantrips
        self.assertEqual(len(ids), len(set(ids)))
        base = yaml.safe_load(open(os.path.join(bp.HERE, "custom", "spells.yaml")))["spells"]
        base_ids = {int(s["id"]) for s in base}
        base_names = {str(s["name"]).lower() for s in base}
        sql_dir = os.path.dirname(self.sql)
        pack_sql = open(os.path.join(sql_dir, "33_dnd35_spells.sql")).read()
        main_sql = open(self.sql).read()
        for s in pack:
            sid = int(s["id"])
            self.assertTrue(90300 <= sid <= 90399, f"{sid} outside D&D 3.5e range")
            self.assertNotIn(sid, base_ids)
            self.assertNotIn(str(s["name"]).lower(), base_names, f"{s['name']} duplicates an existing custom spell")
            row = d.find(sid)
            self.assertIsNotNone(row, f"missing D&D 3.5e spell {sid}")
            self.assertEqual(d.get_string(row[bp.F_NAME]), s["name"])
            self.assertEqual(row[208], 0)  # spell family cleared
            self.assertIn(f"INSERT INTO `spell_dbc` VALUES ({sid},", pack_sql)
            self.assertNotIn(f"VALUES ({sid},", main_sql)
        # traditions are tagged in the description
        for sid, trad in ((90300, "Arcane"), (90340, "Divine"), (90371, "Nature")):
            self.assertIn(trad, d.get_string(d.find(sid)[bp.F_DESC]))
        # existing Overlord spells still present
        for sid in list(range(90010, 90022)) + [90057]:
            self.assertIsNotNone(d.find(sid), f"Overlord spell {sid} missing")

    def test_mpq_contains_spell_dbc(self):
        self.run_build()
        mpq = os.path.join(self.tmp, "b", "Patch-A.MPQ")
        out = subprocess.run([MPQCLI, "list", mpq], capture_output=True, text=True, check=True).stdout
        self.assertIn("DBFilesClient\\Spell.dbc", out.replace("/", "\\"))

if __name__ == "__main__": unittest.main()
