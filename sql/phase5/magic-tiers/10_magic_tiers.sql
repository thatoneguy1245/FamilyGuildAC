-- Family Guild Phase 5: Magic Tiers prototype (tiers 1-10 plus Super-Tier).
-- Adds:
--   * fg_magic_tier        tier definitions (level brackets)
--   * fg_magic_tier_spell  example & Overlord custom spells per tier (90001-90003, Pack 1 90010-90021, Pack 2 90030-90057)
--   * Archivist NPC 900014 "Archivist Pell" <Adventurers' Guild Arcane Archivist> in the Legerdemain Lounge
-- Safe to run twice. Undo: 90_magic_tiers_undo.sql
-- The fg_* tables are only read by scripts/lua/familyguild/fg_magic_tiers.lua (optional);
-- the Lua script also carries the same tables, so it works even without these rows.
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS `fg_magic_tier` (
  `Tier` tinyint unsigned NOT NULL COMMENT '1-10, 11 = Super-Tier',
  `Name` varchar(32) NOT NULL,
  `MinLevel` tinyint unsigned NOT NULL,
  `MaxLevel` tinyint unsigned NOT NULL,
  `TabletopSpellLevels` varchar(16) NOT NULL COMMENT 'matching tabletop spell levels',
  PRIMARY KEY (`Tier`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DELETE FROM `fg_magic_tier`;
INSERT INTO `fg_magic_tier` (`Tier`, `Name`, `MinLevel`, `MaxLevel`, `TabletopSpellLevels`) VALUES
(1,  'Tier 1',  1,  4,  '0-1'),
(2,  'Tier 2',  5,  9,  '1-2'),
(3,  'Tier 3', 10, 16,  '2-3'),
(4,  'Tier 4', 17, 23,  '3-4'),
(5,  'Tier 5', 24, 30,  '4-5'),
(6,  'Tier 6', 31, 37,  '5-6'),
(7,  'Tier 7', 38, 46,  '6-7'),
(8,  'Tier 8', 47, 56,  '7-8'),
(9,  'Tier 9', 57, 69,  '8-9'),
(10, 'Tier 10', 70, 89, '9'),
(11, 'Super-Tier', 90, 100, 'epic');

CREATE TABLE IF NOT EXISTS `fg_magic_tier_spell` (
  `Tier` tinyint unsigned NOT NULL,
  `SpellID` int unsigned NOT NULL,
  `Name` varchar(64) NOT NULL,
  `Custom` tinyint unsigned NOT NULL DEFAULT 0,
  PRIMARY KEY (`Tier`, `SpellID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DELETE FROM `fg_magic_tier_spell`;
INSERT INTO `fg_magic_tier_spell` (`Tier`, `SpellID`, `Name`, `Custom`) VALUES
-- Tier 1
(1,  90010, 'Magic Arrow', 1),
(1,  90030, 'Lesser Shield', 1),
(1,  90031, 'Lesser Healing', 1),
(1,  90001, 'Flare (Rank 1)', 1),
(1,  133,   'Fireball (Rank 1)', 0),
(1,  585,   'Smite (Rank 1)', 0),
(1,  116,   'Frostbolt (Rank 1)', 0),
-- Tier 2
(2,  90011, 'Acid Arrow', 1),
(2,  90032, 'Greater Resistance', 1),
(2,  90033, 'Arcane Sight', 1),
(2,  143,   'Fireball (Rank 2)', 0),
(2,  2136,  'Fire Blast (Rank 1)', 0),
(2,  5143,  'Arcane Missiles (Rank 1)', 0),
-- Tier 3
(3,  90002, 'Fireball (Overlord Fireball, explodes)', 1),
(3,  90003, 'Fireball Explosion (hidden part of 90002)', 1),
(3,  90012, 'Lightning', 1),
(3,  90034, 'Fly', 1),
(3,  90035, 'Slow', 1),
(3,  122,   'Frost Nova (Rank 1)', 0),
(3,  145,   'Fireball (Rank 3)', 0),
(3,  2120,  'Flamestrike (Rank 1)', 0),
-- Tier 4
(4,  90013, 'Crystal Lance', 1),
(4,  90036, 'Hold Person', 1),
(4,  90037, 'Greater Magic Seal', 1),
(4,  3140,  'Fireball (Rank 4)', 0),
(4,  11366, 'Pyroblast (Rank 1)', 0),
(4,  2948,  'Scorch (Rank 1)', 0),
-- Tier 5
(5,  90014, 'Dragon Lightning', 1),
(5,  90038, 'Teleportation', 1),
(5,  90039, 'Greater Heal', 1),
(5,  90057, 'Raise Dead', 1),
(5,  8400,  'Fireball (Rank 5)', 0),
(5,  120,   'Cone of Cold (Rank 1)', 0),
(5,  8401,  'Fireball (Rank 6)', 0),
-- Tier 6
(6,  90015, 'Wall of Force', 1),
(6,  90040, 'Wall of Skeleton', 1),
(6,  90041, 'Call Greater Thunder', 1),
(6,  8422,  'Flamestrike (Rank 3)', 0),
(6,  8402,  'Fireball (Rank 7)', 0),
-- Tier 7
(7,  90016, 'Vermilion Nova', 1),
(7,  90042, 'Greater Teleportation', 1),
(7,  90043, 'Hell Flame', 1),
(7,  8413,  'Fire Blast (Rank 5)', 0),
(7,  8423,  'Flamestrike (Rank 4)', 0),
(7,  10148, 'Fireball (Rank 8)', 0),
-- Tier 8
(8,  90017, 'Astral Smite', 1),
(8,  90018, 'Energy Drain', 1),
(8,  90044, 'Greater Lethal', 1),
(8,  90045, 'Cry of the Banshee', 1),
(8,  90046, 'Body of Effulgent Beryl', 1),
(8,  10149, 'Fireball (Rank 9)', 0),
(8,  31661, 'Dragon''s Breath (Rank 1)', 0),
(8,  10150, 'Fireball (Rank 10)', 0),
-- Tier 9
(9,  90019, 'Grasp Heart', 1),
(9,  90047, 'Nuclear Blast', 1),
(9,  90048, 'Black Hole', 1),
(9,  25306, 'Fireball (Rank 12)', 0),
(9,  44457, 'Living Bomb (Rank 1)', 0),
(9,  27070, 'Fireball (Rank 13)', 0),
-- Tier 10
(10, 90020, 'Reality Slash', 1),
(10, 90049, 'Implosion', 1),
(10, 90050, 'True Death', 1),
(10, 90051, 'Temporal Stasis', 1),
(10, 90052, 'Maximize Magic', 1),
(10, 90053, 'Meteor Fall', 1),
(10, 38692, 'Fireball (Rank 14)', 0),
(10, 44614, 'Frostfire Bolt (Rank 1)', 0),
(10, 42833, 'Fireball (Rank 16)', 0),
-- Super-Tier
(11, 90021, 'Fallen Down', 1),
(11, 90054, 'Creation', 1),
(11, 90055, 'Tribute of the Abyss', 1),
(11, 90056, 'Wish of the Stars', 1);

-- Archivist NPC: clone the innkeeper template (exists on every realm), then rename and set gossip.
DELETE FROM `creature_template` WHERE `entry` = 900014;
CREATE TEMPORARY TABLE fg_arch SELECT * FROM `creature_template` WHERE `entry` = 28687;
UPDATE fg_arch SET `entry` = 900014, `name` = 'Archivist Pell', `subname` = 'Adventurers'' Guild Arcane Archivist',
  `npcflag` = 1, `gossip_menu_id` = 0, `ScriptName` = '', `AIName` = '', `faction` = 35,
  `minlevel` = 80, `maxlevel` = 80;
INSERT INTO `creature_template` SELECT * FROM fg_arch;
DROP TEMPORARY TABLE fg_arch;

SET @has_ctm = (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'creature_template_model');
SET @q = IF(@has_ctm > 0, 'DELETE FROM creature_template_model WHERE CreatureID = 900014', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
SET @q = IF(@has_ctm > 0, 'INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability) SELECT 900014, Idx, CreatureDisplayID, DisplayScale, Probability FROM creature_template_model WHERE CreatureID = 28687', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

-- Spawn in the Legerdemain Lounge, beside the innkeeper (map 571). Handles both spawn column names.
SET @c = (SELECT COLUMN_NAME FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'creature' AND COLUMN_NAME IN ('id', 'id1') LIMIT 1);
SET @q = CONCAT('DELETE FROM creature WHERE guid = 9000014 OR ', @c, ' = 900014');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
SET @q = CONCAT('INSERT INTO creature (guid, ', @c, ', map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, MovementType) VALUES (9000014, 900014, 571, 1, 1, 5843.0, 632.5, 647.6, 1.05, 300, 0)');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
