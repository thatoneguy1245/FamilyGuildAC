-- Family Guild: Magic Tiers on the every-7-levels ladder (Tier 0 cantrips to Super-Tier).
--
--   Tier 0 (Cantrips) 1-6 | Tier 1 7-13 | Tier 2 14-20 | Tier 3 21-27 | Tier 4 28-34 | Tier 5 35-41
--   Tier 6 42-48 | Tier 7 49-55 | Tier 8 56-62 | Tier 9 63-69 | Tier 10 70-76 | Super-Tier 77-100
--
-- Every spell sits in the tier of the level it is learned at:
--   * normal WoW class spells  -> fg_stock_class_spells.lua (generated, learn level from Spell.dbc /
--     trainer_spell / mod-learn-spells). Core spells keep auto-learning on level-up via mod-learn-spells.
--   * Overlord tier spells, D&D 3.5e spellbook, Bard, Monk, Necromancer, Barbarian -> registered by
--     their own scripts through FG_Tiers.Register. Their CORE spells are auto-learned on login and
--     level-up once the tier is reached.
--
-- EARNED spells (Warlock demons/mounts, Druid forms, Paladin/DK mounts, Mage teleports/portals,
-- resurrections, Overlord signature spells, D&D signature rituals, ...) are NOT auto-learned.
-- They are learned from Archivist Pell (900014) once the player reaches their tier, or from a
-- class / Adventurers' Guild trainer, quest, or spell tome through FG_Tiers.GrantEarned /
-- FG_Tiers.GrantEarnedGroup. Earned stock spells that mod-learn-spells or a class trainer hands out
-- are taken back unless the character has earned them (recorded in characters.fg_earned_spell).
--
-- Chat:  #tier          current tier, next tier, counts
--        #tier all      every unlocked spell (core and earned) by tier
--        #tier earned   earned spells, learned or not, and where to learn the missing ones
--        #tier learn    learn every earned spell you have unlocked but not learned yet (same as Pell)

local ARCHIVIST = 900014
local TEXT = 68 -- stock npc_text "Greetings, $n."
local TAG = "|cff66ccff[Magic Tiers]|r "
local WHERE = "Archivist Pell (Legerdemain Lounge, Dalaran), a class / Adventurers' Guild trainer, quest, or spell tome"

local T = FG_Tiers
assert(T, "fg_0_magic_tier_ladder.lua must be installed next to fg_magic_tiers.lua")

local function say(player, text) player:SendBroadcastMessage(text) end
local function knows(player, spell) return T.Knows(player, spell) end

local MAX_LINE = 240
local function sayLines(player, prefix, items, suffix)
  if #items == 0 then return end
  suffix = suffix or ""
  local line, fresh = prefix, true
  for _, item in ipairs(items) do
    local add = (fresh and "" or ", ") .. item
    if not fresh and #line + #add + #suffix > MAX_LINE then
      say(player, line .. suffix)
      line = "   " .. item
    else
      line = line .. add
    end
    fresh = false
  end
  say(player, line .. suffix)
end

local function isBot(player)
  local ok, res = pcall(function() return player:IsBot() end)
  return ok and res or false
end

--------------------------------------------------------------------------------
-- Spell catalogue: stock class spells + registered custom lists
--------------------------------------------------------------------------------
-- Unified entry: { id, level, tier, name, earned, kind ("stock" or registry key), classId, team, source, group }
local CATALOG = {}
local BY_ID = {}

local function groupOf(name)
  -- "Resurrection (Rank 3)" -> "Resurrection"; portals/teleports are earned one by one.
  return (name:gsub("%s*%(Rank %d+%)%s*$", ""))
end

