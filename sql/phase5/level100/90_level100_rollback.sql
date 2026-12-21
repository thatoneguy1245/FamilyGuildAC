-- Family Guild Phase 5: undo Option A or Option B and restore the stock WotLK tables.
-- Uses the backups made by the option file. Also set AC_MAX_PLAYER_LEVEL back to "80".
-- If an earlier level-100 version was applied before, this restores the STOCK tables,
-- not that earlier version.
SET NAMES utf8mb4;
DELETE FROM `player_xp_for_level`;
INSERT INTO `player_xp_for_level` SELECT * FROM `fg_bak_level100_player_xp_for_level`;
DELETE FROM `player_class_stats`;
INSERT INTO `player_class_stats` SELECT * FROM `fg_bak_level100_player_class_stats`;
-- Drop the backups only after checking the restored tables:
-- DROP TABLE `fg_bak_level100_player_xp_for_level`;
-- DROP TABLE `fg_bak_level100_player_class_stats`;
