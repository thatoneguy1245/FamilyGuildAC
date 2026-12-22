-- Family Guild Phase 5: Adventurers' Guild quest chain, Copper field contract through Gold.
--
--   900005 [Copper] Road Work in the Underbelly   Job Board 900100 -> Halric Stone 900011   (after 900004)
--   900102 [Silver] Plate Promotion              Halric -> Halric                          (level 20, after 900101)
--   900103 [Silver] The Underbelly Watch          Job Board -> Halric                       (after 900102)
--   900104 [Gold] Plate Promotion                Halric -> Halric                          (level 30, after 900103)
--   900105 [Gold] Lamplighters of the Underbelly Job Board -> Halric                       (after 900104)
--
-- Field quests use new critters in the Dalaran Underbelly / sewers (map 571, reachable from the city),
-- placed on spots where stock Underbelly Rats already stand, so they are on solid ground:
--   900051 Underbelly Prowler (level 3-4), 900052 Underbelly Lurker (level 19-20),
--   900053 Underbelly Lamp-Thief (level 29-30).
-- Needs sql/custom/05_quest_900004.sql and 10_adventurers_guild_npcs_iron_quest.sql first.
-- Safe to run twice. Undo: 90_adventurers_guild_content_undo.sql
SET NAMES utf8mb4;

-- ---------------------------------------------------------------- critters
DELETE FROM creature_template WHERE entry IN (900051, 900052, 900053);
CREATE TEMPORARY TABLE fg_mob SELECT * FROM creature_template WHERE entry = 113; -- Stonetusk Boar: plain hostile beast
CREATE TEMPORARY TABLE fg_mob2 SELECT * FROM fg_mob;
CREATE TEMPORARY TABLE fg_mob3 SELECT * FROM fg_mob;
UPDATE fg_mob  SET entry = 900051, name = 'Underbelly Prowler', minlevel = 3,  maxlevel = 4,  faction = 14,
  HealthModifier = 0.8, DamageModifier = 0.6, mingold = 0, maxgold = 0, lootid = 0, pickpocketloot = 0, skinloot = 0, ScriptName = '';
UPDATE fg_mob2 SET entry = 900052, name = 'Underbelly Lurker', minlevel = 19, maxlevel = 20, faction = 14,
  HealthModifier = 1.0, DamageModifier = 0.9, mingold = 0, maxgold = 0, lootid = 0, pickpocketloot = 0, skinloot = 0, ScriptName = '';
UPDATE fg_mob3 SET entry = 900053, name = 'Underbelly Lamp-Thief', minlevel = 29, maxlevel = 30, faction = 14,
  HealthModifier = 1.1, DamageModifier = 1.0, mingold = 0, maxgold = 0, lootid = 0, pickpocketloot = 0, skinloot = 0, ScriptName = '';
INSERT INTO creature_template SELECT * FROM fg_mob;
INSERT INTO creature_template SELECT * FROM fg_mob2;
INSERT INTO creature_template SELECT * FROM fg_mob3;
DROP TEMPORARY TABLE fg_mob; DROP TEMPORARY TABLE fg_mob2; DROP TEMPORARY TABLE fg_mob3;