local function addEntry(e)
  e.tier = T.TierForLevel(e.level)
  e.group = e.group or groupOf(e.name)
  CATALOG[#CATALOG + 1] = e
  BY_ID[e.id] = e
end

for _, s in ipairs(FG_STOCK_CLASS_SPELLS or {}) do
  addEntry({ id = s[1], level = s[2], classId = s[3], earned = s[4] == 1, team = s[5] or 0,
             name = s[6], kind = "stock", source = "stock class spell" })
end

local registeredKeys = {}
--------------------------------------------------------------------------------
-- Overlord tier spells (Pack 1: 90010-90021, Pack 2: 90030-90057, starter Flare 90001).
-- Old prototype tiers 1..10 are shifted down by one onto the 7-level ladder (old Tier 1 -> Tier 0
-- cantrips, old Tier 2 -> Tier 1, ... old Tier 10 -> Tier 9); the old Super-Tier stays Super-Tier.
-- Each spell opens at the first level of its new tier. earned = true -> signature spell.
--------------------------------------------------------------------------------
local OVERLORD = {
  -- Tier 0 (Cantrips), levels 1-6
  { 90010,  1, "Magic Arrow" }, { 90030,  1, "Lesser Shield" }, { 90031,  1, "Lesser Healing" }, { 90001,  1, "Flare" },
  -- Tier 1, levels 7-13
  { 90011,  7, "Acid Arrow" }, { 90032,  7, "Greater Resistance" }, { 90033,  7, "Arcane Sight" },
  -- Tier 2, levels 14-20
  { 90002, 14, "Fireball (Overlord)" }, { 90012, 14, "Lightning" }, { 90034, 14, "Fly", true }, { 90035, 14, "Slow" },
  -- Tier 3, levels 21-27
  { 90013, 21, "Crystal Lance" }, { 90036, 21, "Hold Person" }, { 90037, 21, "Greater Magic Seal" },
  -- Tier 4, levels 28-34
  { 90014, 28, "Dragon Lightning" }, { 90038, 28, "Teleportation", true }, { 90039, 28, "Greater Heal" },
  { 90057, 28, "Raise Dead", true },
  -- Tier 5, levels 35-41
  { 90015, 35, "Wall of Force" }, { 90040, 35, "Wall of Skeleton", true }, { 90041, 35, "Call Greater Thunder" },
  -- Tier 6, levels 42-48
  { 90016, 42, "Vermilion Nova" }, { 90042, 42, "Greater Teleportation", true }, { 90043, 42, "Hell Flame" },
  -- Tier 7, levels 49-55
  { 90017, 49, "Astral Smite" }, { 90018, 49, "Energy Drain" }, { 90044, 49, "Greater Lethal" },
  { 90045, 49, "Cry of the Banshee" }, { 90046, 49, "Body of Effulgent Beryl" },
  -- Tier 8, levels 56-62
  { 90019, 56, "Grasp Heart", true }, { 90047, 56, "Nuclear Blast" }, { 90048, 56, "Black Hole" },
  -- Tier 9, levels 63-69
  { 90020, 63, "Reality Slash", true }, { 90049, 63, "Implosion" }, { 90050, 63, "True Death" },
  { 90051, 63, "Temporal Stasis" }, { 90052, 63, "Maximize Magic" }, { 90053, 63, "Meteor Fall" },
  -- Tier 10, levels 70-76: normal WoW high-rank class spells (no Overlord spells land here)
  -- Super-Tier, levels 77-100
  { 90021, 77, "Fallen Down", true }, { 90054, 77, "Creation", true }, { 90055, 77, "Tribute of the Abyss", true },
  { 90056, 77, "Wish of the Stars", true },
}

do
  local list = {}
  for _, sp in ipairs(OVERLORD) do
    list[#list + 1] = { id = sp[1], level = sp[2], name = sp[3], earned = sp[4] and true or false }
  end
  T.Register{ key = "overlord", label = "Overlord tier spell", spells = list }
end

local function refreshCustom()
  -- Registries can be registered by scripts that load after this one; (re)build lazily.
  for _, reg in ipairs(T.registries) do
    if not registeredKeys[reg.key] then
      registeredKeys[reg.key] = true
      for _, sp in ipairs(reg.spells) do
        addEntry({ id = sp.id, level = sp.level, classId = reg.classId, earned = sp.earned and true or false,
                   team = 0, name = sp.name, kind = reg.key, source = reg.label, learnHint = reg.learnHint })
      end
    end
  end
end

local function teamOf(player)
  local ok, t = pcall(function() return player:GetTeam() end)
  if not ok then return 0 end
  return (t == 0) and 1 or 2 -- TeamId: 0 = Alliance, 1 = Horde
end

local function appliesTo(player, e)
  if e.classId and e.classId ~= player:GetClass() then return false end
  if e.team and e.team ~= 0 and e.team ~= teamOf(player) then return false end
  return true
end

local function unlocked(player, e)
  local level = player:GetLevel()
  return level >= e.level and T.TierForLevel(level) >= e.tier
end

--------------------------------------------------------------------------------
-- Earned-spell record (characters.fg_earned_spell)
--------------------------------------------------------------------------------
local earnedCache = {}   -- guid -> { [spellId] = true }
local dbOk = nil         -- nil unknown, true/false

local function guidOf(player) return player:GetGUIDLow() end

local function loadEarned(player)
  local g = guidOf(player)
  if earnedCache[g] then return earnedCache[g] end
  local set = {}
  local ok, q = pcall(function() return CharDBQuery("SELECT spell FROM fg_earned_spell WHERE guid = " .. g) end)
  if ok then
    dbOk = true
    if q then
      repeat set[q:GetUInt32(0)] = true until not q:NextRow()
    end
  else
    dbOk = false
  end
  earnedCache[g] = set
  return set
end

local function hasEarned(player, e)
  local set = loadEarned(player)
  if set[e.id] then return true end
  -- Earning one rank of a ranked spell (e.g. Resurrection Rank 1) earns the later ranks too.
  for _, o in ipairs(CATALOG) do
    if o.earned and o.group == e.group and o.kind == e.kind and set[o.id] then return true end
  end
  return false
end

local function recordEarned(player, spellId, source)
  local g = guidOf(player)
  loadEarned(player)[spellId] = true
  pcall(function()
    CharDBExecute(string.format("REPLACE INTO fg_earned_spell (guid, spell, source) VALUES (%d, %d, '%s')",
      g, spellId, tostring(source or "unknown"):gsub("[^%w_%-]", "")))
  end)
end

--------------------------------------------------------------------------------
-- Enforcement: take back earned stock spells that were auto-learned / bought but not earned
--------------------------------------------------------------------------------
local function enforceStockEarned(player)
  refreshCustom()
  if isBot(player) then return end
  loadEarned(player)
  if dbOk == false then return end -- table missing: do not touch anyone's spells
  local removed = {}
  for _, e in ipairs(CATALOG) do
    if e.kind == "stock" and e.earned and e.classId == player:GetClass() and knows(player, e.id) then
      if not hasEarned(player, e) then
        pcall(function() player:RemoveSpell(e.id) end)
        removed[#removed + 1] = e.name
      end
    end
  end
  if #removed > 0 then
    say(player, TAG .. "These special spells must be earned: |cffffd100" .. table.concat(removed, ", ")
      .. "|r. Learn them from " .. WHERE .. " once you reach their tier (|cffffd100#tier earned|r).")
  end
end

-- Higher ranks of an earned ranked spell arrive automatically once the first rank was earned.
local function upgradeEarnedRanks(player)
  if isBot(player) then return end
  local set = loadEarned(player)
  for _, e in ipairs(CATALOG) do
    if e.earned and appliesTo(player, e) and unlocked(player, e) and not knows(player, e.id) and hasEarned(player, e) then
      recordEarned(player, e.id, "rank")
      pcall(function() player:LearnSpell(e.id) end)
    end
  end
  return set
end

--------------------------------------------------------------------------------
-- Granting earned spells (Archivist Pell, trainers, quests, tomes)
--------------------------------------------------------------------------------
-- Returns true if learned, plus a message.
function T.GrantEarned(player, spellId, source)
  refreshCustom()
  local e = BY_ID[spellId]
  if not e or not e.earned then return false, "That is not an earned spell." end
  if not appliesTo(player, e) then return false, e.name .. " is not for your class or faction." end
  if not unlocked(player, e) then
    return false, e.name .. " needs " .. T.TierName(e.tier) .. " (level " .. math.max(e.level, T.MinLevel(e.tier)) .. ")."
  end
  recordEarned(player, spellId, source or "grant")
  if not knows(player, spellId) then pcall(function() player:LearnSpell(spellId) end) end
  return true, "You earned " .. e.name .. "."
end

-- Grant every earned spell in a named group (e.g. "Summon Imp", "Bear Form", "Resurrection").
function T.GrantEarnedGroup(player, group, source)
  refreshCustom()
  local n = 0
  for _, e in ipairs(CATALOG) do
    if e.earned and e.group == group and appliesTo(player, e) and unlocked(player, e) then
      if T.GrantEarned(player, e.id, source) then n = n + 1 end
    end
  end
  return n
end

local function teachEarned(player)
  refreshCustom()
  local learned, locked = {}, 0
  for _, e in ipairs(CATALOG) do
    if e.earned and appliesTo(player, e) and not knows(player, e.id) then
      if unlocked(player, e) then
        recordEarned(player, e.id, "archivist")
        local ok = pcall(function() player:LearnSpell(e.id) end)
        if ok then learned[#learned + 1] = e.name .. " (" .. T.TierName(e.tier) .. ")" end
      else
        locked = locked + 1
      end
    end
  end
  if #learned > 0 then
    say(player, TAG .. "You earned " .. #learned .. " special spell(s):")
    sayLines(player, "|cff88ff88", learned, "|r")
  else
    say(player, TAG .. "There are no earned spells waiting for you at your tier.")
  end
  if locked > 0 then
    say(player, TAG .. locked .. " more earned spell(s) open at higher tiers. Type |cffffd100#tier earned|r to see them.")
  end
end

--------------------------------------------------------------------------------
-- Core spells
--------------------------------------------------------------------------------
local function syncCore(player, quiet)
  refreshCustom()
  T.AutoLearnCore(player, quiet)
end

--------------------------------------------------------------------------------
-- #tier display
--------------------------------------------------------------------------------
local function header(player)
  local level = player:GetLevel()
  local t = T.TierForLevel(level)
  local info = T.TierInfo(t)
  say(player, TAG .. "Level " .. level .. ": you are |cffffd100" .. info[2] .. "|r (levels " .. info[3] .. "-" .. info[4] .. ").")
  local nxtLevel, nxtTier = T.NextTierLevel(level)
  if nxtLevel then
    say(player, "Next: " .. T.TierName(nxtTier) .. " at level " .. nxtLevel .. " (" .. (nxtLevel - level) .. " level(s) to go).")
  else
    say(player, "You have reached the highest tier.")
  end
end

local function mark(player, e)
  if knows(player, e.id) then return "*|cff88ff88" .. e.name .. "|r" end
  if e.earned then return "|cffff8800" .. e.name .. " (earn)|r" end
  return "|cffffd100" .. e.name .. "|r"
end

local function showAll(player)
  refreshCustom()
  header(player)
  local level = player:GetLevel()
  local myTier = T.TierForLevel(level)
  for tier = 0, myTier do
    local core, earned = {}, {}
    for _, e in ipairs(CATALOG) do
      if e.tier == tier and appliesTo(player, e) and level >= e.level then
        if e.earned then earned[#earned + 1] = mark(player, e) else core[#core + 1] = mark(player, e) end
      end
    end
    if #core > 0 or #earned > 0 then
      say(player, "|cff66ccff-- " .. T.TierName(tier) .. " --|r")
      sayLines(player, "  Core: ", core)
      sayLines(player, "  Earned: ", earned)
    end
  end
  say(player, "(* = learned, gold = core not learned yet, orange = earned spell not learned yet. Stock list shows your own class.)")
end

local function showEarned(player)
  refreshCustom()
  header(player)
  local shown = 0
  for tier = 0, 11 do
    local items = {}
    for _, e in ipairs(CATALOG) do
      if e.earned and e.tier == tier and appliesTo(player, e) then
        local status
        if knows(player, e.id) then
          status = "*|cff88ff88" .. e.name .. "|r"
        elseif unlocked(player, e) then
          status = "|cffff8800" .. e.name .. " - ready to earn|r"
        else
          status = "|cffaaaaaa" .. e.name .. " - " .. T.TierName(tier) .. ", level " .. math.max(e.level, T.MinLevel(tier)) .. "|r"
        end
        items[#items + 1] = status .. " |cff888888[" .. e.source .. "]|r"
      end
    end
    if #items > 0 then
      sayLines(player, T.TierName(tier) .. ": ", items)
      shown = shown + #items
    end
  end
  if shown == 0 then say(player, TAG .. "No earned spells are listed for your class.") end
  say(player, TAG .. "Learn ready earned spells from " .. WHERE .. ", or type |cffffd100#tier learn|r.")
end

local function showSummary(player)
  refreshCustom()
  header(player)
  local coreKnown, coreTotal, earnedKnown, earnedReady, earnedLocked = 0, 0, 0, 0, 0
  for _, e in ipairs(CATALOG) do
    if appliesTo(player, e) then
      local k = knows(player, e.id)
      if e.earned then
        if k then earnedKnown = earnedKnown + 1
        elseif unlocked(player, e) then earnedReady = earnedReady + 1
        else earnedLocked = earnedLocked + 1 end
      elseif unlocked(player, e) then
        coreTotal = coreTotal + 1
        if k then coreKnown = coreKnown + 1 end
      end
    end
  end
  say(player, TAG .. "Core spells unlocked: " .. coreKnown .. "/" .. coreTotal .. " learned. Earned spells: "
    .. earnedKnown .. " learned, |cffff8800" .. earnedReady .. " ready to earn|r, " .. earnedLocked .. " at higher tiers.")
  if earnedReady > 0 then
    say(player, TAG .. "Visit " .. WHERE .. " to learn your ready earned spells.")
  end
  say(player, TAG .. "|cffffd100#tier all|r lists unlocked spells, |cffffd100#tier earned|r lists earned spells.")
end

local function trim(s) return (s or ""):lower():gsub("^%s+", ""):gsub("%s+$", ""):gsub("%s+", " ") end

RegisterPlayerEvent(18, function(event, player, msg)
  local cmd = trim(msg)
  if cmd == "#tier" then showSummary(player) return false end
  if cmd == "#tier all" then showAll(player) return false end
  if cmd == "#tier earned" then showEarned(player) return false end
  if cmd == "#tier learn" then teachEarned(player) return false end
  if cmd:match("^#tier ") then
    say(player, TAG .. "Commands: #tier, #tier all, #tier earned, #tier learn")
    return false
  end
end)

--------------------------------------------------------------------------------
-- Archivist Pell
--------------------------------------------------------------------------------
RegisterCreatureGossipEvent(ARCHIVIST, 1, function(event, player, creature)
  player:GossipClearMenu()
  player:GossipMenuAddItem(0, "What Magic Tier am I?", 0, 1)
  player:GossipMenuAddItem(0, "Show the spells my tiers have unlocked.", 0, 2)
  player:GossipMenuAddItem(0, "Show the special spells I must earn.", 0, 5)
  player:GossipMenuAddItem(3, "Teach me the special (earned) spells I have unlocked.", 0, 4)
  player:GossipMenuAddItem(0, "Explain the Magic Tiers.", 0, 3)
  player:GossipSendMenu(TEXT, creature)
end)

RegisterCreatureGossipEvent(ARCHIVIST, 2, function(event, player, creature, sender, intid)
  if intid == 1 then
    showSummary(player)
  elseif intid == 2 then
    showAll(player)
  elseif intid == 3 then
    say(player, TAG .. "Magic rises one tier every 7 levels, from Tier 0 (Cantrips) to Tier 10, then Super-Tier from level 77.")
    for _, t in ipairs(T.TIERS) do
      say(player, t[2] .. ": levels " .. t[3] .. "-" .. t[4])
    end
    say(player, TAG .. "Core spells are learned automatically as you reach each tier. Special spells must be earned from me or from quests and tomes.")
  elseif intid == 4 then
    teachEarned(player)
  elseif intid == 5 then
    showEarned(player)
  end
  player:GossipComplete()
end)

--------------------------------------------------------------------------------
-- Login, level-up, spell learning
--------------------------------------------------------------------------------
local function syncAll(player, quiet)
  syncCore(player, quiet)
  upgradeEarnedRanks(player)
  enforceStockEarned(player)
end

RegisterPlayerEvent(3, function(event, player) -- login
  earnedCache[guidOf(player)] = nil
  syncAll(player, false)
end)

RegisterPlayerEvent(13, function(event, player, oldLevel) -- level change
  local newLevel = player:GetLevel()
  oldLevel = oldLevel or (newLevel - 1)
  syncAll(player, false)
  if newLevel > oldLevel then
    local before, now = T.TierForLevel(oldLevel), T.TierForLevel(newLevel)
    if now > before then
      say(player, TAG .. "Your magic has risen to |cffffd100" .. T.TierName(now) .. "|r!")
      local ready = 0
      refreshCustom()
      for _, e in ipairs(CATALOG) do
        if e.earned and appliesTo(player, e) and unlocked(player, e) and not knows(player, e.id) then ready = ready + 1 end
      end
      if ready > 0 then
        say(player, TAG .. ready .. " special spell(s) can now be earned. Type |cffffd100#tier earned|r to see where.")
      end
    end
  end
end)

-- Learning an earned stock spell from mod-learn-spells or a class trainer does not count as earning it.
RegisterPlayerEvent(44, function(event, player, spellId) -- learned spell
  refreshCustom()
  local e = BY_ID[spellId]
  if not e or not e.earned or e.kind ~= "stock" or isBot(player) then return end
  if dbOk == false then return end
  if hasEarned(player, e) then return end
  -- Defer one tick so the learn transaction finishes before the spell is removed.
  local function takeBack()
    if hasEarned(player, e) then return end
    if knows(player, e.id) then
      pcall(function() player:RemoveSpell(e.id) end)
      say(player, TAG .. "|cffffd100" .. e.name .. "|r is an earned spell. Learn it from " .. WHERE
        .. " once you reach " .. T.TierName(e.tier) .. ".")
    end
  end
  if CreateLuaEvent then CreateLuaEvent(takeBack, 100, 1) else takeBack() end
end)

-- Spell tomes: fill in the item entry -> earned spell id once tome items exist.
-- The tome is only consumed by the normal item use; the spell is granted only if the tier is reached.
T.TOMES = T.TOMES or {
  -- [900200] = 90034, -- example: Tome of Fly -> Overlord Fly
}

for itemId, spellId in pairs(T.TOMES) do
  RegisterItemEvent(itemId, 2, function(event, player, item, target)
    local ok, msg = T.GrantEarned(player, spellId, "tome")
    say(player, TAG .. msg)
    if not ok then return false end
  end)
end

-- Quests: quest id -> list of earned spell ids granted when the quest is turned in.
T.QUEST_REWARDS = T.QUEST_REWARDS or {
  -- [900110] = { 697 }, -- example: Voidwalker quest -> Summon Voidwalker
}

local function checkQuestRewards(player)
  for questId, spells in pairs(T.QUEST_REWARDS) do
    local ok, done = pcall(function() return player:GetQuestRewardStatus(questId) end)
    if ok and done then
      for _, sid in ipairs(spells) do
        local e = BY_ID[sid]
        if e and not loadEarned(player)[sid] then
          local granted, msg = T.GrantEarned(player, sid, "quest")
          if granted then say(player, TAG .. msg) end
        end
      end
    end
  end
end

RegisterPlayerEvent(3, function(event, player) checkQuestRewards(player) end)
RegisterPlayerEvent(13, function(event, player) checkQuestRewards(player) end)

-- Exposed for tests / other scripts.
T.Catalog = CATALOG
T.EntryById = BY_ID
T.SyncAll = syncAll
T.TeachEarned = teachEarned
