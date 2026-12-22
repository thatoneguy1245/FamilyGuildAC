-- Rollback: Overlord / Adventurers' Guild Features (acore_world)
-- Safe to run twice (idempotent).
SET NAMES utf8mb4;

SET @c = (SELECT COLUMN_NAME FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'creature' AND COLUMN_NAME IN ('id', 'id1') LIMIT 1);

SET @q = CONCAT('DELETE FROM creature WHERE guid BETWEEN 9010101 AND 9010210 OR ', @c, ' BETWEEN 901101 AND 901104 OR ', @c, ' BETWEEN 901201 AND 901205');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

DELETE FROM `gameobject` WHERE `guid` IN (9010251, 9010252);

DELETE FROM `creature_queststarter` WHERE `quest` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313) OR `id` IN (901101, 901102);
DELETE FROM `creature_questender`   WHERE `quest` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313) OR `id` IN (901101, 901102);

DELETE FROM `quest_template`       WHERE `ID` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313);
DELETE FROM `quest_template_addon` WHERE `ID` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313);
DELETE FROM `quest_offer_reward`   WHERE `ID` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313);
DELETE FROM `quest_request_items`  WHERE `ID` IN (901310, 901311, 901312, 901313);

DELETE FROM `npc_vendor` WHERE `entry` IN (901103, 901203);

SET @has_ctm = (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'creature_template_model');
SET @q = IF(@has_ctm > 0, 'DELETE FROM creature_template_model WHERE CreatureID BETWEEN 901101 AND 901104 OR CreatureID BETWEEN 901201 AND 901205', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

DELETE FROM `creature_template` WHERE `entry` BETWEEN 901101 AND 901104 OR `entry` BETWEEN 901201 AND 901205;
DELETE FROM `item_template`     WHERE `entry` IN (901001, 901002);
