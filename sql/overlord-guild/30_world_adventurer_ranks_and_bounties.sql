-- Family Guild: Full 8-Rank Adventurer Plate Promotions & Repeatable Guild Bounties (acore_world)
-- Extends existing Copper/Iron/Silver/Gold (900101, 900102, 900104) with:
--   Platinum (901301, lvl 45), Mithril (901302, lvl 60),
--   Orichalcum (901303, lvl 75), Adamantite (901304, lvl 90)
-- Plus repeatable supply/patrol Guild Bounties (901310 - 901313) offered at every city branch.
-- Safe to run twice (idempotent). Rollback: 90_rollback_world_overlord_guild.sql
SET NAMES utf8mb4;

-- ============================================================================
-- 1. High-Rank Promotion Quests (Platinum -> Mithril -> Orichalcum -> Adamantite)
-- ============================================================================
DELETE FROM `quest_template` WHERE `ID` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313);
DELETE FROM `quest_template_addon` WHERE `ID` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313);
DELETE FROM `quest_offer_reward` WHERE `ID` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313);
DELETE FROM `quest_request_items` WHERE `ID` IN (901310, 901311, 901312, 901313);

INSERT INTO `quest_template`
  (`ID`, `QuestType`, `QuestLevel`, `MinLevel`, `QuestSortID`, `Flags`, `RewardMoney`, `LogTitle`, `LogDescription`, `QuestDescription`, `QuestCompletionLog`)
VALUES
  (901301, 2, 45, 45, 4395, 0, 25000, '[Platinum] Plate Promotion',
   'Speak with an Adventurers'' Guild Rank Examiner or Halric Stone to claim your Platinum plate.',
   'Your deeds across the realm have earned notice, $n. Few adventurers rise past Gold. Accept the Platinum plate of the Adventurers'' Guild.',
   'Return to the Adventurers'' Guild Rank Examiner.'),
  (901302, 2, 60, 60, 4395, 0, 50000, '[Mithril] Plate Promotion',
   'Speak with an Adventurers'' Guild Rank Examiner or Halric Stone to claim your Mithril plate.',
   'Mithril adventurers are the backbone of the Guild, $n. You have proven your mastery and earned the Mithril plate.',
   'Return to the Adventurers'' Guild Rank Examiner.'),
  (901303, 2, 75, 75, 4395, 0, 100000, '[Orichalcum] Plate Promotion',
   'Speak with an Adventurers'' Guild Rank Examiner or Halric Stone to claim your Orichalcum plate.',
   'Only veterans of the highest caliber bear Orichalcum, $n. Step forward and receive the Orichalcum plate.',
   'Return to the Adventurers'' Guild Rank Examiner.'),
  (901304, 2, 90, 90, 4395, 0, 250000, '[Adamantite] Plate Promotion',
   'Speak with an Adventurers'' Guild Rank Examiner or Halric Stone to claim your Adamantite plate.',
   'You stand at the pinnacle of the Adventurers'' Guild, $n. Wear the Adamantite plate — the highest honor of the Adventurers'' Guild.',
   'Return to the Adventurers'' Guild Rank Examiner.');

INSERT INTO `quest_template_addon` (`ID`, `PrevQuestID`) VALUES
  (901301, 900104),
  (901302, 901301),
  (901303, 901302),
  (901304, 901303);

INSERT INTO `quest_offer_reward` (`ID`, `RewardText`) VALUES
  (901301, 'Stand proud, $n. You now bear the Platinum plate of the Adventurers'' Guild.'),
  (901302, 'The Guild salutes you, $n. You are now a Mithril-ranked adventurer.'),
  (901303, 'Legends are forged from such resolve, $n. Welcome to Orichalcum rank.'),
  (901304, 'All branches shall know your name, $n. You have attained Adamantite rank!');

-- ============================================================================
-- 2. Repeatable Adventurers' Guild Bounties (901310 - 901313)
-- Available at every major city branch from Adventurers' Guild Receptionist (901101).
-- SpecialFlags = 1 makes them repeatable; fg_adventurers_guild.lua credits
-- each completion toward the character's bounty counter in acore_characters.
-- ============================================================================
INSERT INTO `quest_template`
  (`ID`, `QuestType`, `QuestLevel`, `MinLevel`, `QuestSortID`, `Flags`, `RewardMoney`,
   `RequiredItemId1`, `RequiredItemCount1`,
   `LogTitle`, `LogDescription`, `QuestDescription`, `QuestCompletionLog`)
