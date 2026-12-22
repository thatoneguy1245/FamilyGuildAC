-- Family Guild: Adventurers' Guild Items, Branch NPCs, and Major City Spawns (acore_world)
-- Open Azeroth Alpha 5 compatible: uses verified Map 0 / 1 / 530 / 571 capital interiors.
-- Note: Quel'Thalas (Silvermoon) and Azuremyst (Exodar) moved to Map 0/1 in Open Azeroth;
-- see docs/overlord-guild-features.md for verifying their coordinates before spawning there.
-- Safe to run twice (idempotent). Rollback: 90_rollback_world_overlord_guild.sql
SET NAMES utf8mb4;

-- ============================================================================
-- 1. Custom Items: Adventurer Plate (901001) & Guild Hall Signet (901002)
-- Cloned from Hearthstone (6948) so every schema column matches the live core.
-- BagFamily = 256 allows storage in the Keyring as well as regular bags.
-- spellid_1 = 8690 makes the item right-clickable on 3.3.5a clients; Eluna
-- ITEM_EVENT_ON_USE intercepts and returns false so Hearthstone is never cast.
-- ============================================================================
DELETE FROM `item_template` WHERE `entry` IN (901001, 901002);

CREATE TEMPORARY TABLE `fg_og_items`
SELECT * FROM `item_template` WHERE `entry` = 6948;

UPDATE `fg_og_items` SET
  `entry` = 901001,
  `class` = 15,
  `subclass` = 0,
  `name` = 'Adventurer Plate',
  `displayid` = 39822,
  `Quality` = 3,
  `Flags` = 0,
  `BuyPrice` = 0,
  `SellPrice` = 0,
  `InventoryType` = 0,
  `maxcount` = 1,
  `stackable` = 1,
  `bonding` = 1,
  `description` = 'Use: Inspect your Adventurer Rank, Base Archetype, and Castable Magic Tier. Fits in your keyring.',
  `BagFamily` = 256,
  `spellid_1` = 8690,
  `spelltrigger_1` = 0,
  `spellcharges_1` = 0,
  `spellcooldown_1` = 1000,
  `spellcategory_1` = 0,
  `spellcategorycooldown_1` = -1;

INSERT INTO `item_template` SELECT * FROM `fg_og_items`;

UPDATE `fg_og_items` SET
  `entry` = 901002,
  `name` = 'Family Guild Hall Signet',
  `displayid` = 40826,
  `Quality` = 4,
  `description` = 'Use: Teleport to the private Family Guild Sanctum, or return to your previous location. Fits in your keyring.',
  `BagFamily` = 256,
  `spellcooldown_1` = 3000;

INSERT INTO `item_template` SELECT * FROM `fg_og_items`;
DROP TEMPORARY TABLE `fg_og_items`;

-- ============================================================================
-- 2. Adventurers' Guild Branch NPC Templates (901101 - 901104)
-- Cloned from stock neutral/Dalaran NPCs (28687) so faction & schema match.
-- ============================================================================
DELETE FROM `creature_template` WHERE `entry` BETWEEN 901101 AND 901104;

CREATE TEMPORARY TABLE `fg_og_branch_base`
SELECT * FROM `creature_template` WHERE `entry` = 28687 LIMIT 1;

-- 901101: Adventurers' Guild Receptionist (Gossip + QuestGiver = 3)
CREATE TEMPORARY TABLE `fg_og_n1` SELECT * FROM `fg_og_branch_base`;
UPDATE `fg_og_n1` SET
  `entry` = 901101,
  `name` = 'Adventurers'' Guild Receptionist',
  `subname` = 'Adventurers'' Guild',
  `minlevel` = 80, `maxlevel` = 80,
  `faction` = 35,
  `npcflag` = 3,
  `gossip_menu_id` = 0,
  `ScriptName` = '', `AIName` = '';
INSERT INTO `creature_template` SELECT * FROM `fg_og_n1`;
DROP TEMPORARY TABLE `fg_og_n1`;

-- 901102: Adventurers' Guild Rank Examiner (Gossip + QuestGiver = 3)
CREATE TEMPORARY TABLE `fg_og_n2` SELECT * FROM `fg_og_branch_base`;
UPDATE `fg_og_n2` SET
  `entry` = 901102,
  `name` = 'Adventurers'' Guild Rank Examiner',
  `subname` = 'Plate Promotions',
  `minlevel` = 80, `maxlevel` = 80,
  `faction` = 35,
  `npcflag` = 3,
  `gossip_menu_id` = 0,
  `ScriptName` = '', `AIName` = '';
