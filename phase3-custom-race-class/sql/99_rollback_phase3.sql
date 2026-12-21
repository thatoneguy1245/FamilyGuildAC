-- Family Guild Phase 3: Full Rollback SQL (Duskborn ID 12 + Runecaster ID 10)
-- Safe to run on acore_world to revert all Phase 3 database changes.

DELETE FROM `playercreateinfo` WHERE `race` = 12 OR `class` = 10;
DELETE FROM `playercreateinfo` WHERE (`race`, `class`) IN ((1, 3), (1, 7), (1, 11), (2, 2), (2, 5), (2, 8), (2, 11), (3, 7), (3, 8), (3, 9), (3, 11), (4, 2), (4, 7), (4, 8), (4, 9), (5, 2), (5, 3), (5, 7), (5, 11), (6, 2), (6, 4), (6, 5), (6, 8), (6, 9), (7, 2), (7, 3), (7, 5), (7, 7), (7, 11), (8, 2), (8, 9), (8, 11), (10, 1), (10, 7), (10, 11), (11, 4), (11, 9), (11, 11));
DELETE FROM `playercreateinfo_spell_custom` WHERE `racemask` = 2048 OR `classmask` = 512;
DELETE FROM `playercreateinfo_item` WHERE `race` = 12 OR `class` = 10;
DELETE FROM `playercreateinfo_action` WHERE `race` = 12 OR `class` = 10;
DELETE FROM `playercreateinfo_action` WHERE (`race`, `class`) IN ((1, 3), (1, 7), (1, 11), (2, 2), (2, 5), (2, 8), (2, 11), (3, 7), (3, 8), (3, 9), (3, 11), (4, 2), (4, 7), (4, 8), (4, 9), (5, 2), (5, 3), (5, 7), (5, 11), (6, 2), (6, 4), (6, 5), (6, 8), (6, 9), (7, 2), (7, 3), (7, 5), (7, 7), (7, 11), (8, 2), (8, 9), (8, 11), (10, 1), (10, 7), (10, 11), (11, 4), (11, 9), (11, 11));
DELETE FROM `playercreateinfo_skills` WHERE `raceMask` = 2048 OR `classMask` = 512;
DELETE FROM `spell_dbc` WHERE `ID` IN (90101, 90102, 90110, 90111, 90112, 90113);

-- Run the pair matching your AzerothCore schema:
-- Modern AzerothCore:
DELETE FROM `player_race_stats` WHERE `Race` = 12;
DELETE FROM `player_class_stats` WHERE `Class` = 10;


-- Restore race-limited class weapon skill masks (only if the backup table exists):
UPDATE `playercreateinfo_skills` s JOIN `fg_phase3_skill_backup` b ON s.`classMask` = b.`classMask` AND s.`skill` = b.`skill` SET s.`raceMask` = b.`raceMask`;
DROP TABLE IF EXISTS `fg_phase3_skill_backup`;

-- Legacy AzerothCore (uncomment if your server uses player_levelstats/player_classlevelstats):
-- DELETE FROM `player_levelstats` WHERE `race` = 12 OR `class` = 10;
-- DELETE FROM `player_classlevelstats` WHERE `class` = 10;
