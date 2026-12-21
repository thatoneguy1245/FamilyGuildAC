-- Rollback for sql/custom/30_custom_spells.sql (Flare, Overlord Fireball, and Overlord Spell Pack 1).
-- Safe to run twice.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (
  90001, 90002, 90003,
  90010, 90011, 90012, 90013, 90014, 90015,
  90016, 90017, 90018, 90019, 90020, 90021
);
DELETE FROM `spell_dbc` WHERE `ID` IN (
  90001, 90002, 90003,
  90010, 90011, 90012, 90013, 90014, 90015,
  90016, 90017, 90018, 90019, 90020, 90021
);