-- models: sewer rats for Copper, sewer frogs for Silver, sewer turtles for Gold
SET @has_ctm = (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'creature_template_model');
SET @q = IF(@has_ctm > 0, 'DELETE FROM creature_template_model WHERE CreatureID IN (900051, 900052, 900053)', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
SET @q = IF(@has_ctm > 0, 'INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability) SELECT CASE CreatureID WHEN 32428 THEN 900051 WHEN 32470 THEN 900052 ELSE 900053 END, 0, MIN(CreatureDisplayID), 1, 1 FROM creature_template_model WHERE CreatureID IN (32428, 32470, 30095) GROUP BY CreatureID', 'DO 0');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

-- spawns (guid 9000051-9000074)
SET @c = (SELECT COLUMN_NAME FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'creature' AND COLUMN_NAME IN ('id', 'id1') LIMIT 1);
SET @q = CONCAT('DELETE FROM creature WHERE guid BETWEEN 9000051 AND 9000074 OR ', @c, ' IN (900051, 900052, 900053)');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;
SET @q = CONCAT('INSERT INTO creature (guid, ', @c, ', map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType) VALUES ',
  -- Copper: Underbelly Prowlers
  '(9000051, 900051, 571, 1, 1, 5778.37, 646.44, 609.24, 5.17, 120, 3, 1),',
  '(9000052, 900051, 571, 1, 1, 5781.72, 642.82, 609.24, 2.71, 120, 3, 1),',
  '(9000053, 900051, 571, 1, 1, 5860.33, 704.54, 609.41, 5.42, 120, 3, 1),',
  '(9000054, 900051, 571, 1, 1, 5780.06, 589.05, 609.43, 2.10, 120, 3, 1),',
  '(9000055, 900051, 571, 1, 1, 5932.64, 560.92, 609.77, 5.61, 120, 3, 1),',
  '(9000056, 900051, 571, 1, 1, 5720.04, 584.59, 618.60, 1.30, 120, 3, 1),',
  '(9000057, 900051, 571, 1, 1, 5706.43, 599.21, 618.61, 4.15, 120, 3, 1),',
  '(9000058, 900051, 571, 1, 1, 5715.99, 577.96, 618.70, 0.93, 120, 3, 1),',
  '(9000059, 900051, 571, 1, 1, 5717.29, 604.72, 618.70, 2.76, 120, 3, 1),',
  '(9000060, 900051, 571, 1, 1, 5812.51, 725.54, 624.44, 2.10, 120, 3, 1),',
  -- Silver: Underbelly Lurkers
  '(9000061, 900052, 571, 1, 1, 5780.42, 646.00, 609.24, 4.36, 120, 3, 1),',
  '(9000062, 900052, 571, 1, 1, 5781.85, 644.57, 609.24, 3.47, 120, 3, 1),',
  '(9000063, 900052, 571, 1, 1, 5857.0, 702.0, 609.41, 5.42, 120, 3, 1),',
  '(9000064, 900052, 571, 1, 1, 5783.0, 591.0, 609.43, 2.10, 120, 3, 1),',
  '(9000065, 900052, 571, 1, 1, 5930.0, 563.5, 609.77, 5.61, 120, 3, 1),',
  '(9000066, 900052, 571, 1, 1, 5718.35, 581.51, 618.70, 0.68, 120, 3, 1),',
  '(9000067, 900052, 571, 1, 1, 5705.67, 598.21, 618.70, 4.22, 120, 3, 1),',
  '(9000068, 900052, 571, 1, 1, 5712.13, 593.81, 618.70, 6.25, 120, 3, 1),',
  -- Gold: Underbelly Lamp-Thieves
  '(9000069, 900053, 571, 1, 1, 5781.9, 644.6, 609.24, 3.47, 180, 3, 1),',
  '(9000070, 900053, 571, 1, 1, 5863.0, 706.5, 609.41, 5.42, 180, 3, 1),',
  '(9000071, 900053, 571, 1, 1, 5777.0, 587.0, 609.43, 2.10, 180, 3, 1),',
  '(9000072, 900053, 571, 1, 1, 5935.0, 558.5, 609.77, 5.61, 180, 3, 1),',
  '(9000073, 900053, 571, 1, 1, 5720.13, 581.30, 618.70, 6.09, 180, 3, 1),',
  '(9000074, 900053, 571, 1, 1, 5716.14, 592.56, 618.70, 0.36, 180, 3, 1)');
PREPARE s FROM @q; EXECUTE s; DEALLOCATE PREPARE s;

-- ---------------------------------------------------------------- quests
DELETE FROM quest_template       WHERE ID IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM quest_template_addon WHERE ID IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM quest_request_items  WHERE ID IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM quest_offer_reward   WHERE ID IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM gameobject_queststarter WHERE quest IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM creature_queststarter   WHERE quest IN (900005, 900102, 900103, 900104, 900105);
DELETE FROM creature_questender     WHERE quest IN (900005, 900102, 900103, 900104, 900105);

INSERT INTO quest_template
  (ID, QuestType, QuestLevel, MinLevel, QuestSortID, RewardXPDifficulty, RewardMoney, Flags,
   RequiredNpcOrGo1, RequiredNpcOrGoCount1,
   LogTitle, LogDescription, QuestDescription, AreaDescription, QuestCompletionLog,
   ObjectiveText1, ObjectiveText2, ObjectiveText3, ObjectiveText4, VerifiedBuild)
VALUES
  (900005, 2, 4, 2, 4395, 5, 150, 0, 900051, 8,
   '[Copper] Road Work in the Underbelly',
   'Clear 8 Underbelly Prowlers from the roads under Dalaran, then report to Halric Stone in the Legerdemain Lounge.',
   'The guild keeps the roads safe, $n, even the damp ones under the city. Prowlers have moved into the Underbelly and the sewers, and they snap at anyone carrying lamp oil down there.$B$BGo down into the Underbelly, clear 8 Underbelly Prowlers, and come back to me. Take a friend along if you like.',
   '', 'Return to Halric Stone in the Legerdemain Lounge.', '', '', '', '', 0),
  (900102, 2, 20, 20, 4395, 0, 5000, 0, 0, 0,
   '[Silver] Plate Promotion',
   'Speak with Halric Stone to receive your Silver plate.',
   'You have worn the Iron plate well, $n. Silver plates are trusted with harder contracts and with guiding newer members. Take this Silver plate and wear it with pride. Bryn Ledger will now sell you Silver gear.',
   '', 'Return to Halric Stone.', '', '', '', '', 0),
  (900103, 2, 22, 20, 4395, 6, 15000, 0, 900052, 10,
   '[Silver] The Underbelly Watch',
   'Defeat 10 Underbelly Lurkers in the Dalaran Underbelly, then report to Halric Stone in the Legerdemain Lounge.',
   'A Silver plate stands watch where Copper plates cannot, $n. Bigger lurkers have crept into the Underbelly, and the lamp-lighters are afraid to go down alone.$B$BDefeat 10 Underbelly Lurkers, then report back to me.',
   '', 'Return to Halric Stone in the Legerdemain Lounge.', '', '', '', '', 0),
  (900104, 2, 30, 30, 4395, 0, 20000, 0, 0, 0,
   '[Gold] Plate Promotion',
   'Speak with Halric Stone to receive your Gold plate.',
   'Few members reach Gold, $n. A Gold plate leads others and speaks for the guild. Take this Gold plate and wear it with pride. Bryn Ledger will now sell you Gold gear, and higher plates later on.',
   '', 'Return to Halric Stone.', '', '', '', '', 0),
  (900105, 2, 32, 30, 4395, 6, 40000, 0, 900053, 8,
   '[Gold] Lamplighters of the Underbelly',
   'Defeat 8 Underbelly Lamp-Thieves in the Dalaran Underbelly, then report to Halric Stone in the Legerdemain Lounge.',
   'Someone has been stealing the guild lanterns from the Underbelly roads, $n. The Lamp-Thieves hide in the sewers and sell the lamps for parts.$B$BDefeat 8 Underbelly Lamp-Thieves so the lamp-lighters can work safely again, then report back to me.',
   '', 'Return to Halric Stone in the Legerdemain Lounge.', '', '', '', '', 0);

INSERT INTO quest_template_addon (ID, PrevQuestID) VALUES
  (900005, 900004), (900102, 900101), (900103, 900102), (900104, 900103), (900105, 900104);

INSERT INTO quest_request_items (ID, EmoteOnComplete, EmoteOnIncomplete, CompletionText, VerifiedBuild) VALUES
  (900005, 1, 1, 'How are the roads under the city, $n?', 0),
  (900102, 1, 1, 'Ready for Silver, $n?', 0),
  (900103, 1, 1, 'Are the lamp-lighters safe to go down again?', 0),
  (900104, 1, 1, 'Ready for Gold, $n?', 0),
  (900105, 1, 1, 'Have the lanterns stopped disappearing?', 0);

INSERT INTO quest_offer_reward (ID, Emote1, RewardText, VerifiedBuild) VALUES
  (900005, 4, 'The roads under the city are clear again. Good field work, $n.', 0),
  (900102, 4, 'Welcome to Silver rank, $n.', 0),
  (900103, 4, 'Ten lurkers gone. The lamp-lighters owe you thanks, $n.', 0),
  (900104, 4, 'Welcome to Gold rank, $n.', 0),
  (900105, 4, 'The lanterns are safe again. Well done, $n. Platinum is the next plate on your road.', 0);

-- Field contracts are posted on the Job Board (900100); promotions are given by Halric.
INSERT INTO gameobject_queststarter (id, quest) VALUES (900100, 900005), (900100, 900103), (900100, 900105);
INSERT INTO creature_queststarter (id, quest) VALUES (900011, 900102), (900011, 900104);
INSERT INTO creature_questender (id, quest) VALUES (900011, 900005), (900011, 900102), (900011, 900103), (900011, 900104), (900011, 900105);
