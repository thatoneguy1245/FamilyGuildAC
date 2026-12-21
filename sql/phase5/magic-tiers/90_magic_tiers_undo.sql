-- Removes the Magic Tiers prototype (Archivist NPC, its spawn, and the fg_* tables).
SET NAMES utf8mb4;
SET @c = (SELECT COLUMN_NAME FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'creature' AND COLUMN_NAME IN ('id', 'id1') LIMIT 1);
SET @q = CONCAT('DELETE FROM creature WHERE guid = 9000014 OR ', @c, ' = 900014');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
SET @has_ctm = (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'creature_template_model');
SET @q = IF(@has_ctm > 0, 'DELETE FROM creature_template_model WHERE CreatureID = 900014', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
DELETE FROM `creature_template` WHERE `entry` = 900014;
DROP TABLE IF EXISTS `fg_magic_tier_spell`;
DROP TABLE IF EXISTS `fg_magic_tier`;
