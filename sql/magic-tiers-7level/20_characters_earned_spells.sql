-- Family Guild: every-7-levels Magic Tiers (characters database acore_characters).
-- Records which EARNED special spells each character has actually earned (from Archivist Pell,
-- a trainer, a quest, or a spell tome). fg_magic_tiers.lua takes back earned stock spells that
-- mod-learn-spells or a class trainer handed out unless the character has a row here.
-- If this table is missing, the Lua script leaves everyone's spells untouched.
-- Safe to run twice. Undo: 91_undo_characters_earned_spells.sql
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS `fg_earned_spell` (
  `guid` int unsigned NOT NULL COMMENT 'characters.guid',
  `spell` int unsigned NOT NULL,
  `source` varchar(32) NOT NULL DEFAULT '' COMMENT 'archivist, tome, quest, trainer, rank, ...',
  `earned_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`guid`, `spell`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