INSERT INTO `creature_template` SELECT * FROM `fg_og_n2`;
DROP TEMPORARY TABLE `fg_og_n2`;

-- 901103: Adventurers' Guild Branch Quartermaster (Vendor + Repair = 4224)
CREATE TEMPORARY TABLE `fg_og_n3` SELECT * FROM `fg_og_branch_base`;
UPDATE `fg_og_n3` SET
  `entry` = 901103,
  `name` = 'Adventurers'' Guild Quartermaster',
  `subname` = 'Adventurers'' Guild Supplies',
  `minlevel` = 80, `maxlevel` = 80,
  `faction` = 35,
  `npcflag` = 4224,
  `gossip_menu_id` = 0,
  `ScriptName` = '', `AIName` = '';
INSERT INTO `creature_template` SELECT * FROM `fg_og_n3`;
DROP TEMPORARY TABLE `fg_og_n3`;

-- 901104: Adventurers' Guild Tier Archivist (Gossip = 1)
CREATE TEMPORARY TABLE `fg_og_n4` SELECT * FROM `fg_og_branch_base`;
UPDATE `fg_og_n4` SET
  `entry` = 901104,
  `name` = 'Adventurers'' Guild Tier Archivist',
  `subname` = 'Arcane & Martial Lore',
  `minlevel` = 80, `maxlevel` = 80,
  `faction` = 35,
  `npcflag` = 1,
  `gossip_menu_id` = 0,
  `ScriptName` = '', `AIName` = '';
INSERT INTO `creature_template` SELECT * FROM `fg_og_n4`;
DROP TEMPORARY TABLE `fg_og_n4`;

DROP TEMPORARY TABLE `fg_og_branch_base`;

