-- Family Guild: Overlord / Adventurers' Guild Features (acore_characters)
-- Tracks each character's Base Archetype, Adventurer Plate Rank & Bounties, and
-- Private Family Guild Hall return coordinates.
-- Safe to run twice (idempotent). Rollback: 91_rollback_characters_overlord_guild.sql
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS `fg_character_archetype` (
  `guid` INT UNSIGNED NOT NULL COMMENT 'characters.guid',
  `archetype` VARCHAR(16) NOT NULL DEFAULT 'MYSTIC' COMMENT 'MYSTIC, VANGUARD, SKIRMISHER, RUNEBLADE',
  `locked_override` TINYINT(1) UNSIGNED NOT NULL DEFAULT 0 COMMENT '0 = auto-defaulted from class power bar, 1 = player chosen',
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`guid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `fg_adventurer_progress` (
  `guid` INT UNSIGNED NOT NULL COMMENT 'characters.guid',
  `rank_index` TINYINT UNSIGNED NOT NULL DEFAULT 1 COMMENT '1=Copper, 2=Iron, 3=Silver, 4=Gold, 5=Platinum, 6=Mithril, 7=Orichalcum, 8=Adamantite',
  `bounties_completed` INT UNSIGNED NOT NULL DEFAULT 0,
  `promoted_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`guid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `fg_guildhall_return` (
  `guid` INT UNSIGNED NOT NULL COMMENT 'characters.guid',
  `map` INT UNSIGNED NOT NULL,
  `x` FLOAT NOT NULL,
  `y` FLOAT NOT NULL,
  `z` FLOAT NOT NULL,
  `o` FLOAT NOT NULL DEFAULT 0,
  `saved_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`guid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
