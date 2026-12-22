-- Family Guild: Separate Private Family Guild Hall ("The Family Sanctum") (acore_world)
-- Strictly separate from the public city Adventurers' Guild branches!
-- Located on private GM Island sanctuary (Map 1, 16222.1, 16252.1, 12.59),
-- reachable ONLY via the Family Guild Hall Signet (901002) or #guildhall command.
-- Safe to run twice (idempotent). Rollback: 90_rollback_world_overlord_guild.sql
SET NAMES utf8mb4;

-- ============================================================================
-- 1. Private Guild Hall NPC Templates (901201 - 901205)
-- ============================================================================
DELETE FROM `creature_template` WHERE `entry` BETWEEN 901201 AND 901205;

CREATE TEMPORARY TABLE `fg_og_hall_base`
SELECT * FROM `creature_template` WHERE `entry` = 28687 LIMIT 1;

-- 901201: Steward Aldous <Family Guild Steward> (Gossip = 1)
CREATE TEMPORARY TABLE `fg_og_h1` SELECT * FROM `fg_og_hall_base`;
UPDATE `fg_og_h1` SET
  `entry` = 901201,
  `name` = 'Steward Aldous',
  `subname` = 'Family Guild Steward',
  `minlevel` = 80, `maxlevel` = 80,
  `faction` = 35,
  `npcflag` = 1,
  `gossip_menu_id` = 0,
  `ScriptName` = '', `AIName` = '';
INSERT INTO `creature_template` SELECT * FROM `fg_og_h1`;
DROP TEMPORARY TABLE `fg_og_h1`;

-- 901202: Vaultkeeper Maren <Family Guild Banker> (Banker = 131072)
CREATE TEMPORARY TABLE `fg_og_h2` SELECT * FROM `fg_og_hall_base`;
UPDATE `fg_og_h2` SET
  `entry` = 901202,
  `name` = 'Vaultkeeper Maren',
  `subname` = 'Family Guild Banker',
  `minlevel` = 80, `maxlevel` = 80,
  `faction` = 35,
  `npcflag` = 131072,
  `gossip_menu_id` = 0,
  `ScriptName` = '', `AIName` = '';
INSERT INTO `creature_template` SELECT * FROM `fg_og_h2`;
DROP TEMPORARY TABLE `fg_og_h2`;

-- 901203: Purveyor Orin <Family Guild Provisions> (Vendor + Repair = 4224)
CREATE TEMPORARY TABLE `fg_og_h3` SELECT * FROM `fg_og_hall_base`;
UPDATE `fg_og_h3` SET
  `entry` = 901203,
  `name` = 'Purveyor Orin',
  `subname` = 'Family Guild Provisions',
  `minlevel` = 80, `maxlevel` = 80,
  `faction` = 35,
  `npcflag` = 4224,
  `gossip_menu_id` = 0,
  `ScriptName` = '', `AIName` = '';
INSERT INTO `creature_template` SELECT * FROM `fg_og_h3`;
DROP TEMPORARY TABLE `fg_og_h3`;

-- 901204: Seamstress Lyra <Wardrobe & Transmog Attendant> (Gossip = 1)
CREATE TEMPORARY TABLE `fg_og_h4` SELECT * FROM `fg_og_hall_base`;
UPDATE `fg_og_h4` SET
  `entry` = 901204,
  `name` = 'Seamstress Lyra',
  `subname` = 'Wardrobe & Transmog Attendant',
  `minlevel` = 80, `maxlevel` = 80,
  `faction` = 35,
  `npcflag` = 1,
  `gossip_menu_id` = 0,
  `ScriptName` = '', `AIName` = '';
INSERT INTO `creature_template` SELECT * FROM `fg_og_h4`;
DROP TEMPORARY TABLE `fg_og_h4`;

-- 901205: Master Kaelen <Sanctuary Arms & Arcane Trainer> (Gossip = 1)
CREATE TEMPORARY TABLE `fg_og_h5` SELECT * FROM `fg_og_hall_base`;
UPDATE `fg_og_h5` SET
  `entry` = 901205,
  `name` = 'Master Kaelen',
  `subname` = 'Sanctuary Arms & Arcane Trainer',
  `minlevel` = 80, `maxlevel` = 80,
  `faction` = 35,
  `npcflag` = 1,
  `gossip_menu_id` = 0,
  `ScriptName` = '', `AIName` = '';