-- Copy model rows if this AzerothCore build uses creature_template_model.
SET @has_ctm = (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'creature_template_model');
SET @q = IF(@has_ctm > 0, 'DELETE FROM creature_template_model WHERE CreatureID BETWEEN 901101 AND 901104', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
SET @q = IF(@has_ctm > 0,
  'INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability)
   SELECT t.new_id, m.Idx, m.CreatureDisplayID, m.DisplayScale, m.Probability
   FROM creature_template_model m
   JOIN (SELECT 901101 AS new_id UNION ALL SELECT 901102 UNION ALL SELECT 901103 UNION ALL SELECT 901104) t
   WHERE m.CreatureID = 28687',
  'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

-- Mirror Bryn Ledger (900012) Adventurers' Guild plate gear onto Branch Quartermaster (901103)
DELETE FROM `npc_vendor` WHERE `entry` = 901103;
INSERT INTO `npc_vendor` (`entry`, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`)
SELECT 901103, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`
FROM `npc_vendor`
WHERE `entry` = 900012;

-- Also stock basic adventurer provisions on 901103 if Bryn Ledger isn't populated yet
INSERT IGNORE INTO `npc_vendor` (`entry`, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`) VALUES
  (901103, 0, 159,   0, 0, 0), -- Refreshing Spring Water
  (901103, 0, 2070,  0, 0, 0), -- Darnassian Bleu
  (901103, 0, 4496,  0, 0, 0); -- Small Brown Pouch

-- ============================================================================
-- 3. Major City Adventurers' Guild Branch Spawns (guids 9010101 - 9010132)
-- Dedicated interior/hall spots in 8 major capitals (Map 0, 1, 530, 571).
-- Strictly public city branches, completely separate from Private Guild Hall.
-- ============================================================================
SET @c = (SELECT COLUMN_NAME FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'creature' AND COLUMN_NAME IN ('id', 'id1') LIMIT 1);

SET @q = CONCAT('DELETE FROM creature WHERE guid BETWEEN 9010101 AND 9010132 OR ', @c, ' BETWEEN 901101 AND 901104');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

SET @q = CONCAT('INSERT INTO creature (guid, ', @c, ', map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, MovementType) VALUES
  -- Stormwind City (Map 0): Visitor''s Center / Trade District Hall
  (9010101, 901101, 0, 1, 1, -8895.5, 680.5, 96.25, 5.40, 300, 0),
  (9010102, 901102, 0, 1, 1, -8898.0, 683.0, 96.25, 5.40, 300, 0),
  (9010103, 901103, 0, 1, 1, -8893.0, 678.0, 96.25, 5.40, 300, 0),
  (9010104, 901104, 0, 1, 1, -8900.5, 685.5, 96.25, 5.40, 300, 0),

  -- Ironforge (Map 0): Hall of Explorers
  (9010105, 901101, 0, 1, 1, -4817.0, -974.0, 464.71, 2.30, 300, 0),
  (9010106, 901102, 0, 1, 1, -4820.0, -977.0, 464.71, 2.30, 300, 0),
  (9010107, 901103, 0, 1, 1, -4814.0, -971.0, 464.71, 2.30, 300, 0),
  (9010108, 901104, 0, 1, 1, -4823.0, -980.0, 464.71, 2.30, 300, 0),

  -- Darnassus (Map 1): Tradesmen''s Terrace Hall
  (9010109, 901101, 1, 1, 1, 9949.5, 2608.0, 1316.20, 4.00, 300, 0),
  (9010110, 901102, 1, 1, 1, 9952.5, 2610.5, 1316.20, 4.00, 300, 0),
  (9010111, 901103, 1, 1, 1, 9946.5, 2605.5, 1316.20, 4.00, 300, 0),
  (9010112, 901104, 1, 1, 1, 9955.5, 2613.0, 1316.20, 4.00, 300, 0),

  -- Orgrimmar (Map 1): Hall of the Brave (Valley of Strength)
  (9010113, 901101, 1, 1, 1, 1605.0, -4380.0, 12.60, 3.10, 300, 0),
  (9010114, 901102, 1, 1, 1, 1605.0, -4383.5, 12.60, 3.10, 300, 0),
  (9010115, 901103, 1, 1, 1, 1605.0, -4376.5, 12.60, 3.10, 300, 0),
  (9010116, 901104, 1, 1, 1, 1608.0, -4380.0, 12.60, 3.10, 300, 0),

  -- Thunder Bluff (Map 1): Lower Rise Central Hall
  (9010117, 901101, 1, 1, 1, -1282.5, 143.5, 131.05, 4.70, 300, 0),
  (9010118, 901102, 1, 1, 1, -1285.5, 143.5, 131.05, 4.70, 300, 0),
  (9010119, 901103, 1, 1, 1, -1279.5, 143.5, 131.05, 4.70, 300, 0),
  (9010120, 901104, 1, 1, 1, -1282.5, 146.5, 131.05, 4.70, 300, 0),

  -- Undercity (Map 0): Trade Quarter Inner Ring
  (9010121, 901101, 0, 1, 1, 1603.5, 240.0, -52.15, 0.00, 300, 0),
  (9010122, 901102, 0, 1, 1, 1603.5, 243.0, -52.15, 0.00, 300, 0),
  (9010123, 901103, 0, 1, 1, 1603.5, 237.0, -52.15, 0.00, 300, 0),
  (9010124, 901104, 0, 1, 1, 1606.5, 240.0, -52.15, 0.00, 300, 0),

  -- Shattrath City (Map 530): Terrace of Light
  (9010125, 901101, 530, 1, 1, -1863.0, 5429.0, -12.42, 1.50, 300, 0),
  (9010126, 901102, 530, 1, 1, -1866.0, 5429.0, -12.42, 1.50, 300, 0),
  (9010127, 901103, 530, 1, 1, -1860.0, 5429.0, -12.42, 1.50, 300, 0),
  (9010128, 901104, 530, 1, 1, -1863.0, 5426.0, -12.42, 1.50, 300, 0),

  -- Dalaran (Map 571): Legerdemain Lounge (Adventurers'' Guild HQ)
  (9010129, 901101, 571, 1, 1, 5839.0, 635.0, 647.60, 5.40, 300, 0),
  (9010130, 901102, 571, 1, 1, 5836.5, 633.0, 647.60, 5.40, 300, 0),
  (9010131, 901103, 571, 1, 1, 5841.5, 637.0, 647.60, 5.40, 300, 0),
  (9010132, 901104, 571, 1, 1, 5845.5, 630.5, 647.60, 1.05, 300, 0)');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
