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
        (28880, "Stock_28880"),
        (1953, "Stock_1953"),
        (20582, "Stock_20582"),
        (20594, "Stock_20594"),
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

        # Verify CharBaseInfo.dbc has all 26 races x 15 classes = 390 pairs
        all_races = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27)
        cbi = DBC.load(os.path.join(stage, "CharBaseInfo.dbc"), fmt="<2B")
        cbi_pairs = {(r[0], r[1]) for r in cbi.records if r[0] in all_races}
        self.assertEqual(len(cbi_pairs), 390)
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
            (90111, "Adventurer's Ward"),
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
        self.assertIn("(27, 3, 3, 1, -2, -2),", p2)
        self.assertIn("(14, 0, 1, 2, 0, 2),", p2)
        self.assertIn("(17, -2, 3, 0, 2, 1),", p2)
        self.assertIn("(18, -2, 2, -1, 4, 1),", p2)
        self.assertIn("(20, 3, -1, 3, 0, 0);", p2)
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
        self.assertIn("DELETE FROM `playercreateinfo` WHERE `race` IN (12, 9, 13, 15, 16, 19, 22, 23, 24, 25, 26, 27, 14, 17, 18, 20) OR `class` IN (10, 12, 13, 14, 15);", p99)
        self.assertIn("90400", p99)
        self.assertIn("90421", p99)
        self.assertIn("90429", p99)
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




    def test_whe_six_races_and_four_column_gluexml(self):
        import xml.etree.ElementTree as ET

        # Verify GlueXML 4-column CharacterCreate.xml has 39 race buttons & 15 class buttons
        glue_dir = os.path.join(ROOT, "client-ui", "Interface", "GlueXML")
        tree = ET.parse(os.path.join(glue_dir, "CharacterCreate.xml"))
        root = tree.getroot()
        race_btns = [
            e.attrib.get("name")
            for e in root.iter()
            if str(e.attrib.get("name", "")).startswith("CharacterCreateRaceButton")
            and e.attrib.get("name")[-1].isdigit()
        ]
        class_btns = [
            e.attrib.get("name")
            for e in root.iter()
            if str(e.attrib.get("name", "")).startswith("CharacterCreateClassButton")
            and e.attrib.get("name")[-1].isdigit()
        ]
        self.assertEqual(len(race_btns), 39)
        self.assertEqual(len(class_btns), 15)

        with open(os.path.join(glue_dir, "CharacterCreate.lua"), encoding="utf-8") as fh:
            cc_lua = fh.read()
        self.assertIn("MAX_CLASSES_PER_RACE = 15;", cc_lua)
        for key in ("PANDAREN", "VULPERA", "VOIDELF", "KULTIRAN", "GOBLIN", "WORGEN", "DUSKBORN"):
            self.assertIn(f'["{key}"]', cc_lua)

        with open(os.path.join(glue_dir, "FamilyGuild_RaceClass.lua"), encoding="utf-8") as fh:
            fg_lua = fh.read()
        for key in ("RACE_INFO_PANDAREN", "RACE_INFO_VULPERA", "RACE_INFO_VOIDELF", "RACE_INFO_KULTIRAN"):
            self.assertIn(key, fg_lua)

        # Build synthetic WHE DBCs & assets and verify all 6 WHE races import cleanly without touching Duskborn (12)
        whe_dbc_dir = os.path.join(self.tmp, "whe_dbc")
        whe_assets_dir = os.path.join(self.tmp, "whe_assets")
        os.makedirs(whe_dbc_dir)
        os.makedirs(os.path.join(whe_assets_dir, "Character", "Pandaren"), exist_ok=True)
        with open(os.path.join(whe_assets_dir, "Character", "Pandaren", "skin.blp"), "wb") as fh:
            fh.write(b"BLP2")

        cmd = DBC("<28I", 28, [])
        for mid in builder.WHE_MODEL_IDS:
            r = [0] * 28
            r[0] = mid
            r[2] = cmd.add_string(f"Character\\Test\\Model_{mid}.mdx")
            cmd.records.append(r)
        cmd.save(os.path.join(whe_dbc_dir, "CreatureModelData.dbc"))

        cdi = DBC("<16I", 16, [])
        for did, mid in zip(builder.WHE_DISPLAY_IDS, builder.WHE_MODEL_IDS):
            r = [0] * 16
            r[0] = did
            r[1] = mid
            cdi.records.append(r)
        cdi.save(os.path.join(whe_dbc_dir, "CreatureDisplayInfo.dbc"))

        cs = DBC("<10I", 10, [])
        next_cs = 1
        for src_rid in builder.WHE_RACE_MAP:
            r = [0] * 10
            r[0] = next_cs
            r[1] = src_rid
            r[4] = cs.add_string("Character\\Pandaren\\skin.blp")
            r[7] = 1
            cs.records.append(r)
            next_cs += 1
        # Add one missing-texture row for Pandaren (src 13) to verify strict filtering
        bad = [0] * 10
        bad[0] = next_cs
        bad[1] = 13
        bad[4] = cs.add_string("Character\\Pandaren\\missing.blp")
        bad[7] = 1
        cs.records.append(bad)
        cs.save(os.path.join(whe_dbc_dir, "CharSections.dbc"))

        # Add stock CreatureModelData & CreatureDisplayInfo to self.dbc_in so build succeeds
        DBC("<28I", 28, []).save(os.path.join(self.dbc_in, "CreatureModelData.dbc"))
        DBC("<16I", 16, []).save(os.path.join(self.dbc_in, "CreatureDisplayInfo.dbc"))

        whe_out = os.path.join(self.tmp, "whe_out")
        builder.main([
            "--dbc-dir", self.dbc_in,
            "--whe-dbc-dir", whe_dbc_dir,
            "--whe-assets-dir", whe_assets_dir,
            "--out", whe_out,
            "--sql-out", os.path.join(whe_out, "spell.sql"),
            "--no-mpq",
        ])

        stage_dbc = os.path.join(whe_out, "stage", "DBFilesClient")
        cr = DBC.load(os.path.join(stage_dbc, "ChrRaces.dbc"), fmt="<69I")
        self.assertEqual(cr.find(9)[4], 40033)    # Goblin upgraded
        self.assertEqual(cr.find(27)[4], 29422)   # Worgen upgraded
        self.assertEqual(cr.find(14)[4], 40017)   # Pandaren
        self.assertEqual(cr.find(17)[4], 40015)   # Vulpera
        self.assertEqual(cr.find(18)[4], 40027)   # Void Elf
        self.assertEqual(cr.find(20)[4], 40021)   # Kul Tiran
        self.assertEqual(cr.find(12)[4], 15476)   # Duskborn untouched!

        out_cs = DBC.load(os.path.join(stage_dbc, "CharSections.dbc"), fmt="<10I")
        # Pandaren (14) should have 1 valid row (missing.blp filtered out)
        self.assertEqual(len([r for r in out_cs.records if r[1] == 14]), 1)
        # Duskborn (12) still has its cloned Blood Elf rows (untouched by Worgen 12 -> 27)
        self.assertGreaterEqual(len([r for r in out_cs.records if r[1] == 12]), 2)


