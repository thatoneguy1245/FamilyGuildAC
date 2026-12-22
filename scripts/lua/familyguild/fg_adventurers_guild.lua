-- Family Guild: Adventurers' Guild Branches, 8-Rank Plate Ladder, & AIO Badge Hook
-- Covers:
--   * Full 8-Rank Adventurer Plate ladder:
--       Copper -> Iron -> Silver -> Gold -> Platinum -> Mithril -> Orichalcum -> Adamantite
--   * Adventurer Plate item (901001, keyring-compatible, soulbound) right-click inspection
--   * AIO-ready data hook: FG_GetPlayerPlateInfo(player) & FG_PushPlateBadge(player)
--   * Major City Branch NPCs:
--       901101 Adventurers' Guild Receptionist (Plate, Archetypes, Branch Directory, Repeatable Bounties)
--       901102 Adventurers' Guild Rank Examiner (8-Rank Promotions & Examination)
--       901104 Adventurers' Guild Tier Archivist (Magic Tier inspection & Earned spells)
--   * Repeatable Guild Bounty tracking (901310 - 901313)

FG_AdventurersGuild = FG_AdventurersGuild or {}
local G = FG_AdventurersGuild

local TAG = "|cffffd100[Adventurers' Guild]|r "
local TEXT_ID = 68

G.ITEM_PLATE      = 901001
G.NPC_HALRIC      = 900011
G.NPC_RECEPTION   = 901101
G.NPC_EXAMINER    = 901102
G.NPC_QUARTER     = 901103
G.NPC_ARCHIVIST   = 901104

-- 8-Rank Overlord-inspired Adventurer Plate ladder
G.RANKS = {
  { index = 1, name = "Copper",     level = 1,  quest = nil,    minBounties = 0,  color = "c87533" },
  { index = 2, name = "Iron",       level = 10, quest = 900101, minBounties = 1,  color = "b0b8c0" },
  { index = 3, name = "Silver",     level = 20, quest = 900102, minBounties = 2,  color = "e0e8f0" },
  { index = 4, name = "Gold",       level = 30, quest = 900104, minBounties = 3,  color = "ffd100" },
  { index = 5, name = "Platinum",   level = 45, quest = 901301, minBounties = 5,  color = "a0f0ff" },
  { index = 6, name = "Mithril",    level = 60, quest = 901302, minBounties = 7,  color = "66ccff" },
  { index = 7, name = "Orichalcum", level = 75, quest = 901303, minBounties = 10, color = "ff8833" },
  { index = 8, name = "Adamantite", level = 90, quest = 901304, minBounties = 12, color = "e066ff" },
}

G.BOUNTY_QUESTS = {
  [901310] = "Copper",
  [901311] = "Iron",
  [901312] = "Silver",
  [901313] = "Gold",
}

G.BRANCHES = {
  "Stormwind City (Visitor's Center, Trade District)",
  "Ironforge (Hall of Explorers)",
  "Darnassus (Tradesmen's Terrace)",
  "Orgrimmar (Hall of the Brave, Valley of Strength)",
  "Thunder Bluff (Lower Rise Central Hall)",
  "Undercity (Trade Quarter Inner Ring)",
  "Shattrath City (Terrace of Light)",
  "Dalaran (Legerdemain Lounge — Adventurers' Guild HQ)",
}

local progressCache = {}
local dbAvailable = nil

local function isBot(player)
  local ok, res = pcall(function() return player:IsBot() end)
  return ok and res or false
end

local function hasDbTable()
  if dbAvailable ~= nil then return dbAvailable end
  if type(CharDBQuery) ~= "function" then
    dbAvailable = false
    return false
  end
  local ok = pcall(function()
    return CharDBQuery("SELECT 1 FROM fg_adventurer_progress LIMIT 1")
  end)
  dbAvailable = ok
  return dbAvailable
end

local function questRankIndex(player)
  local idx = 1
  for _, r in ipairs(G.RANKS) do
    if r.quest then
      local ok, done = pcall(function() return player:GetQuestRewardStatus(r.quest) end)
      if ok and done and r.index > idx then idx = r.index end
    end
  end
  return idx
end

