-- Family Guild Phase 3: Full Rollback SQL (Duskborn ID 12 + Runecaster ID 10)
-- Safe to run on acore_world to revert all Phase 3 database changes.

DELETE FROM `playercreateinfo` WHERE `race` = 12 OR `class` = 10;
DELETE FROM `playercreateinfo_spell_custom` WHERE `racemask` = 2048 OR `classmask` = 512;
DELETE FROM `playercreateinfo_item` WHERE `race` = 12 OR `class` = 10;
DELETE FROM `playercreateinfo_action` WHERE `race` = 12 OR `class` = 10;
DELETE FROM `playercreateinfo_skills` WHERE `raceMask` = 2048 OR `classMask` = 512;
DELETE FROM `spell_dbc` WHERE `ID` IN (90101, 90102, 90110, 90111, 90112, 90113);

-- Run the pair matching your AzerothCore schema:
-- Modern AzerothCore:
DELETE FROM `player_race_stats` WHERE `Race` = 12;
DELETE FROM `player_class_stats` WHERE `Class` = 10;

-- Legacy AzerothCore (uncomment if your server uses player_levelstats/player_classlevelstats):
-- DELETE FROM `player_levelstats` WHERE `race` = 12 OR `class` = 10;
-- DELETE FROM `player_classlevelstats` WHERE `class` = 10;
