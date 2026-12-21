"""Unit tests for Phase 3 custom race (Duskborn) & classes (Runecaster, Bard) pipeline.

Uses synthetic WotLK 3.3.5a WDBC files (zero Blizzard data) to verify:
  1. wdbc_ext.py reads/writes uint32, uint8 (CharBaseInfo), and mixed (CharStartOutfit) DBCs.
  2. build_race_class_patch.py patches all 7 DBCs cleanly (11 races x 12 classes = 132 combos,
     264 outfits, 39 custom spells incl. 33 Bard spells 90120..90152) and emits spell_dbc SQL.
  3. generate_sql.py emits valid modern (Overlord 1..100 exponential curve) + legacy SQL
     and rollback SQL with Mulgore start coords.
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from wdbc_ext import DBC, DBC_FORMATS
import build_race_class_patch as builder
import generate_sql as sqlgen


def make_synthetic_dbcs(dbc_dir):
    os.makedirs(dbc_dir, exist_ok=True)

    # 1. ChrRaces.dbc (69 uint32 fields)
    r = DBC("<69I", 69, [])
    for rid, name, prefix, fstr, m_id, f_id, fac, ally in [
        (1,  "Human",    "Hu", "Human",    49,    50,    1,    0),
        (3,  "Dwarf",    "Dw", "Dwarf",    53,    54,    3,    0),
        (4,  "Night Elf","Ni", "NightElf", 55,    56,    4,    0),
        (5,  "Undead",   "Sc", "Scourge",  57,    58,    5,    1),
        (10, "Blood Elf","Be", "BloodElf", 15476, 15475, 1610, 1),
        (11, "Draenei",  "Dr", "Draenei",  16125, 16126, 1629, 0),
        (12, "Fel Orc",  "Or", "Orc",      51,    52,    2,    1),
    ]:
        row = [0] * 69
        row[0] = rid
        row[1] = 1 if rid == 12 else 0
        row[2] = fac
        row[4] = m_id
        row[5] = f_id
        row[6] = r.add_string(prefix)
        row[7] = 1 if ally else 7
        row[11] = r.add_string(fstr)
        row[13] = ally
        row[14] = r.add_string(name)
        r.records.append(row)
    r.save(os.path.join(dbc_dir, "ChrRaces.dbc"))

    # 2. ChrClasses.dbc (60 uint32 fields)
    c = DBC("<60I", 60, [])
    for cid, name, fname, ptype, fam in [
        (1, "Warrior", "WARRIOR", 1, 4),
        (4, "Rogue",   "ROGUE",   3, 8),
        (7, "Shaman",  "SHAMAN",  0, 11),
        (8, "Mage",    "MAGE",    0, 3),
        (9, "Warlock", "WARLOCK", 0, 5),
    ]:
        row = [0] * 60
        row[0] = cid
        row[2] = ptype
        row[4] = c.add_string(name)
        row[55] = c.add_string(fname)
        row[56] = fam
        c.records.append(row)
    c.save(os.path.join(dbc_dir, "ChrClasses.dbc"))

    # 3. CharBaseInfo.dbc (<2B)
    cbi = DBC("<2B", 2, [[1, 8], [10, 8], [10, 9]])
    cbi.save(os.path.join(dbc_dir, "CharBaseInfo.dbc"))

    # 4. CharStartOutfit.dbc (<I4B72i)
    cso = DBC("<I4B72i", 77, [])
    oid = 1
    for rid in (1, 5, 7, 10, 11):
        for cid in (1, 4, 5, 7, 8, 9):
            for g in (0, 1):
                row = [oid, rid, cid, g, 0] + [-1] * 72
                row[5] = 35   # Bent Staff
                row[6] = 56   # Apprentice's Robe
                cso.records.append(row)
                oid += 1
    cso.save(os.path.join(dbc_dir, "CharStartOutfit.dbc"))

    # 5. CharSections.dbc (<10I) — includes an existing NPC Fel Orc (race 12) row
    # just like real WotLK 3.3.5a, which must be replaced by Blood Elf clones.
    cs = DBC("<10I", 10, [])
    cs.records.append([100, 10, 0, 0, cs.add_string("Skin1"), 0, 0, 1, 0, 0])
    cs.records.append([101, 10, 1, 0, cs.add_string("Skin2"), 0, 0, 1, 0, 0])
    cs.records.append([102, 1,  0, 0, cs.add_string("HuSkin1"), 0, 0, 1, 0, 0])
    cs.records.append([103, 3,  0, 0, cs.add_string("DwSkin1"), 0, 0, 8, 0, 0])
    cs.records.append([104, 4,  0, 0, cs.add_string("NeSkin1"), 0, 0, 4, 0, 0])
    cs.records.append([105, 11, 0, 0, cs.add_string("DrSkin1"), 0, 0, 1, 0, 0])
    cs.records.append([200, 12, 0, 0, cs.add_string("FelOrcOld"), 0, 0, 1, 0, 0])
    cs.save(os.path.join(dbc_dir, "CharSections.dbc"))

    # 6. SkillRaceClassInfo.dbc (<8I)
    srci = DBC("<8I", 8, [])
    srci.records.append([1, 415, 0, 1 << 7, 0, 0, 0, 0])   # Cloth (Mage bit)
    srci.records.append([2, 414, 0, 1 << 3, 0, 0, 0, 0])   # Leather (Rogue bit)
    srci.records.append([6, 413, 0, 1 << 0, 0, 0, 0, 0])   # Mail (Warrior bit)
    srci.records.append([3, 136, 0, 1 << 7, 0, 0, 0, 0])   # Staves (Mage bit)
    srci.records.append([4, 109, 1 << 9, 0, 0, 0, 0, 0])   # Orcish (Blood Elf bit)
    srci.records.append([5, 98,  1 << 0, 0, 0, 0, 0, 0])   # Common (Human bit)
    srci.save(os.path.join(dbc_dir, "SkillRaceClassInfo.dbc"))

    # 7. Spell.dbc (<234I) — all clone_from IDs referenced in config/spells.yaml
    sp = DBC("<234I", 234, [])
    for sid, name in [
        (66, "Stock_66"),
        (78, "Stock_78"),
        (100, "Stock_100"),
        (130, "Stock_130"),
        (133, "Stock_133"),
        (168, "Stock_168"),
        (469, "Stock_469"),
        (498, "Stock_498"),
        (585, "Stock_585"),
        (589, "Stock_589"),
        (596, "Stock_596"),
        (686, "Stock_686"),
        (689, "Stock_689"),
        (702, "Stock_702"),
        (845, "Stock_845"),
        (853, "Stock_853"),
        (871, "Stock_871"),
        (988, "Stock_988"),
        (1044, "Stock_1044"),
        (1064, "Stock_1064"),
        (1449, "Stock_1449"),
        (1680, "Stock_1680"),
        (1715, "Stock_1715"),
        (1719, "Stock_1719"),
        (1752, "Stock_1752"),
        (1766, "Stock_1766"),
        (1856, "Stock_1856"),
        (1953, "Stock_1953"),
        (2006, "Stock_2006"),
        (2050, "Stock_2050"),
        (2061, "Stock_2061"),
        (2094, "Stock_2094"),
        (2136, "Stock_2136"),
        (2687, "Stock_2687"),
        (2944, "Stock_2944"),
        (2983, "Stock_2983"),
        (4987, "Stock_4987"),
        (5138, "Stock_5138"),
        (5176, "Stock_5176"),
        (5246, "Stock_5246"),
        (5277, "Stock_5277"),
        (5308, "Stock_5308"),
        (5484, "Stock_5484"),
        (5782, "Stock_5782"),
        (6673, "Stock_6673"),
        (6789, "Stock_6789"),
        (7386, "Stock_7386"),
        (8012, "Stock_8012"),
        (8092, "Stock_8092"),
        (8122, "Stock_8122"),
        (10060, "Stock_10060"),
        (10308, "Stock_10308"),
        (11305, "Stock_11305"),
        (12292, "Stock_12292"),
        (12294, "Stock_12294"),
        (12975, "Stock_12975"),
        (13750, "Stock_13750"),
        (13877, "Stock_13877"),
        (15487, "Stock_15487"),
        (18223, "Stock_18223"),
        (18499, "Stock_18499"),
        (20066, "Stock_20066"),
        (20217, "Stock_20217"),
        (20252, "Stock_20252"),
        (20549, "Stock_20549"),
        (20579, "Stock_20579"),
        (23881, "Stock_23881"),
        (26669, "Stock_26669"),
        (28730, "Stock_28730"),
        (29166, "Stock_29166"),
        (30283, "Stock_30283"),
        (31224, "Stock_31224"),
        (31589, "Stock_31589"),
        (31661, "Stock_31661"),
        (32182, "Stock_32182"),
        (35395, "Stock_35395"),
        (36554, "Stock_36554"),
        (42650, "Stock_42650"),
        (43002, "Stock_43002"),
        (43039, "Stock_43039"),
        (43265, "Stock_43265"),
        (44781, "Stock_44781"),
        (46584, "Stock_46584"),
        (46924, "Stock_46924"),
        (46968, "Stock_46968"),
        (47465, "Stock_47465"),
        (47475, "Stock_47475"),
        (47827, "Stock_47827"),
        (47836, "Stock_47836"),
        (47847, "Stock_47847"),
        (47864, "Stock_47864"),
        (47889, "Stock_47889"),
        (47891, "Stock_47891"),
        (48045, "Stock_48045"),
        (48066, "Stock_48066"),
        (48072, "Stock_48072"),
        (48161, "Stock_48161"),
        (48171, "Stock_48171"),
        (48469, "Stock_48469"),
        (48801, "Stock_48801"),
        (48932, "Stock_48932"),
        (49039, "Stock_49039"),
        (51690, "Stock_51690"),
        (51723, "Stock_51723"),
        (53308, "Stock_53308"),
        (55694, "Stock_55694"),
        (59172, "Stock_59172"),
        (822, "Stock_822"),
        (5697, "Stock_5697"),
        (7744, "Stock_7744"),
        (20550, "Stock_20550"),
        (20555, "Stock_20555"),
        (20557, "Stock_20557"),
        (20572, "Stock_20572"),
        (20573, "Stock_20573"),
        (20582, "Stock_20582"),
        (20589, "Stock_20589"),
        (20591, "Stock_20591"),
        (20594, "Stock_20594"),
        (20596, "Stock_20596"),
        (26297, "Stock_26297"),
        (58984, "Stock_58984"),
    ]:
        row = [0] * 234
        row[0] = sid
        row[12] = 0x80000000 if sid == 2050 else 0  # unsigned ShapeshiftMask regression
        row[47] = 0x41C00000 if sid == 133 else 0   # float 24.0f Speed regression
        row[41] = 3 if sid in (11305, 26669) else 0  # Energy -> overridden to Mana (0)
        row[52] = 17056 if sid in (130, 43002) else 0  # Reagent -> cleared by clear_reagents
        row[68] = 2 if sid in (1752, 871) else 0xFFFFFFFF
        row[226] = 341 if sid in (46584, 42650, 49039, 43265) else 0
        if sid in (100, 871, 2061): row[12] = 65536
        row[136] = sp.add_string(name)
        sp.records.append(row)
    sp.save(os.path.join(dbc_dir, "Spell.dbc"))


class TestPhase3Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fg_phase3_test_")
        self.dbc_in = os.path.join(self.tmp, "dbc_in")
        self.out_dir = os.path.join(self.tmp, "out")
        self.sql_out = os.path.join(self.tmp, "sql_out")
        make_synthetic_dbcs(self.dbc_in)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_build_all_dbcs_and_spell_sql(self):
        spell_sql = os.path.join(self.out_dir, "04_spell_dbc_phase3.sql")
        builder.main([
            "--dbc-dir", self.dbc_in,
            "--out", self.out_dir,
            "--sql-out", spell_sql,
            "--no-mpq",
        ])

        stage = os.path.join(self.out_dir, "stage", "DBFilesClient")
        # Verify ChrRaces.dbc has Duskborn (ID 12, flags=0 playable)
        races = DBC.load(os.path.join(stage, "ChrRaces.dbc"), fmt="<69I")
        dusk = races.find(12)
        self.assertIsNotNone(dusk)
        self.assertEqual(dusk[1], 0)
        self.assertEqual(races.get_string(dusk[14]), "Duskborn")

        # Verify ChrClasses.dbc has Runecaster (ID 10) & Bard (ID 12), both Mana=0
        classes = DBC.load(os.path.join(stage, "ChrClasses.dbc"), fmt="<60I")
        rc = classes.find(10)
        self.assertIsNotNone(rc)
        self.assertEqual(rc[2], 0)
        self.assertEqual(classes.get_string(rc[4]), "Runecaster")
        self.assertEqual(classes.get_string(rc[55]), "RUNECASTER")

        bard = classes.find(12)
        self.assertIsNotNone(bard)
        self.assertEqual(bard[2], 0)
        self.assertEqual(classes.get_string(bard[4]), "Bard")
        self.assertEqual(classes.get_string(bard[55]), "BARD")

        monk = classes.find(13)
        self.assertIsNotNone(monk)
        self.assertEqual(monk[2], 3)  # Energy
        self.assertEqual(classes.get_string(monk[55]), "MONK")

        necro = classes.find(14)
        self.assertIsNotNone(necro)
        self.assertEqual(necro[2], 0)  # Mana
        self.assertEqual(classes.get_string(necro[55]), "NECROMANCER")

        barb = classes.find(15)
        self.assertIsNotNone(barb)
        self.assertEqual(barb[2], 1)  # Rage
        self.assertEqual(classes.get_string(barb[55]), "BARBARIAN")

        # Verify CharBaseInfo.dbc has all 22 races x 15 classes = 330 pairs
        all_races = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 19, 22, 23, 24, 25, 26, 27)
        cbi = DBC.load(os.path.join(stage, "CharBaseInfo.dbc"), fmt="<2B")
        cbi_pairs = {(r[0], r[1]) for r in cbi.records if r[0] in all_races}
        self.assertEqual(len(cbi_pairs), 330)
        for rid in (9, 13, 15, 16, 19, 22, 23, 24, 25, 26, 27):
            self.assertIn((rid, 1), cbi_pairs)
            self.assertIn((rid, 13), cbi_pairs)
            self.assertIn((rid, 15), cbi_pairs)
        self.assertIn((12, 13), cbi_pairs)
        self.assertIn((12, 14), cbi_pairs)
        self.assertIn((12, 15), cbi_pairs)
        self.assertIn((12, 10), cbi_pairs)
        self.assertIn((12, 12), cbi_pairs)
        self.assertIn((1, 12), cbi_pairs)

        # Verify CharStartOutfit.dbc has all 132 combos x 2 genders = 264 rows
        cso = DBC.load(os.path.join(stage, "CharStartOutfit.dbc"), fmt="<I4B72i")
        outfit_combos = {(r[1], r[2], r[3]) for r in cso.records}
        for rid in all_races:
            for cid in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15):
                self.assertIn((rid, cid, 0), outfit_combos)
                self.assertIn((rid, cid, 1), outfit_combos)

        # Verify CharSections.dbc replaced Fel Orc (race 12) with Blood Elf clones
        cs = DBC.load(os.path.join(stage, "CharSections.dbc"), fmt="<10I")
        dusk_secs = [r for r in cs.records if r[1] == 12]
        self.assertEqual(len(dusk_secs), 2)
        self.assertEqual({cs.get_string(r[4]) for r in dusk_secs}, {"Skin1", "Skin2"})

        # Verify SkillRaceClassInfo.dbc updated Runecaster (bit 9) and Bard (bit 11)
        srci = DBC.load(os.path.join(stage, "SkillRaceClassInfo.dbc"), fmt="<8I")
        cloth = next(r for r in srci.records if r[1] == 415)
        leather = next(r for r in srci.records if r[1] == 414)
        orcish = next(r for r in srci.records if r[1] == 109)
        self.assertTrue(cloth[3] & (1 << 9))
        self.assertTrue(cloth[3] & (1 << 11))
        self.assertTrue(leather[3] & (1 << 11))
        mail = next(r for r in srci.records if r[1] == 413)
        self.assertTrue(leather[3] & (1 << 12))   # Monk Leather
        self.assertTrue(cloth[3] & (1 << 13))     # Necromancer Cloth
        self.assertTrue(mail[3] & (1 << 14))      # Barbarian Mail
        self.assertFalse(orcish[2] & (1 << 11))

        # Verify Spell.dbc has all 22 custom spells (Duskborn + Runecaster + 16 Bard spells)
        sp = DBC.load(os.path.join(stage, "Spell.dbc"), fmt="<234I")
        for sid, expected_name in [
            (90101, "Lantern's Grace"),
            (90102, "Dusklight Pulse"),
            (90110, "Rune Bolt"),
            (90111, "Lampwright's Ward"),
            (90112, "Sigil of Mending"),
            (90113, "Arcane Lantern"),
            (90120, "Sonic Chord"),
            (90121, "Inspire Courage"),
            (90122, "Soothing Melody"),
            (90123, "Fascinate"),
            (90124, "Countersong"),
            (90125, "Shatter"),
            (90126, "Inspire Competence"),
            (90127, "Sound Burst"),
            (90128, "Resonant Mend"),
            (90129, "Haste Tempo"),
            (90130, "Dirge of Doom"),
            (90131, "Inspire Greatness"),
            (90132, "Song of Freedom"),
            (90133, "Inspire Heroics"),
            (90134, "Greater Shout"),
            (90135, "Irresistible Rhythm"),
            (90136, "Feather Fall"),
            (90137, "Blur"),
            (90138, "Mirror Ward"),
            (90139, "Invisibility"),
            (90140, "Shadow Walk"),
            (90141, "Dimension Door"),
            (90142, "Dispel Magic"),
            (90143, "Silence"),
            (90144, "Song of Rest"),
            (90145, "Heroism"),
            (90146, "Reviving Aria"),
            (90147, "Mass Soothing Melody"),
            (90148, "Good Hope"),
            (90149, "Dissonant Chord"),
            (90150, "Slow Tempo"),
            (90151, "Paralytic Note"),
            (90152, "Crescendo"),
            (90200, "Tiger Palm"),
            (90212, "Iron Skin"),
            (90226, "Palm of Ruin"),
            (90227, "Touch of Death"),
            (90230, "Chill Touch"),
            (90234, "Animate Dead"),
            (90255, "Wail of the Banshee"),
            (90260, "Brutal Strike"),
            (90273, "Iron Hide"),
            (90285, "Bladestorm Rampage"),
            (90400, "Scrapper's Wit"),
            (90401, "Rocket Dash"),
            (90402, "Armored Scales"),
            (90403, "Tideborn Lungs"),
            (90404, "Deathless Frame"),
            (90405, "Undying Resolve"),
            (90406, "Giantkin Might"),
            (90407, "Nordic Warcry"),
            (90408, "Tundra Endurance"),
            (90409, "Glacial Stomp"),
            (90410, "Crimson Vitality"),
            (90411, "Sanguine Siphon"),
            (90412, "Infernal Ward"),
            (90413, "Hellfire Surge"),
            (90414, "Underdark Reflexes"),
            (90415, "Veil of Shadows"),
            (90416, "Rimeborn Blood"),
            (90417, "Glacierform"),
            (90418, "Slippery Fin"),
            (90419, "Tidal Wriggle"),
            (90420, "Pack Hunter"),
            (90421, "Feral Frenzy"),
        ]:
            row = sp.find(sid)
            self.assertIsNotNone(row, f"Missing spell {sid}")
            self.assertEqual(sp.get_string(row[136]), expected_name)
        # Verify power_type=0 override and reagent clearing on Bard spells
        for sid in (90137, 90140):
            self.assertEqual(sp.find(sid)[41], 0, f"Spell {sid} should use Mana (power_type=0)")
        for sid in (90136, 90148):
            self.assertEqual(sp.find(sid)[52], 0, f"Spell {sid} should have reagents cleared")
        # Verify Monk (Energy=3, unarmed), Necro (Mana=0, rune cleared), Barb (Rage=1, stance/eq cleared)
        self.assertEqual(sp.find(90200)[41], 3)
        self.assertEqual(sp.find(90200)[42], 30)
        self.assertEqual(sp.find(90200)[68], 0xFFFFFFFF)
        self.assertEqual(sp.find(90234)[41], 0)
        self.assertEqual(sp.find(90234)[226], 0)
        self.assertEqual(sp.find(90273)[41], 1)
        self.assertEqual(sp.find(90273)[12], 0)
        self.assertEqual(sp.find(90273)[68], 0xFFFFFFFF)

        # Verify SQL file emitted with proper unsigned int & float formatting
        with open(spell_sql, encoding="utf-8") as fh:
            sql_text = fh.read()
        self.assertIn("DELETE FROM `spell_dbc` WHERE `ID` = 90110;", sql_text)
        self.assertIn("DELETE FROM `spell_dbc` WHERE `ID` = 90120;", sql_text)
        self.assertIn("DELETE FROM `spell_dbc` WHERE `ID` = 90135;", sql_text)
        self.assertIn("DELETE FROM `spell_dbc` WHERE `ID` = 90152;", sql_text)
        self.assertIn("'Crescendo'", sql_text)
        self.assertIn("'Irresistible Rhythm'", sql_text)
        self.assertIn("2147483648", sql_text)
        self.assertNotIn("-2147483648", sql_text)
        self.assertIn(", 24, ", sql_text)

    def test_generate_sql(self):
        sqlgen.main(["--out-dir", self.sql_out])
        with open(os.path.join(self.sql_out, "01_playercreateinfo_duskborn_runecaster.sql"), encoding="utf-8") as fh:
            p1 = fh.read()
        self.assertIn("(12, 10, 1, 215, -2917.58, -257.98, 52.9968, 0.0)", p1)
        self.assertIn("(12, 12, 1, 215, -2917.58, -257.98, 52.9968, 0.0)", p1)
        self.assertIn("(1, 12, 1, 215, -2917.58, -257.98, 52.9968, 0.0)", p1)
        self.assertIn("(12, 6, 609, 4298, 2355.84, -5664.77, 426.028, 3.65997)", p1)
        self.assertIn("(2048, 0, 90101,", p1)
        self.assertIn("(0, 512, 90110,", p1)
        self.assertIn("(0, 2048, 90120,", p1)
        self.assertIn("(0, 2048, 198,", p1)

        with open(os.path.join(self.sql_out, "02_player_stats_modern.sql"), encoding="utf-8") as fh:
            p2 = fh.read()
        self.assertIn("(12, -2, 0, 1, 3, 1),", p2)
        self.assertIn("(27, 3, 3, 1, -2, -2);", p2)
        self.assertIn("(10, 1, 40, 110,", p2)
        self.assertIn("(10, 100, ", p2)
        self.assertIn("(12, 1, 50, 110,", p2)
        self.assertIn("(12, 100, 51057107, 8203080, 38700, 44810, 42773, 46847, 44810),", p2)
        self.assertIn("(13, 1, 52, 0,", p2)
        self.assertIn("(13, 100, ", p2)
        self.assertIn("(14, 1, 42, 115,", p2)
        self.assertIn("(14, 100, ", p2)
        self.assertIn("(15, 1, 58, 0,", p2)
        self.assertIn("(15, 100, 59226244, 0, 48884, 40736, 48884, 36663, 40736);", p2)

        with open(os.path.join(self.sql_out, "03_player_stats_legacy.sql"), encoding="utf-8") as fh:
            p3 = fh.read()
        self.assertIn("player_levelstats", p3)
        self.assertIn("player_classlevelstats", p3)

        with open(os.path.join(self.sql_out, "99_rollback_phase3.sql"), encoding="utf-8") as fh:
            p99 = fh.read()
        self.assertIn("DELETE FROM `playercreateinfo` WHERE `race` IN (12, 9, 13, 15, 16, 19, 22, 23, 24, 25, 26, 27) OR `class` IN (10, 12, 13, 14, 15);", p99)
        self.assertIn("90400", p99)
        self.assertIn("90421", p99)
        self.assertIn("90227", p99)
        self.assertIn("90255", p99)
        self.assertIn("90285", p99)
        self.assertIn("90135", p99)
        self.assertIn("90152", p99)

    def test_allow_partial_dbcs(self):
        partial_dir = os.path.join(self.tmp, "partial_in")
        os.makedirs(partial_dir)
        for name in ("ChrRaces.dbc", "ChrClasses.dbc", "CharSections.dbc", "Spell.dbc"):
            shutil.copy(os.path.join(self.dbc_in, name), os.path.join(partial_dir, name))
        spell_sql = os.path.join(self.out_dir, "partial_spell.sql")
        builder.main([
            "--dbc-dir", partial_dir,
            "--out", self.out_dir,
            "--sql-out", spell_sql,
            "--no-mpq",
            "--allow-partial",
        ])
        self.assertTrue(os.path.exists(os.path.join(self.out_dir, "stage", "DBFilesClient", "ChrRaces.dbc")))
        self.assertFalse(os.path.exists(os.path.join(self.out_dir, "stage", "DBFilesClient", "CharBaseInfo.dbc")))


if __name__ == "__main__":
    unittest.main()
