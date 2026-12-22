-- Family Guild: every-7-levels Magic Tiers (world database acore_world).
-- Updates the informational fg_magic_tier / fg_magic_tier_spell tables to the 7-level ladder and
-- adds an Earned column. The Lua scripts carry the same data, so this file is optional but keeps
-- the database tables in sync for anyone querying them.
-- Requires sql/phase5/magic-tiers/10_magic_tiers.sql (Archivist Pell 900014) to have been applied.
-- Safe to run twice. Undo: 90_undo_magic_tiers_7level.sql
SET NAMES utf8mb4;

DELETE FROM `fg_magic_tier`;
INSERT INTO `fg_magic_tier` (`Tier`, `Name`, `MinLevel`, `MaxLevel`, `TabletopSpellLevels`) VALUES
(1,  'Tier 1',   1,  7,  '1'),
(2,  'Tier 2',   8, 14,  '2'),
(3,  'Tier 3',  15, 21,  '3'),
(4,  'Tier 4',  22, 28,  '4'),
(5,  'Tier 5',  29, 35,  '5'),
(6,  'Tier 6',  36, 42,  '6'),
(7,  'Tier 7',  43, 49,  '7'),
(8,  'Tier 8',  50, 56,  '8'),
(9,  'Tier 9',  57, 63,  '9'),
(10, 'Tier 10', 64, 70,  '10'),
(11, 'Super-Tier',        71, 100, 'beyond 9');

-- Add the Earned flag if it is not there yet.
SET @has_earned = (SELECT COUNT(*) FROM information_schema.columns
  WHERE table_schema = DATABASE() AND table_name = 'fg_magic_tier_spell' AND column_name = 'Earned');
SET @q = IF(@has_earned = 0,
  'ALTER TABLE `fg_magic_tier_spell` ADD COLUMN `Earned` tinyint unsigned NOT NULL DEFAULT 0 COMMENT ''1 = earned spell (Archivist Pell / trainer / quest / tome)''',
  'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

-- Drop the prototype's stock example rows (old brackets) and the old custom rows; the Lua stock list is authoritative.
DELETE FROM `fg_magic_tier_spell`;
INSERT INTO `fg_magic_tier_spell` (`Tier`, `SpellID`, `Name`, `Custom`, `Earned`) VALUES
(1, 90010, 'Magic Arrow', 1, 0), (1, 90030, 'Lesser Shield', 1, 0), (1, 90031, 'Lesser Healing', 1, 0), (1, 90001, 'Flare (Rank 1)', 1, 0),
(2, 90011, 'Acid Arrow', 1, 0), (2, 90032, 'Greater Resistance', 1, 0), (2, 90033, 'Arcane Sight', 1, 0),
(3, 90002, 'Fireball (Overlord Fireball, explodes)', 1, 0), (3, 90003, 'Fireball Explosion (hidden part of 90002)', 1, 0),
(3, 90012, 'Lightning', 1, 0), (3, 90034, 'Fly', 1, 1), (3, 90035, 'Slow', 1, 0),
(4, 90013, 'Crystal Lance', 1, 0), (4, 90036, 'Hold Person', 1, 0), (4, 90037, 'Greater Magic Seal', 1, 0),
(5, 90014, 'Dragon Lightning', 1, 0), (5, 90038, 'Teleportation', 1, 1), (5, 90039, 'Greater Heal', 1, 0), (5, 90057, 'Raise Dead', 1, 1),
(6, 90015, 'Wall of Force', 1, 0), (6, 90040, 'Wall of Skeleton', 1, 1), (6, 90041, 'Call Greater Thunder', 1, 0),
(7, 90016, 'Vermilion Nova', 1, 0), (7, 90042, 'Greater Teleportation', 1, 1), (7, 90043, 'Hell Flame', 1, 0),
(8, 90017, 'Astral Smite', 1, 0), (8, 90018, 'Energy Drain', 1, 0), (8, 90044, 'Greater Lethal', 1, 0),
(8, 90045, 'Cry of the Banshee', 1, 0), (8, 90046, 'Body of Effulgent Beryl', 1, 0),
(9, 90019, 'Grasp Heart', 1, 1), (9, 90047, 'Nuclear Blast', 1, 0), (9, 90048, 'Black Hole', 1, 0),
(10, 90020, 'Reality Slash', 1, 1), (10, 90049, 'Implosion', 1, 0), (10, 90050, 'True Death', 1, 0),
(10, 90051, 'Temporal Stasis', 1, 0), (10, 90052, 'Maximize Magic', 1, 0), (10, 90053, 'Meteor Fall', 1, 0),
(11, 90021, 'Fallen Down', 1, 1), (11, 90054, 'Creation', 1, 1), (11, 90055, 'Tribute of the Abyss', 1, 1), (11, 90056, 'Wish of the Stars', 1, 1);

-- Optional documentation table for quests / spell tomes / trainers that grant an earned spell.
-- The Lua side reads its own T.QUEST_REWARDS / T.TOMES tables in fg_magic_tiers.lua; mirror entries
-- here so content authors can see which quests/tomes grant which spells.
CREATE TABLE IF NOT EXISTS `fg_earned_spell_source` (
  `SourceType` enum('quest','tome','trainer') NOT NULL,
  `SourceId` int unsigned NOT NULL COMMENT 'quest id, item entry, or creature entry',
  `SpellID` int unsigned NOT NULL,
  `Note` varchar(128) NOT NULL DEFAULT '',
  PRIMARY KEY (`SourceType`, `SourceId`, `SpellID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
