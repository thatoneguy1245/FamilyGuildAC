-- Family Guild Phase 3 Rollback (safe, targeted deletes only)
DELETE FROM `playercreateinfo` WHERE `race` IN (12, 9, 13, 15, 16, 19, 22, 23, 24, 25, 26, 27, 14, 17, 18, 20) OR `class` IN (10, 12, 13, 14, 15);
DELETE FROM `playercreateinfo` WHERE (`race`, `class`) IN ((1, 3), (1, 7), (1, 11), (2, 2), (2, 5), (2, 8), (2, 11), (3, 7), (3, 8), (3, 9), (3, 11), (4, 2), (4, 7), (4, 8), (4, 9), (5, 2), (5, 3), (5, 7), (5, 11), (6, 2), (6, 4), (6, 5), (6, 8), (6, 9), (7, 2), (7, 3), (7, 5), (7, 7), (7, 11), (8, 2), (8, 9), (8, 11), (10, 1), (10, 7), (10, 11), (11, 4), (11, 9), (11, 11));
DELETE FROM `playercreateinfo_spell_custom` WHERE `racemask` IN (2048, 256, 4096, 16384, 32768, 262144, 2097152, 4194304, 8388608, 16777216, 33554432, 67108864, 8192, 65536, 131072, 524288) OR `classmask` IN (512, 2048, 4096, 8192, 16384);
DELETE FROM `playercreateinfo_item` WHERE `class` IN (10, 12, 13, 14, 15);
DELETE FROM `playercreateinfo_action` WHERE `race` IN (12, 9, 13, 15, 16, 19, 22, 23, 24, 25, 26, 27, 14, 17, 18, 20) OR `class` IN (10, 12, 13, 14, 15);
DELETE FROM `playercreateinfo_action` WHERE (`race`, `class`) IN ((1, 3), (1, 7), (1, 11), (2, 2), (2, 5), (2, 8), (2, 11), (3, 7), (3, 8), (3, 9), (3, 11), (4, 2), (4, 7), (4, 8), (4, 9), (5, 2), (5, 3), (5, 7), (5, 11), (6, 2), (6, 4), (6, 5), (6, 8), (6, 9), (7, 2), (7, 3), (7, 5), (7, 7), (7, 11), (8, 2), (8, 9), (8, 11), (10, 1), (10, 7), (10, 11), (11, 4), (11, 9), (11, 11));
DELETE FROM `playercreateinfo_skills` WHERE `raceMask` IN (2048, 256, 4096, 16384, 32768, 262144, 2097152, 4194304, 8388608, 16777216, 33554432, 67108864, 8192, 65536, 131072, 524288) OR `classMask` IN (512, 2048, 4096, 8192, 16384);
DELETE FROM `spell_dbc` WHERE `ID` IN (90101, 90102, 90110, 90111, 90112, 90113, 90120, 90121, 90122, 90123, 90124, 90125, 90126, 90127, 90128, 90129, 90130, 90131, 90132, 90133, 90134, 90135, 90136, 90137, 90138, 90139, 90140, 90141, 90142, 90143, 90144, 90145, 90146, 90147, 90148, 90149, 90150, 90151, 90152, 90200, 90201, 90202, 90203, 90204, 90205, 90206, 90207, 90208, 90209, 90210, 90211, 90212, 90213, 90214, 90215, 90216, 90217, 90218, 90219, 90220, 90221, 90222, 90223, 90224, 90225, 90226, 90227, 90230, 90231, 90232, 90233, 90234, 90235, 90236, 90237, 90238, 90239, 90240, 90241, 90242, 90243, 90244, 90245, 90246, 90247, 90248, 90249, 90250, 90251, 90252, 90253, 90254, 90255, 90260, 90261, 90262, 90263, 90264, 90265, 90266, 90267, 90268, 90269, 90270, 90271, 90272, 90273, 90274, 90275, 90276, 90277, 90278, 90279, 90280, 90281, 90282, 90283, 90284, 90285, 90400, 90401, 90402, 90403, 90404, 90405, 90406, 90407, 90408, 90409, 90410, 90411, 90412, 90413, 90414, 90415, 90416, 90417, 90418, 90419, 90420, 90421, 90422, 90423, 90424, 90425, 90426, 90427, 90428, 90429);

-- Modern AzerothCore (comment out if your server uses legacy tables):
DELETE FROM `player_race_stats` WHERE `Race` IN (12, 9, 13, 15, 16, 19, 22, 23, 24, 25, 26, 27, 14, 17, 18, 20);
DELETE FROM `player_class_stats` WHERE `Class` IN (10, 12, 13, 14, 15);

-- Restore race-limited class weapon skill masks (only if the backup table exists):
UPDATE `playercreateinfo_skills` s JOIN `fg_phase3_skill_backup` b ON s.`classMask` = b.`classMask` AND s.`skill` = b.`skill` SET s.`raceMask` = b.`raceMask`;
DROP TABLE IF EXISTS `fg_phase3_skill_backup`;

-- Legacy AzerothCore (uncomment if your server uses player_levelstats/player_classlevelstats):
-- DELETE FROM `player_levelstats` WHERE `race` IN (12, 9, 13, 15, 16, 19, 22, 23, 24, 25, 26, 27, 14, 17, 18, 20) OR `class` IN (10, 12, 13, 14, 15);
-- DELETE FROM `player_classlevelstats` WHERE `class` IN (10, 12, 13, 14, 15);
