-- Family Guild Phase 5: Magic Tiers prototype (tiers 1-10 plus Super-Tier).
-- Type "#tier" in chat, or talk to Archivist Pell (900014) in the Legerdemain Lounge.
-- Shows your Magic Tier, the next tier, and spells unlocked at each tier you have reached.
-- Overlord Spell Pack 1 (90010-90021) and Pack 2 (90030-90057) are listed and taught by tier.
-- Archivist Pell can also teach any custom Overlord spells you have unlocked by level.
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

-- Spells per tier. custom = true marks Family Guild Overlord spells (learnable from Archivist Pell).
local SPELLS = {
  [1]  = { {90010, "Magic Arrow", true}, {90030, "Lesser Shield", true}, {90031, "Lesser Healing", true}, {90001, "Flare", true}, {133, "Fireball (Rank 1)"}, {116, "Frostbolt (Rank 1)"}, {585, "Smite (Rank 1)"} },
  [2]  = { {90011, "Acid Arrow", true}, {90032, "Greater Resistance", true}, {90033, "Arcane Sight", true}, {143, "Fireball (Rank 2)"}, {2136, "Fire Blast (Rank 1)"}, {5143, "Arcane Missiles (Rank 1)"} },
  [3]  = { {90002, "Fireball (Overlord)", true}, {90012, "Lightning", true}, {90034, "Fly", true}, {90035, "Slow", true}, {122, "Frost Nova (Rank 1)"}, {145, "Fireball (Rank 3)"}, {2120, "Flamestrike (Rank 1)"} },
  [4]  = { {90013, "Crystal Lance", true}, {90036, "Hold Person", true}, {90037, "Greater Magic Seal", true}, {3140, "Fireball (Rank 4)"}, {11366, "Pyroblast (Rank 1)"}, {2948, "Scorch (Rank 1)"} },
  [5]  = { {90014, "Dragon Lightning", true}, {90038, "Teleportation", true}, {90039, "Greater Heal", true}, {90057, "Raise Dead", true}, {8400, "Fireball (Rank 5)"}, {120, "Cone of Cold (Rank 1)"}, {8401, "Fireball (Rank 6)"} },
  [6]  = { {90015, "Wall of Force", true}, {90040, "Wall of Skeleton", true}, {90041, "Call Greater Thunder", true}, {8422, "Flamestrike (Rank 3)"}, {8402, "Fireball (Rank 7)"} },
  [7]  = { {90016, "Vermilion Nova", true}, {90042, "Greater Teleportation", true}, {90043, "Hell Flame", true}, {8413, "Fire Blast (Rank 5)"}, {8423, "Flamestrike (Rank 4)"}, {10148, "Fireball (Rank 8)"} },
  [8]  = { {90017, "Astral Smite", true}, {90018, "Energy Drain", true}, {90044, "Greater Lethal", true}, {90045, "Cry of the Banshee", true}, {90046, "Body of Effulgent Beryl", true}, {10149, "Fireball (Rank 9)"}, {31661, "Dragon's Breath (Rank 1)"}, {10150, "Fireball (Rank 10)"} },
  [9]  = { {90019, "Grasp Heart", true}, {90047, "Nuclear Blast", true}, {90048, "Black Hole", true}, {25306, "Fireball (Rank 12)"}, {44457, "Living Bomb (Rank 1)"}, {27070, "Fireball (Rank 13)"} },
  [10] = { {90020, "Reality Slash", true}, {90049, "Implosion", true}, {90050, "True Death", true}, {90051, "Temporal Stasis", true}, {90052, "Maximize Magic", true}, {90053, "Meteor Fall", true}, {38692, "Fireball (Rank 14)"}, {44614, "Frostfire Bolt (Rank 1)"}, {42833, "Fireball (Rank 16)"} },
  [11] = { {90021, "Fallen Down", true}, {90054, "Creation", true}, {90055, "Tribute of the Abyss", true}, {90056, "Wish of the Stars", true} },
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

-- Prints prefix + items, starting a new chat line (indented) before it would pass ~240 characters.
local MAX_LINE = 240
local sayLines
sayLines = function(player, prefix, items, suffix)
  if #items == 0 then return end
  suffix = suffix or ""
  local line = prefix
  local fresh = true
  for _, item in ipairs(items) do
    local add = (fresh and "" or ", ") .. item
    if not fresh and #line + #add + #suffix > MAX_LINE then
      say(player, line .. suffix)
      line = "   " .. prefix .. item
    else
      line = line .. add
    end
    fresh = false
  end
  say(player, line .. suffix)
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
  if not full then return end
  for i = 1, t[1] do
    local list = SPELLS[i]
    if list then
      -- Custom Overlord spells first (with IDs), then stock examples. Lines are split so no
      -- chat line gets too long now that each tier holds several Overlord spells.
      local overlord, stock = {}, {}
      for _, sp in ipairs(list) do
        if sp[3] then
          local mark = knows(player, sp[1]) and "*|cff88ff88" or "|cffffd100"
          overlord[#overlord + 1] = mark .. sp[2] .. " [" .. sp[1] .. "]|r"
        else
          local mark = knows(player, sp[1]) and "*|cff88ff88" or "|cffaaaaaa"
          stock[#stock + 1] = mark .. sp[2] .. "|r"
        end
      end
      sayLines(player, TIERS[i][2] .. " Overlord: ", overlord)
      sayLines(player, TIERS[i][2] .. " stock examples: ", stock)
    end
  end
  say(player, "(* = learned, gold = Overlord tier spell, grey = stock example. Visit Archivist Pell to learn unlocked Overlord spells.)")
end

local function teachUnlockedSpells(player)
  local level = player:GetLevel()
  local t = tierForLevel(level)
  local learned = {}
  for i = 1, t[1] do
    local list = SPELLS[i]
    if list then
      for _, sp in ipairs(list) do
        if sp[3] and not knows(player, sp[1]) then
          local ok = pcall(function() player:LearnSpell(sp[1]) end)
          if ok then
            learned[#learned + 1] = sp[2] .. " (" .. TIERS[i][2] .. ")"
          end
        end
      end
    end
  end
  if #learned > 0 then
    say(player, "|cff66ccff[Magic Tiers]|r Archivist Pell taught you " .. #learned .. " spell(s):")
    sayLines(player, "|cff88ff88", learned, "|r")
  else
    say(player, "|cff66ccff[Magic Tiers]|r You already know every Overlord spell up to " .. t[2] .. ".")
  end
end

-- "#tier" shows the tier, "#tier all" also lists unlocked spells.
RegisterPlayerEvent(18, function(event, player, msg)
  if msg == "#tier" then showTier(player, false) return false end
  if msg == "#tier all" then showTier(player, true) return false end
end)

-- Archivist gossip.
RegisterCreatureGossipEvent(ARCHIVIST, 1, function(event, player, creature)
  player:GossipClearMenu()
  player:GossipMenuAddItem(0, "What Magic Tier am I?", 0, 1)
  player:GossipMenuAddItem(0, "Show the spells my tiers have unlocked.", 0, 2)
  player:GossipMenuAddItem(3, "Teach me my unlocked Overlord spells.", 0, 4)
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
  elseif intid == 4 then
    teachUnlockedSpells(player)
  end
  player:GossipComplete()
end)

-- Announce tier ups.
RegisterPlayerEvent(13, function(event, player, oldLevel)
  local before = tierForLevel(oldLevel or (player:GetLevel() - 1))
  local now = tierForLevel(player:GetLevel())
  if now[1] > before[1] then
    say(player, "|cff66ccff[Magic Tiers]|r Your magic has risen to |cffffd100" .. now[2] .. "|r! Visit Archivist Pell to learn new tier spells.")
  end
end)