class TestModelPacksPipeline(unittest.TestCase):
    """Tests for Worgoblin renumbering (12->27), missing-texture filtering,
    Reforged base-DBC overlay, retail HD creatures, and Patch-Z.MPQ layering."""

    def _build_synthetic_env(self, tmp):
        stock_dir = os.path.join(tmp, "stock")
        overlay_dir = os.path.join(tmp, "overlay")
        worg_dir = os.path.join(tmp, "worg")
        assets_dir = os.path.join(tmp, "assets")
        for d in (stock_dir, overlay_dir, worg_dir, assets_dir):
            os.makedirs(d, exist_ok=True)

        # Synthetic ChrRaces (1..8, 10, 11)
        chr_races = DBC("<69I", 69, [])
        for rid in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 19):
            r = [0] * 69
            r[0] = rid
            r[4] = 49 + rid
            r[5] = 50 + rid
            r[6] = chr_races.add_string(f"R{rid}")
            r[11] = chr_races.add_string(f"Race{rid}")
            r[14] = chr_races.add_string(f"Race{rid}")
            chr_races.records.append(r)
        chr_races.save(os.path.join(stock_dir, "ChrRaces.dbc"))

        # Synthetic ChrClasses (1..9, 11)
        chr_classes = DBC("<60I", 60, [])
        for cid in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11):
            r = [0] * 60
            r[0] = cid
            r[4] = chr_classes.add_string(f"Class{cid}")
            chr_classes.records.append(r)
        chr_classes.save(os.path.join(stock_dir, "ChrClasses.dbc"))

        # Synthetic CharBaseInfo
        DBC("<2B", 2, [[1, 1], [10, 8]]).save(os.path.join(stock_dir, "CharBaseInfo.dbc"))

        # Synthetic CharStartOutfit
        outfits = []
        oid = 1
        for rid in (1, 10):
            for cid in (1, 8):
                for g in (0, 1):
                    rec = [0] * 77
                    rec[0], rec[1], rec[2], rec[3] = oid, rid, cid, g
                    outfits.append(rec)
                    oid += 1
        DBC("<I4B72i", 77, outfits).save(os.path.join(stock_dir, "CharStartOutfit.dbc"))

        # Synthetic CharSections (stock + overlay marker row on Race 1 to prove overlay wins)
        cs_stock = DBC("<10I", 10, [])
        for idx, rid in enumerate((1, 2, 3, 4, 10, 11), start=1):
            rec = [idx, rid, 0, 0, cs_stock.add_string(f"stock_r{rid}.blp"), 0, 0, 1, 0, 0]
            cs_stock.records.append(rec)
        cs_stock.save(os.path.join(stock_dir, "CharSections.dbc"))

        cs_overlay = DBC("<10I", 10, [])
        for idx, rid in enumerate((1, 2, 3, 4, 10, 11), start=1):
            rec = [idx, rid, 0, 0, cs_overlay.add_string(f"reforged_hd_r{rid}.blp"), 0, 0, 1, 0, 0]
            cs_overlay.records.append(rec)
        cs_overlay.save(os.path.join(overlay_dir, "CharSections.dbc"))

        # Synthetic SkillRaceClassInfo
        srci = DBC("<8I", 8, [[1, 415, 1791, (1 << 0) | (1 << 7), 0, 0, 0, 0]])
        srci.save(os.path.join(stock_dir, "SkillRaceClassInfo.dbc"))

        # Synthetic Spell.dbc (not needed with --allow-partial, skip for speed)

        # Synthetic CreatureModelData & CreatureDisplayInfo in worg_dir
        cmd = DBC("<28I", 28, [])
        for mid, mpath in (
            (31, "Creature\\Murloc\\Murloc.mdx"),
            (831, "Character\\Goblin\\Male\\GoblinMale.mdx"),
            (832, "Character\\Goblin\\Female\\GoblinFemale.mdx"),
            (2353, "Creature\\Naga\\NagaMale.mdx"),
            (2369, "Creature\\Skeleton\\Skeleton.mdx"),
            (2594, "Creature\\Vrykul\\VrykulMale.mdx"),
            (2595, "Creature\\Vrykul\\VrykulFemale.mdx"),
            (3141, "Character\\Worgen\\Male\\WorgenMale.mdx"),
            (3142, "Character\\Worgen\\Female\\WorgenFemale.mdx"),
        ):
            r = [0] * 28
            r[0] = mid
            r[1] = 4
            r[2] = cmd.add_string(mpath)
            cmd.records.append(r)
        cmd.save(os.path.join(worg_dir, "CreatureModelData.dbc"))

        cdi = DBC("<16I", 16, [])
        for did, mid in (
            (441, 31), (6894, 831), (6895, 832),
            (17402, 2353), (17578, 2369), (21685, 2594), (21686, 2595),
            (29422, 3141), (29423, 3142),
        ):
            r = [0] * 16
            r[0], r[1], r[3] = did, mid, 0
            cdi.records.append(r)
        cdi.save(os.path.join(worg_dir, "CreatureDisplayInfo.dbc"))

        # Synthetic Worgoblin CharSections: 1 valid + 1 missing for Goblin (9), 1 valid + 1 missing for Worgen (12)
        wcs = DBC("<10I", 10, [])
        wcs.records.append([23000, 9, 0, 0, wcs.add_string("Character\\Goblin\\Male\\ok_gob.blp"), 0, 0, 1, 0, 0])
        wcs.records.append([23001, 9, 0, 0, wcs.add_string("Character\\Goblin\\Male\\missing_gob.blp"), 0, 0, 8, 0, 0])
        wcs.records.append([20000, 12, 0, 0, wcs.add_string("Character\\Worgen\\Male\\ok_worg.blp"), 0, 0, 1, 0, 0])
        wcs.records.append([20001, 12, 0, 2, wcs.add_string("Character\\Worgen\\missing_worg.blp"), 0, 0, 1, 0, 0])
        wcs.save(os.path.join(worg_dir, "CharSections.dbc"))

        # Create ONLY the 2 valid textures in assets_dir
        for rel in ("Character/Goblin/Male/ok_gob.blp", "Character/Worgen/Male/ok_worg.blp"):
            full = os.path.join(assets_dir, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as fh:
                fh.write(b"BLP2")

        # Synthetic customization DBCs in worg_dir
        DBC("<6I", 6, [[1, 1, 0, 0, 0, 0], [2, 9, 0, 1, 1, 0], [3, 12, 0, 1, 1, 0]]).save(
            os.path.join(worg_dir, "CharHairGeosets.dbc")
        )
        DBC("<8I", 8, [[1, 9, 0, 0, 0, 0, 0, 0], [2, 12, 0, 0, 0, 0, 0, 0]]).save(
            os.path.join(worg_dir, "CharHairTextures.dbc")
        )
        DBC("<8I", 8, [[9, 0, 0, 0, 0, 0, 0, 0], [12, 0, 0, 0, 0, 0, 0, 0]]).save(
            os.path.join(worg_dir, "CharacterFacialHairStyles.dbc")
        )
        bss = DBC("<40I", 40, [])
        for bid, rid, name in ((100, 9, "GobCut"), (101, 12, "WorgCut")):
            r = [0] * 40
            r[0] = bid
            r[2] = bss.add_string(name)
            r[37] = rid
            bss.records.append(r)
        bss.save(os.path.join(worg_dir, "BarberShopStyle.dbc"))

        return stock_dir, overlay_dir, worg_dir, assets_dir

    def test_worgoblin_renumbering_filtering_overlay_and_retail_creatures(self):
        import build_race_class_patch as brc

        with tempfile.TemporaryDirectory() as tmp:
            stock_dir, overlay_dir, worg_dir, assets_dir = self._build_synthetic_env(tmp)
            out_dir = os.path.join(tmp, "out")
            brc.main([
                "--dbc-dir", stock_dir,
                "--overlay-dbc-dir", overlay_dir,
                "--worgoblin-dbc-dir", worg_dir,
                "--worgoblin-assets-dir", assets_dir,
                "--enable-retail-creatures",
                "--out", out_dir,
                "--sql-out", os.path.join(out_dir, "spells.sql"),
                "--no-mpq",
                "--allow-partial",
            ])
            stage = os.path.join(out_dir, "stage", "DBFilesClient")

            # 1. ChrRaces: Duskborn stays on 12 (BloodElf 15476/15475), Goblin on 9 (6894/6895),
            #    Worgen on 27 (29422/29423, Wo/Worgen), retail creatures on 13/15/16/26
            cr = DBC.load(os.path.join(stage, "ChrRaces.dbc"), fmt="<69I")
            dusk = cr.find(12)
            self.assertEqual(cr.get_string(dusk[14]), "Duskborn")
            self.assertEqual((dusk[4], dusk[5]), (15476, 15475))
            gob = cr.find(9)
            self.assertEqual((gob[4], gob[5]), (6894, 6895))
            self.assertEqual(cr.get_string(gob[6]), "Go")
            worg = cr.find(27)
            self.assertEqual((worg[4], worg[5]), (29422, 29423))
            self.assertEqual((cr.get_string(worg[6]), cr.get_string(worg[11])), ("Wo", "Worgen"))
            self.assertEqual((cr.find(26)[4], cr.find(26)[5]), (90501, 90501))  # Murloc
            self.assertEqual((cr.find(15)[4], cr.find(15)[5]), (90502, 90502))  # Skeleton
            self.assertEqual((cr.find(16)[4], cr.find(16)[5]), (90504, 90505))  # Vrykul M/F
            self.assertEqual((cr.find(13)[4], cr.find(13)[5]), (90506, 90506))  # Lizardfolk

            # 2. CharSections: overlay preserved on Race 1, Duskborn (12) cloned from BloodElf (10),
            #    Goblin (9) & Worgen (27) have ONLY valid textures (missing ones filtered!)
            cs = DBC.load(os.path.join(stage, "CharSections.dbc"), fmt="<10I")
            r1 = [cs.get_string(r[4]) for r in cs.records if r[1] == 1]
            self.assertIn("reforged_hd_r1.blp", r1)
            r12 = [cs.get_string(r[4]) for r in cs.records if r[1] == 12]
            self.assertIn("reforged_hd_r10.blp", r12)
            r9 = [cs.get_string(r[4]) for r in cs.records if r[1] == 9]
            self.assertEqual(r9, ["Character\\Goblin\\Male\\ok_gob.blp"])
            r27 = [cs.get_string(r[4]) for r in cs.records if r[1] == 27]
            self.assertEqual(r27, ["Character\\Worgen\\Male\\ok_worg.blp"])

            # 3. Customization DBCs have Worgen renumbered to 27
            chg = DBC.load(os.path.join(stage, "CharHairGeosets.dbc"), fmt="<6I")
            self.assertTrue(any(r[1] == 27 for r in chg.records))
            bss = DBC.load(os.path.join(stage, "BarberShopStyle.dbc"), fmt="<40I")
            worg_bs = [bss.get_string(r[2]) for r in bss.records if r[37] == 27]
            self.assertEqual(worg_bs, ["WorgCut"])

            # 4. CreatureModelData & CreatureDisplayInfo contain both Worgoblin and Retail HD rows
            cmd = DBC.load(os.path.join(stage, "CreatureModelData.dbc"), fmt="<28I")
            self.assertEqual(cmd.get_string(cmd.find(3141)[2]), "Character\\Worgen\\Male\\WorgenMale.mdx")
            self.assertEqual(cmd.get_string(cmd.find(9501)[2]), "Creature\\FamilyGuildRetail\\fg_murloc\\fg_murloc.mdx")
            cdi = DBC.load(os.path.join(stage, "CreatureDisplayInfo.dbc"), fmt="<16I")
            self.assertEqual(cdi.find(29422)[3], 0)
            self.assertEqual(cdi.find(90501)[1], 9501)

    def test_install_hd_model_packs_layers_and_dry_run(self):
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        sys.path.insert(0, os.path.join(repo_root, "scripts"))
        import install_hd_model_packs as inst

        full = inst.select_layers("full")
        dests = [l["dest"] for l in full]
        self.assertEqual(dests[0], "Patch-4.MPQ")
        self.assertEqual(dests[-1], "Patch-Z.MPQ")
        self.assertIn("Patch-C.MPQ", dests)
        self.assertIn("Patch-R.MPQ", dests)
        self.assertNotIn("patch-I.mpq", [l["upstream"] for l in full])
        rc = inst.main(["--dry-run", "--skip-head-check", "--bundle", "full"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
