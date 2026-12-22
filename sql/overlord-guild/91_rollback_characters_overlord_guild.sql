-- Rollback: Overlord / Adventurers' Guild Features (acore_characters)
-- Safe to run twice (idempotent).
SET NAMES utf8mb4;

DROP TABLE IF EXISTS `fg_guildhall_return`;
DROP TABLE IF EXISTS `fg_adventurer_progress`;
DROP TABLE IF EXISTS `fg_character_archetype`;