VALUES
  (901310, 2, 8, 1, 4395, 0, 1500, 2589, 4,
   '[Bounty] Copper Contract: Bandage & Lantern Wick',
   'Deliver 4 Linen Cloth to any Adventurers'' Guild Receptionist to complete a Copper Guild Bounty.',
   'Our city branches are running low on lantern wicks and field bandages, $n. Bring 4 Linen Cloth to any Adventurers'' Guild Receptionist to earn coin and Guild bounty credit.',
   'Return to any Adventurers'' Guild Receptionist.'),
  (901311, 2, 20, 10, 4395, 0, 5000, 2592, 6,
   '[Bounty] Iron Contract: Outpost Provisions',
   'Deliver 6 Wool Cloth to any Adventurers'' Guild Receptionist to complete an Iron Guild Bounty.',
   'Patrols along the trade roads need fresh gear wraps and field dressings, $n. Bring 6 Wool Cloth to any branch Receptionist.',
   'Return to any Adventurers'' Guild Receptionist.'),
  (901312, 2, 35, 25, 4395, 0, 12500, 4306, 8,
   '[Bounty] Silver Contract: Caravan Supplies',
   'Deliver 8 Silk Cloth to any Adventurers'' Guild Receptionist to complete a Silver Guild Bounty.',
   'Long-range scouts require lightweight silk wraps for field kits, $n. Turn in 8 Silk Cloth at any Adventurers'' Guild branch.',
   'Return to any Adventurers'' Guild Receptionist.'),
  (901313, 2, 55, 45, 4395, 0, 30000, 14047, 8,
   '[Bounty] Gold Contract: Frontier Logistics',
   'Deliver 8 Runecloth to any Adventurers'' Guild Receptionist to complete a Gold Guild Bounty.',
   'High-tier expeditions into Northrend and Outland demand Runecloth supplies, $n. Deliver 8 Runecloth to any branch Receptionist.',
   'Return to any Adventurers'' Guild Receptionist.');

INSERT INTO `quest_template_addon` (`ID`, `SpecialFlags`) VALUES
  (901310, 1),
  (901311, 1),
  (901312, 1),
  (901313, 1);

INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
  (901310, 1, 0, 'Have you brought the 4 Linen Cloth for the Copper bounty?'),
  (901311, 1, 0, 'Have you brought the 6 Wool Cloth for the Iron bounty?'),
  (901312, 1, 0, 'Have you brought the 8 Silk Cloth for the Silver bounty?'),
  (901313, 1, 0, 'Have you brought the 8 Runecloth for the Gold bounty?');

INSERT INTO `quest_offer_reward` (`ID`, `RewardText`) VALUES
  (901310, 'Well done, $n. Your Copper bounty has been logged in the Guild ledger.'),
  (901311, 'Fine work, $n. Your Iron bounty credit is recorded.'),
  (901312, 'The caravans thank you, $n. Silver bounty logged.'),
  (901313, 'Exemplary service, $n. Gold bounty logged in the Guild ledger.');

-- Wire promotion quests to Adventurers' Guild Rank Examiner (901102) and Halric Stone (900011)
DELETE FROM `creature_queststarter` WHERE `quest` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313);
DELETE FROM `creature_questender`   WHERE `quest` IN (901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313);
DELETE FROM `creature_queststarter` WHERE `id` = 901102 AND `quest` IN (900101, 900102, 900104);
DELETE FROM `creature_questender`   WHERE `id` = 901102 AND `quest` IN (900101, 900102, 900104);

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES
  (901102, 901301), (901102, 901302), (901102, 901303), (901102, 901304),
  (900011, 901301), (900011, 901302), (900011, 901303), (900011, 901304),
  (901101, 901310), (901101, 901311), (901101, 901312), (901101, 901313);

INSERT INTO `creature_questender` (`id`, `quest`) VALUES
  (901102, 901301), (901102, 901302), (901102, 901303), (901102, 901304),
  (900011, 901301), (900011, 901302), (900011, 901303), (900011, 901304),
  (901101, 901310), (901101, 901311), (901101, 901312), (901101, 901313);

-- Also attach existing Iron/Silver/Gold promotion quests to Rank Examiner (901102) when present
INSERT IGNORE INTO `creature_queststarter` (`id`, `quest`)
SELECT 901102, `ID` FROM `quest_template` WHERE `ID` IN (900101, 900102, 900104);

INSERT IGNORE INTO `creature_questender` (`id`, `quest`)
SELECT 901102, `ID` FROM `quest_template` WHERE `ID` IN (900101, 900102, 900104);
