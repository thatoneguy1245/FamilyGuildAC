-- Rollback for sql/custom/31_boss_spells.sql (Boss & NPC Spells for Players, 90070-90085).
-- Only touches the boss-spell ID range; Pack 1/2 and Phase 3/Bard spells are left alone.
-- Safe to run twice.
DELETE FROM `spell_bonus_data` WHERE `entry` BETWEEN 90070 AND 90085;
DELETE FROM `spell_dbc` WHERE `ID` BETWEEN 90070 AND 90085;
