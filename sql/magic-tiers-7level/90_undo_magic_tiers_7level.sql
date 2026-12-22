-- Undo the every-7-levels world changes: restore the Phase 5 prototype tier rows and drop the
-- Earned column and the source table.
SET NAMES utf8mb4;
DROP TABLE IF EXISTS `fg_earned_spell_source`;
SET @has_earned = (SELECT COUNT(*) FROM information_schema.columns
  WHERE table_schema = DATABASE() AND table_name = 'fg_magic_tier_spell' AND column_name = 'Earned');
SET @q = IF(@has_earned > 0, 'ALTER TABLE `fg_magic_tier_spell` DROP COLUMN `Earned`', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
DELETE FROM `fg_magic_tier`;
INSERT INTO `fg_magic_tier` (`Tier`, `Name`, `MinLevel`, `MaxLevel`, `TabletopSpellLevels`) VALUES
(1, 'Tier 1', 1, 4, '0-1'), (2, 'Tier 2', 5, 9, '1-2'), (3, 'Tier 3', 10, 16, '2-3'),
(4, 'Tier 4', 17, 23, '3-4'), (5, 'Tier 5', 24, 30, '4-5'), (6, 'Tier 6', 31, 37, '5-6'),
(7, 'Tier 7', 38, 46, '6-7'), (8, 'Tier 8', 47, 56, '7-8'), (9, 'Tier 9', 57, 69, '8-9'),
(10, 'Tier 10', 70, 89, '9'), (11, 'Super-Tier', 90, 100, 'epic');
DELETE FROM `fg_magic_tier_spell` WHERE `Custom` = 1;
-- Then re-run sql/phase5/magic-tiers/10_magic_tiers.sql to restore the prototype spell rows
-- (that file is safe to run twice and also restores Archivist Pell).
