-- Family Guild Phase 5: Magic Tiers prototype (tiers 1-10 plus Super-Tier).
-- Type "#tier" in chat, or talk to Archivist Pell (900014) in the Legerdemain Lounge.
-- Shows your Magic Tier, the next tier, and example spells unlocked at each tier you have reached.
-- Also announces when levelling up raises your tier.

local ARCHIVIST = 900014
local TEXT = 68 -- stock npc_text "Greetings, $n."

-- {tier, name, min level, max level, matching tabletop spell levels}
local TIERS = {
  { 1,  "Tier 1",      1,  4,  "0-1" },
  { 2,  "Tier 2",      5,  9,  "1-2" },
  { 3,  "Tier 3",     10, 16,  "2-3" },
  { 4,  "Tier 4",     17, 23,  "3-4" },
  { 5,  "Tier 5",     24, 30,  "4-5" },
  { 6,  "Tier 6",     31, 37,  "5-6" },
  { 7,  "Tier 7",     38, 46,  "6-7" },
  { 8,  "Tier 8",     47, 56,  "7-8" },
  { 9,  "Tier 9",     57, 69,  "8-9" },
  { 10, "Tier 10",    70, 89,  "9" },
  { 11, "Super-Tier", 90, 100, "beyond 9" },
}

-- Example spells per tier. custom = true marks Family Guild spells.
local SPELLS = {
  [1]  = { {133, "Fireball (Rank 1)"}, {116, "Frostbolt (Rank 1)"}, {585, "Smite (Rank 1)"}, {90001, "Flare", true} },
  [2]  = { {143, "Fireball (Rank 2)"}, {2136, "Fire Blast (Rank 1)"}, {5143, "Arcane Missiles (Rank 1)"} },
  [3]  = { {90002, "Fireball (Lampwright Fireball)", true}, {122, "Frost Nova (Rank 1)"}, {145, "Fireball (Rank 3)"}, {2120, "Flamestrike (Rank 1)"} },
  [4]  = { {3140, "Fireball (Rank 4)"}, {11366, "Pyroblast (Rank 1)"}, {2948, "Scorch (Rank 1)"} },
  [5]  = { {8400, "Fireball (Rank 5)"}, {120, "Cone of Cold (Rank 1)"}, {8401, "Fireball (Rank 6)"} },
  [6]  = { {8422, "Flamestrike (Rank 3)"}, {8402, "Fireball (Rank 7)"} },
  [7]  = { {8413, "Fire Blast (Rank 5)"}, {8423, "Flamestrike (Rank 4)"}, {10148, "Fireball (Rank 8)"} },
  [8]  = { {10149, "Fireball (Rank 9)"}, {31661, "Dragon's Breath (Rank 1)"}, {10150, "Fireball (Rank 10)"} },
  [9]  = { {25306, "Fireball (Rank 12)"}, {44457, "Living Bomb (Rank 1)"}, {27070, "Fireball (Rank 13)"} },
  [10] = { {38692, "Fireball (Rank 14)"}, {44614, "Frostfire Bolt (Rank 1)"}, {42833, "Fireball (Rank 16)"} },
  [11] = { {42833, "Fireball (Rank 16), raised past Tier 10"} },
}

local function tierForLevel(level)
  local found = TIERS[1]
  for _, t in ipairs(TIERS) do
    if level >= t[3] then found = t end
  end
  return found
end

local function knows(player, spell)
  local ok, res = pcall(function() return player:HasSpell(spell) end)
  return ok and res
end

local function say(player, text)
  player:SendBroadcastMessage(text)
end

local function showTier(player, full)
  local level = player:GetLevel()
  local t = tierForLevel(level)
  say(player, "|cff66ccff[Magic Tiers]|r Level " .. level .. ": you are |cffffd100" .. t[2] .. "|r (levels " .. t[3] .. "-" .. t[4] .. ").")
  local nxt = TIERS[t[1] + 1]
  if nxt then
    say(player, "Next: " .. nxt[2] .. " at level " .. nxt[3] .. ".")
  else
    say(player, "You have reached the highest tier.")
  end
  if knows(player, 90002) then
    say(player, "You know the Lampwright Fireball (90002), a Tier 3 spell.")
  end
  if not full then return end
  for i = 1, t[1] do
    local list = SPELLS[i]
    if list then
      local parts = {}
      for _, sp in ipairs(list) do
        local mark = knows(player, sp[1]) and "*|cff88ff88" or "|cffaaaaaa"
        parts[#parts + 1] = mark .. sp[2] .. "|r"
      end
      say(player, TIERS[i][2] .. ": " .. table.concat(parts, ", "))
    end
  end
  say(player, "(* = spells you know. Grey = examples you have not learned.)")
end

-- "#tier" shows the tier, "#tier all" also lists unlocked example spells.
RegisterPlayerEvent(18, function(event, player, msg)
  if msg == "#tier" then showTier(player, false) return false end
  if msg == "#tier all" then showTier(player, true) return false end
end)

-- Archivist gossip.
RegisterCreatureGossipEvent(ARCHIVIST, 1, function(event, player, creature)
  player:GossipClearMenu()
  player:GossipMenuAddItem(0, "What Magic Tier am I?", 0, 1)
  player:GossipMenuAddItem(0, "Show the spells my tiers have unlocked.", 0, 2)
  player:GossipMenuAddItem(0, "Explain the Magic Tiers.", 0, 3)
  player:GossipSendMenu(TEXT, creature)
end)

RegisterCreatureGossipEvent(ARCHIVIST, 2, function(event, player, creature, sender, intid)
  if intid == 1 then
    showTier(player, false)
  elseif intid == 2 then
    showTier(player, true)
  elseif intid == 3 then
    say(player, "|cff66ccff[Magic Tiers]|r Magic is ranked from Tier 1 to Tier 10, and Super-Tier from level 90.")
    for _, t in ipairs(TIERS) do
      say(player, t[2] .. ": levels " .. t[3] .. "-" .. t[4])
    end
  end
  player:GossipComplete()
end)

-- Announce tier ups.
RegisterPlayerEvent(13, function(event, player, oldLevel)
  local before = tierForLevel(oldLevel or (player:GetLevel() - 1))
  local now = tierForLevel(player:GetLevel())
  if now[1] > before[1] then
    say(player, "|cff66ccff[Magic Tiers]|r Your magic has risen to |cffffd100" .. now[2] .. "|r!")
  end
end)