local function saveProgress(guid, rec)
  if not hasDbTable() or type(CharDBExecute) ~= "function" then return end
  pcall(function()
    CharDBExecute(string.format(
      "INSERT INTO fg_adventurer_progress (guid, rank_index, bounties_completed) VALUES (%u, %u, %u) " ..
      "ON DUPLICATE KEY UPDATE rank_index = VALUES(rank_index), bounties_completed = VALUES(bounties_completed)",
      guid, rec.rankIndex, rec.bounties
    ))
  end)
end

function G.GetProgress(player)
  local guid = player:GetGUIDLow()
  local rec = progressCache[guid]
  if not rec then
    rec = { rankIndex = 1, bounties = 0 }
    if hasDbTable() then
      local ok, q = pcall(function()
        return CharDBQuery("SELECT rank_index, bounties_completed FROM fg_adventurer_progress WHERE guid = " .. tostring(guid))
      end)
      if ok and q then
        rec.rankIndex = math.max(1, math.min(#G.RANKS, q:GetUInt32(0) or 1))
        rec.bounties  = q:GetUInt32(1) or 0
      end
    end
    progressCache[guid] = rec
  end
  local qIdx = questRankIndex(player)
  if qIdx > rec.rankIndex then
    rec.rankIndex = qIdx
    saveProgress(guid, rec)
  end
  return rec
end

function G.GetRank(player)
  local rec = G.GetProgress(player)
  return G.RANKS[rec.rankIndex] or G.RANKS[1]
end

function G.SetRankIndex(player, newIdx, announce)
  newIdx = math.max(1, math.min(#G.RANKS, newIdx))
  local rec = G.GetProgress(player)
  if newIdx <= rec.rankIndex then return false, G.RANKS[rec.rankIndex] end
  rec.rankIndex = newIdx
  saveProgress(player:GetGUIDLow(), rec)
  local rank = G.RANKS[newIdx]
  if announce then
    SendWorldMessage(string.format(
      "%s%s has been promoted to |cff%s%s|r Plate rank!",
      TAG, player:GetName(), rank.color, rank.name
    ))
  end
  FG_PushPlateBadge(player)
  return true, rank
end

function G.RecordBounty(player)
  local rec = G.GetProgress(player)
  rec.bounties = rec.bounties + 1
  saveProgress(player:GetGUIDLow(), rec)
  player:SendBroadcastMessage(string.format(
    "%sGuild bounty recorded! Total bounties completed: |cffffd100%u|r.",
    TAG, rec.bounties
  ))
  FG_PushPlateBadge(player)
  return rec.bounties
end

function G.EnsurePlateItem(player, quiet)
  local ok, has = pcall(function() return player:HasItem(G.ITEM_PLATE, 1, true) end)
  if ok and has then return true end
  local added = pcall(function() player:AddItem(G.ITEM_PLATE, 1) end)
  if added and not quiet then
    player:SendBroadcastMessage(TAG .. "You received your |cff0070dd[Adventurer Plate]|r (fits in your keyring or bag; right-click to inspect).")
  end
  return added
end

--------------------------------------------------------------------------------
-- AIO-Ready Data Hook: FG_GetPlayerPlateInfo(player) & FG_PushPlateBadge(player)
--------------------------------------------------------------------------------
function FG_GetPlayerPlateInfo(player)
  local rec = G.GetProgress(player)
  local rank = G.RANKS[rec.rankIndex] or G.RANKS[1]
  local nextRank = G.RANKS[rec.rankIndex + 1]
  local lvl = player:GetLevel()

  local archInfo = { key = "MYSTIC", name = "Mystic", resource = "Mana", color = "66ccff" }
  if FG_Archetypes and FG_Archetypes.Get then
    archInfo = FG_Archetypes.Get(player)
  end

  local tier, tierName, nextTierLevel = 1, "Tier 1", 8
  if FG_Tiers and FG_Tiers.TierForLevel then
    tier = FG_Tiers.TierForLevel(lvl)
    tierName = FG_Tiers.TierName(tier)
    nextTierLevel = FG_Tiers.NextTierLevel(lvl)
  end

  return {
    guid = player:GetGUIDLow(),
    name = (player.GetName and player:GetName()) or "Adventurer",
    level = lvl,
    rankIndex = rank.index,
    rankName = rank.name,
    rankColor = rank.color,
    nextRankName = nextRank and nextRank.name or nil,
    nextRankLevel = nextRank and nextRank.level or nil,
    nextRankBounties = nextRank and nextRank.minBounties or nil,
    bountiesCompleted = rec.bounties,
    archetypeKey = archInfo.key,
    archetypeName = archInfo.name,
    archetypeColor = archInfo.color,
    resourceName = archInfo.resource,
    magicTier = tier,
    magicTierName = tierName,
    nextTierLevel = nextTierLevel,
  }
end

function FG_PushPlateBadge(player)
  if not player or isBot(player) then return end
  local info = FG_GetPlayerPlateInfo(player)
  if type(AIO) == "table" and type(AIO.Handle) == "function" then
    pcall(function()
      AIO.Handle(player, "FG_PlateBadge", "Update", info)
    end)
  end
  return info
end

-- Register AIO client-request handler if AIO is installed on this server
if type(AIO) == "table" and type(AIO.AddHandlers) == "function" then
  AIO.AddHandlers("FG_PlateBadge", {
    Request = function(player)
      FG_PushPlateBadge(player)
    end,
  })
end

function G.ShowPlateCard(player)
  local info = FG_GetPlayerPlateInfo(player)
  player:SendBroadcastMessage(string.format(
    "%s=== Adventurer Plate: %s (Level %u) ===",
    TAG, info.name, info.level
  ))
  player:SendBroadcastMessage(string.format(
    "  Plate Rank: |cff%s%s|r (%u/8) | Bounties Completed: |cffffd100%u|r",
    info.rankColor, info.rankName, info.rankIndex, info.bountiesCompleted
  ))
  player:SendBroadcastMessage(string.format(
    "  Archetype:  |cff%s%s|r (%s)",
    info.archetypeColor, info.archetypeName, info.resourceName
  ))
  local nextTierTxt = info.nextTierLevel and (" (next at level " .. info.nextTierLevel .. ")") or " (max tier)"
  player:SendBroadcastMessage(string.format(
    "  Magic Tier: |cff66ccff%s|r%s",
    info.magicTierName, nextTierTxt
  ))
  if info.nextRankName then
    player:SendBroadcastMessage(string.format(
      "  Next Rank:  %s (Level %u + %u bounties or promotion quest at any Rank Examiner)",
      info.nextRankName, info.nextRankLevel, info.nextRankBounties
    ))
  else
    player:SendBroadcastMessage("  Next Rank:  |cffe066ffMaximum Rank Achieved (Adamantite)!|r")
  end
  FG_PushPlateBadge(player)
end

--------------------------------------------------------------------------------
-- Item Event: Right-click Adventurer Plate (901001)
--------------------------------------------------------------------------------
if type(RegisterItemEvent) == "function" then
RegisterItemEvent(G.ITEM_PLATE, 2, function(event, player, item, target)
  G.ShowPlateCard(player)
  return false -- cancel dummy Hearthstone spell cast
end)
end

--------------------------------------------------------------------------------
-- NPC 901101: Adventurers' Guild Receptionist (Gossip + Bounties)
--------------------------------------------------------------------------------
RegisterCreatureGossipEvent(G.NPC_RECEPTION, 1, function(event, player, creature)
  player:GossipClearMenu()
  player:GossipMenuAddItem(0, "Inspect my Adventurer Plate & Magic Tier", 1, 10)
  player:GossipMenuAddItem(3, "Choose or Switch my Base Archetype", 1, 20)
  player:GossipMenuAddItem(6, "Issue / Replace my Adventurer Plate", 1, 30)
  player:GossipMenuAddItem(0, "List all Adventurers' Guild City Branches", 1, 40)
  player:GossipSendMenu(TEXT_ID, creature)
end)

RegisterCreatureGossipEvent(G.NPC_RECEPTION, 2, function(event, player, creature, sender, intid)
  if intid == 10 then
    G.ShowPlateCard(player)
    player:GossipComplete()
  elseif intid == 20 then
    player:GossipClearMenu()
    if FG_Archetypes and FG_Archetypes.AddSwitchMenu then
      FG_Archetypes.AddSwitchMenu(player, 200)
    end
    player:GossipMenuAddItem(0, "< Back", 1, 99)
    player:GossipSendMenu(TEXT_ID, creature)
  elseif intid == 30 then
    G.EnsurePlateItem(player, false)
    player:GossipComplete()
  elseif intid == 40 then
    player:SendBroadcastMessage(TAG .. "Public Adventurers' Guild Branches (separate from the Private Family Guild Hall):")
    for _, b in ipairs(G.BRANCHES) do
      player:SendBroadcastMessage("  - " .. b)
    end
    player:GossipComplete()
  elseif intid == 99 then
    player:GossipClearMenu()
    player:GossipMenuAddItem(0, "Inspect my Adventurer Plate & Magic Tier", 1, 10)
    player:GossipMenuAddItem(3, "Choose or Switch my Base Archetype", 1, 20)
    player:GossipMenuAddItem(6, "Issue / Replace my Adventurer Plate", 1, 30)
    player:GossipMenuAddItem(0, "List all Adventurers' Guild City Branches", 1, 40)
    player:GossipSendMenu(TEXT_ID, creature)
  elseif intid >= 201 and intid <= 205 then
    if FG_Archetypes and FG_Archetypes.HandleSwitchAction then
      FG_Archetypes.HandleSwitchAction(player, intid, 200)
    end
    player:GossipComplete()
  else
    player:GossipComplete()
  end
end)

-- Track repeatable guild bounty turn-ins at Receptionist
RegisterCreatureEvent(G.NPC_RECEPTION, 34, function(event, player, creature, quest)
  if quest and G.BOUNTY_QUESTS[quest:GetId()] then
    G.RecordBounty(player)
  end
end)

--------------------------------------------------------------------------------
-- NPC 901102: Adventurers' Guild Rank Examiner (8-Rank Promotions)
--------------------------------------------------------------------------------
RegisterCreatureGossipEvent(G.NPC_EXAMINER, 1, function(event, player, creature)
  local info = FG_GetPlayerPlateInfo(player)
  player:GossipClearMenu()
  player:GossipMenuAddItem(0, "Inspect my Current Rank (" .. info.rankName .. ")", 1, 10)
  if info.nextRankName then
    player:GossipMenuAddItem(
      3,
      string.format("Request Promotion to %s (Lvl %u, %u Bounties)", info.nextRankName, info.nextRankLevel, info.nextRankBounties),
      1,
      20
    )
  end
  player:GossipMenuAddItem(0, "View the 8-Rank Adventurer Plate Ladder", 1, 30)
  player:GossipSendMenu(TEXT_ID, creature)
end)

RegisterCreatureGossipEvent(G.NPC_EXAMINER, 2, function(event, player, creature, sender, intid)
  if intid == 10 then
    G.ShowPlateCard(player)
    player:GossipComplete()
  elseif intid == 20 then
    local rec = G.GetProgress(player)
    local nextRank = G.RANKS[rec.rankIndex + 1]
    if not nextRank then
      player:SendBroadcastMessage(TAG .. "You already hold the highest rank: Adamantite!")
    else
      local lvl = player:GetLevel()
      local questDone = false
      if nextRank.quest then
        local ok, done = pcall(function() return player:GetQuestRewardStatus(nextRank.quest) end)
        questDone = ok and done
      end
      if lvl < nextRank.level then
        player:SendBroadcastMessage(string.format(
          "%sYou need level %u to qualify for %s rank (you are level %u).",
          TAG, nextRank.level, nextRank.name, lvl
        ))
      elseif (not questDone) and rec.bounties < nextRank.minBounties then
        player:SendBroadcastMessage(string.format(
          "%sComplete %u Guild Bounties (you have %u) or turn in the %s promotion quest to advance.",
          TAG, nextRank.minBounties, rec.bounties, nextRank.name
        ))
      else
        local ok, promoted = G.SetRankIndex(player, nextRank.index, true)
        if ok then
          creature:SendUnitYell(player:GetName() .. " now wears the " .. promoted.name .. " plate of the Adventurers' Guild!", 0)
        end
      end
    end
    player:GossipComplete()
  elseif intid == 30 then
    player:SendBroadcastMessage(TAG .. "Adventurer Plate Ranks:")
    for _, r in ipairs(G.RANKS) do
      player:SendBroadcastMessage(string.format(
        "  %u. |cff%s%s|r — Level %u+ (%u+ bounties or promotion quest)",
        r.index, r.color, r.name, r.level, r.minBounties
      ))
    end
    player:GossipComplete()
  else
    player:GossipComplete()
  end
end)

-- Announce promotion quest turn-ins at both Rank Examiner and Halric Stone
local function onPromotionQuestReward(event, player, creature, quest)
  if not quest then return end
  local qid = quest:GetId()
  for _, r in ipairs(G.RANKS) do
    if r.quest == qid then
      G.SetRankIndex(player, r.index, true)
      creature:SendUnitYell(player:GetName() .. " now wears the " .. r.name .. " plate of the Adventurers' Guild!", 0)
      return
    end
  end
end

RegisterCreatureEvent(G.NPC_EXAMINER, 34, onPromotionQuestReward)

--------------------------------------------------------------------------------
-- NPC 901104: Adventurers' Guild Tier Archivist (Regional Magic Tier Lore)
--------------------------------------------------------------------------------
RegisterCreatureGossipEvent(G.NPC_ARCHIVIST, 1, function(event, player, creature)
  local info = FG_GetPlayerPlateInfo(player)
  player:GossipClearMenu()
  player:GossipMenuAddItem(0, "Check my Castable Magic Tier (" .. info.magicTierName .. ")", 1, 10)
  player:GossipMenuAddItem(3, "Learn Unlocked Earned Spells (Archivist Training)", 1, 20)
  player:GossipMenuAddItem(0, "How Archetypes & Magic Tiers Work Together", 1, 30)
  player:GossipSendMenu(TEXT_ID, creature)
end)

RegisterCreatureGossipEvent(G.NPC_ARCHIVIST, 2, function(event, player, creature, sender, intid)
  if intid == 10 then
    G.ShowPlateCard(player)
    player:GossipComplete()
  elseif intid == 20 then
    if FG_Tiers and FG_Tiers.AutoLearnCore then
      FG_Tiers.AutoLearnCore(player, false)
    end
    if type(FG_TeachEarnedSpells) == "function" then
      FG_TeachEarnedSpells(player)
    else
      player:SendBroadcastMessage(TAG .. "Type |cffffd100#tier learn|r to claim any unlocked earned spells for your tier, or |cffffd100#tier earned|r to view them.")
    end
    player:GossipComplete()
  elseif intid == 30 then
    player:SendBroadcastMessage(TAG .. "Every 7 character levels unlocks the next Magic Tier (Tier 1 at 1-7 through Tier 10 at 64-70, and Super-Tier at 71-100).")
    player:SendBroadcastMessage("  Your Base Archetype (Mystic, Vanguard, Skirmisher, or Runeblade) tracks your core resource bar alongside your Adventurer Plate rank.")
    player:GossipComplete()
  else
    player:GossipComplete()
  end
end)

--------------------------------------------------------------------------------
-- Player Login / Level-up / Logout / Chat Hooks
--------------------------------------------------------------------------------
RegisterPlayerEvent(3, function(event, player)
  if isBot(player) then return end
  G.EnsurePlateItem(player, true)
  FG_PushPlateBadge(player)
end)

RegisterPlayerEvent(13, function(event, player, oldLevel)
  if isBot(player) then return end
  FG_PushPlateBadge(player)
end)

RegisterPlayerEvent(4, function(event, player)
  if not player then return end
  progressCache[player:GetGUIDLow()] = nil
end)

RegisterPlayerEvent(18, function(event, player, msg)
  if not msg then return end
  if msg == "#plate" or msg == "#plate info" then
    G.ShowPlateCard(player)
    return false
  elseif msg == "#plate item" then
    G.EnsurePlateItem(player, false)
    return false
  elseif msg == "#guildbranch" or msg == "#guildbranch info" then
    player:SendBroadcastMessage(TAG .. "Major City Adventurers' Guild Branches:")
    for _, b in ipairs(G.BRANCHES) do
      player:SendBroadcastMessage("  - " .. b)
    end
    return false
  end
end)