INSERT INTO `creature_template` SELECT * FROM `fg_og_h5`;
DROP TEMPORARY TABLE `fg_og_h5`;

DROP TEMPORARY TABLE `fg_og_hall_base`;

-- Copy model rows if creature_template_model exists.
SET @has_ctm = (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'creature_template_model');
SET @q = IF(@has_ctm > 0, 'DELETE FROM creature_template_model WHERE CreatureID BETWEEN 901201 AND 901205', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
SET @q = IF(@has_ctm > 0,
  'INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability)
   SELECT t.new_id, m.Idx, m.CreatureDisplayID, m.DisplayScale, m.Probability
   FROM creature_template_model m
   JOIN (SELECT 901201 AS new_id UNION ALL SELECT 901202 UNION ALL SELECT 901203 UNION ALL SELECT 901204 UNION ALL SELECT 901205) t
   WHERE m.CreatureID = 28687',
  'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

-- Provisions stock for Purveyor Orin (901203)
DELETE FROM `npc_vendor` WHERE `entry` = 901203;
INSERT INTO `npc_vendor` (`entry`, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`) VALUES
  (901203, 0, 159,   0, 0, 0), -- Refreshing Spring Water
  (901203, 0, 1179,  0, 0, 0), -- Ice Cold Milk
  (901203, 0, 1645,  0, 0, 0), -- Moonberry Juice
  (901203, 0, 27860, 0, 0, 0), -- Purified Draenic Water
  (901203, 0, 33445, 0, 0, 0), -- Honeymint Tea
  (901203, 0, 2070,  0, 0, 0), -- Darnassian Bleu
  (901203, 0, 33449, 0, 0, 0), -- Crusty Flatbread
  (901203, 0, 4496,  0, 0, 0), -- Small Brown Pouch
  (901203, 0, 4500,  0, 0, 0); -- Traveler's Backpack

-- ============================================================================
-- 2. Private Family Guild Hall Spawns (Map 1 - GM Island Sanctum)
-- Entry teleport lands at (16222.1, 16252.1, 12.59, 1.57) facing the hall.
-- ============================================================================
SET @c = (SELECT COLUMN_NAME FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'creature' AND COLUMN_NAME IN ('id', 'id1') LIMIT 1);

SET @q = CONCAT('DELETE FROM creature WHERE guid BETWEEN 9010201 AND 9010210 OR ', @c, ' BETWEEN 901201 AND 901205');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

SET @q = CONCAT('INSERT INTO creature (guid, ', @c, ', map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, MovementType) VALUES
  (9010201, 901201, 1, 1, 1, 16222.5, 16258.0, 13.15, 4.71, 300, 0), -- Steward Aldous (center greeting)
  (9010202, 901202, 1, 1, 1, 16217.5, 16260.0, 13.15, 5.50, 300, 0), -- Vaultkeeper Maren (Banker)
  (9010203, 901203, 1, 1, 1, 16227.5, 16260.0, 13.15, 3.90, 300, 0), -- Purveyor Orin (Vendor/Repair)
  (9010204, 901204, 1, 1, 1, 16216.0, 16265.0, 13.15, 5.90, 300, 0), -- Seamstress Lyra (Transmog placeholder)
  (9010205, 901205, 1, 1, 1, 16229.0, 16265.0, 13.15, 3.50, 300, 0)'); -- Master Kaelen (Trainer placeholder)
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

-- Private Guild Vault (187295) & Mailbox (142094) in the Sanctum courtyard
DELETE FROM `gameobject` WHERE `guid` IN (9010251, 9010252);
INSERT INTO `gameobject`
  (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`, `orientation`,
   `rotation0`, `rotation1`, `rotation2`, `rotation3`, `spawntimesecs`, `animprogress`, `state`)
VALUES
  (9010251, 187295, 1, 1, 1, 16215.5, 16255.0, 12.60, 0.0, 0, 0, 0, 1, 300, 0, 1), -- Guild Vault
  (9010252, 142094, 1, 1, 1, 16229.5, 16255.0, 12.60, 3.1, 0, 0, 0, 1, 300, 0, 1); -- Mailbox
