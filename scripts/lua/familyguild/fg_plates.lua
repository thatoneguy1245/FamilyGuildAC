-- Adventurers' Guild plate ranks. A rank is earned by turning in its promotion quest to Halric Stone
-- or advancing through any Adventurers' Guild Rank Examiner (901102) in a major city branch.
local HALRIC = 900011
local COPPER_CONTRACTS = { 900001, 900002, 900003, 900004 }
-- Full 8-rank Adventurers' Guild ladder (Copper -> Adamantite).
local PROMOTIONS = {
  { quest = 900101, plate = "Iron",       level = 10 },
  { quest = 900102, plate = "Silver",     level = 20 },
  { quest = 900104, plate = "Gold",       level = 30 },
  { quest = 901301, plate = "Platinum",   level = 45 },
  { quest = 901302, plate = "Mithril",    level = 60 },
  { quest = 901303, plate = "Orichalcum", level = 75 },
  { quest = 901304, plate = "Adamantite", level = 90 },
}

local function plateOf(player)
  if FG_AdventurersGuild and FG_AdventurersGuild.GetRank then
    return FG_AdventurersGuild.GetRank(player).name
  end
  local plate = "Copper"
  for _, p in ipairs(PROMOTIONS) do
    if player:GetQuestRewardStatus(p.quest) then plate = p.plate end
  end
  return plate
end

local function boardLine(player)
  local done = 0
  for _, q in ipairs(COPPER_CONTRACTS) do
    if player:GetQuestRewardStatus(q) then done = done + 1 end
  end
  return "Job Board: " .. done .. " of " .. #COPPER_CONTRACTS .. " Copper contracts done. Iron promotion opens at level 10 once all are done."
end

local function tell(player)
  player:SendBroadcastMessage("|cffffd100[Adventurers' Guild]|r Your plate: " .. plateOf(player) .. ".")
  if plateOf(player) == "Copper" then player:SendBroadcastMessage(boardLine(player)) end
end

-- On login: concise 1-line plate greeting.
-- On "#plate": handled by fg_adventurers_guild.lua when loaded; fallback here when standalone.
RegisterPlayerEvent(3, function(event, player) tell(player) end)
RegisterPlayerEvent(18, function(event, player, msg)
  if msg == "#plate" and not FG_AdventurersGuild then
    tell(player)
    return false
  end
end)

-- Halric announces promotions (Iron through Adamantite).
RegisterCreatureEvent(HALRIC, 34, function(event, player, creature, quest)
  for _, p in ipairs(PROMOTIONS) do
    if quest:GetId() == p.quest then
      if FG_AdventurersGuild and FG_AdventurersGuild.SetRankIndex then
        for _, r in ipairs(FG_AdventurersGuild.RANKS) do
          if r.quest == p.quest then FG_AdventurersGuild.SetRankIndex(player, r.index, false) end
        end
      end
      creature:SendUnitYell(player:GetName() .. " now wears the " .. p.plate .. " plate of the Adventurers' Guild!", 0)
      SendWorldMessage("|cffffd100[Adventurers' Guild]|r " .. player:GetName() .. " was promoted to " .. p.plate .. ".")
    end
  end
end)
