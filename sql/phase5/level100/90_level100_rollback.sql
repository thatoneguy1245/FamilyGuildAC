-- Family Guild Phase 5: undo the level-100 preview and restore the stock WotLK tables.
-- Uses the backups made by 10_level100_apply.sql. Also set AC_MAX_PLAYER_LEVEL back to "80".
SET NAMES utf8mb4;
DELETE FROM `player_xp_for_level`;
INSERT INTO `player_xp_for_level` SELECT * FROM `fg_bak_level100_player_xp_for_level`;
DELETE FROM `player_class_stats`;
INSERT INTO `player_class_stats` SELECT * FROM `fg_bak_level100_player_class_stats`;
-- Drop the backups only after checking the restored tables:
-- DROP TABLE `fg_bak_level100_player_xp_for_level`;
-- DROP TABLE `fg_bak_level100_player_class_stats`;
