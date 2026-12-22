-- Removes everything added by sql/phase5/adventurers-guild/ (quests 900005, 900102-900105, critters 900051-900053,
-- gear 900241-900354 and trinkets 900214/900234). Leaves the earlier Copper/Iron gear and quests alone.
-- If you changed scripts/lua/familyguild/fg_plates.lua, restore it from git as well.
SET NAMES utf8mb4;
SET @c = (SELECT COLUMN_NAME FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'creature' AND COLUMN_NAME IN ('id', 'id1') LIMIT 1);
SET @q = CONCAT('DELETE FROM creature WHERE guid BETWEEN 9000051 AND 9000074 OR ', @c, ' IN (900051, 900052, 900053)');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
SET @has_ctm = (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'creature_template_model');
SET @q = IF(@has_ctm > 0, 'DELETE FROM creature_template_model WHERE CreatureID IN (900051, 900052, 900053)', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
DELETE FROM creature_template WHERE entry IN (900051, 900052, 900053);

DELETE FROM gameobject_queststarter WHERE quest IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM creature_queststarter   WHERE quest IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM creature_questender     WHERE quest IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM quest_request_items     WHERE ID IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM quest_offer_reward      WHERE ID IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM quest_template_addon    WHERE ID IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM quest_template          WHERE ID IN (900005, 900102, 900103, 900104, 900105);

DELETE FROM conditions WHERE SourceTypeOrReferenceId = 23 AND SourceGroup = 900012
  AND (SourceEntry BETWEEN 900241 AND 900354 OR SourceEntry IN (900214, 900234));
DELETE FROM npc_vendor WHERE entry = 900012
  AND (item BETWEEN 900241 AND 900354 OR item IN (900214, 900234));
DELETE FROM item_template WHERE entry BETWEEN 900241 AND 900354 OR entry IN (900214, 900234);
