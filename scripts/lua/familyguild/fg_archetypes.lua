-- Family Guild: 4 Base Adventurer Archetypes (Overlord / Adventurers' Guild)
-- Maps each character to one of four base archetypes aligned with native 3.3.5a resource bars:
--   1. Mystic     (Mana)
--   2. Vanguard   (Rage)
--   3. Skirmisher (Energy)
--   4. Runeblade  (Runes & Runic Power)
--
-- Persisted in acore_characters.fg_character_archetype (auto-defaults from class power bar).
-- Chat: #archetype | #archetype list | #archetype set <name> | #archetype reset

FG_Archetypes = FG_Archetypes or {}
local A = FG_Archetypes

local TAG = "|cff9470f5[Archetype]|r "
local TEXT_ID = 68

A.LIST = {
  {
    key = "MYSTIC",
    name = "Mystic",
    resource = "Mana",
    powerType = 0,
    color = "66ccff",
    summary = "Arcane, divine, and primal casters who channel tiered magic through Mana.",
  },
  {
    key = "VANGUARD",
    name = "Vanguard",
    resource = "Rage",
    powerType = 1,
    color = "ff5555",
    summary = "Frontline champions and berserkers who fuel martial arts through Rage.",
  },
  {
    key = "SKIRMISHER",
    name = "Skirmisher",
    resource = "Energy",
    powerType = 3,
    color = "ffd100",
    summary = "Agile strikers, scouts, and martial artists powered by swift Energy.",
  },
  {
    key = "RUNEBLADE",
    name = "Runeblade",
    resource = "Runes & Runic Power",
    powerType = 6,
    color = "c48aff",
    summary = "Spellblades and runic knights weaving martial strikes with Runes & Runic Power.",
  },
}

A.BY_KEY = {}
for _, info in ipairs(A.LIST) do
  A.BY_KEY[info.key] = info
end

-- All 15 Family Guild classes (1-15: stock 1-11 + Runecaster 10, Bard 12, Monk 13, Necromancer 14, Barbarian 15)
A.CLASS_DEFAULT = {
  [1]  = "VANGUARD",   -- Warrior (Rage)
  [2]  = "MYSTIC",     -- Paladin (Mana)
  [3]  = "MYSTIC",     -- Hunter (Mana in 3.3.5a)
  [4]  = "SKIRMISHER", -- Rogue (Energy)
  [5]  = "MYSTIC",     -- Priest (Mana)
  [6]  = "RUNEBLADE",  -- Death Knight (Runes + Runic Power)
  [7]  = "MYSTIC",     -- Shaman (Mana)
  [8]  = "MYSTIC",     -- Mage (Mana)
  [9]  = "MYSTIC",     -- Warlock (Mana)
  [10] = "MYSTIC",     -- Runecaster (Mana)
  [11] = "MYSTIC",     -- Druid (Mana)
  [12] = "MYSTIC",     -- Bard (Mana)
  [13] = "SKIRMISHER", -- Monk (Energy)
  [14] = "MYSTIC",     -- Necromancer (Mana)
  [15] = "VANGUARD",   -- Barbarian (Rage)
}

local cache = {}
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
  local ok, q = pcall(function()
    return CharDBQuery("SELECT 1 FROM fg_character_archetype LIMIT 1")
  end)
  dbAvailable = ok
  return dbAvailable
end

function A.DefaultForClass(classId)
  return A.CLASS_DEFAULT[classId] or "MYSTIC"
end

function A.GetInfo(key)
  if not key then return A.BY_KEY.MYSTIC end
  return A.BY_KEY[tostring(key):upper()] or A.BY_KEY.MYSTIC
end

function A.NormalizeKey(input)
  if not input then return nil end
  local k = tostring(input):gsub("^%s+", ""):gsub("%s+$", ""):upper()
  if A.BY_KEY[k] then return k end
  return nil
end

local function loadFromDb(guid)
  if not hasDbTable() then return nil end
  local ok, q = pcall(function()
    return CharDBQuery("SELECT archetype, locked_override FROM fg_character_archetype WHERE guid = " .. tostring(guid))
  end)
  if ok and q then
    local key = A.NormalizeKey(q:GetString(0))
    local ov = (q:GetUInt32(1) or 0) == 1
    if key then return { key = key, isOverride = ov } end
  end
  return nil
end

local function saveToDb(guid, key, isOverride)
  if not hasDbTable() or type(CharDBExecute) ~= "function" then return end
  local ov = isOverride and 1 or 0
  pcall(function()
    CharDBExecute(string.format(
      "INSERT INTO fg_character_archetype (guid, archetype, locked_override) VALUES (%u, '%s', %u) " ..
      "ON DUPLICATE KEY UPDATE archetype = VALUES(archetype), locked_override = VALUES(locked_override)",
      guid, key, ov
    ))
  end)
end

function A.Get(player)
  local guid = player:GetGUIDLow()
  local rec = cache[guid]
  if not rec then
    rec = loadFromDb(guid)
    if not rec then
      local defKey = A.DefaultForClass(player:GetClass())
      rec = { key = defKey, isOverride = false }
      saveToDb(guid, defKey, false)
    end
    cache[guid] = rec
  end
  return A.GetInfo(rec.key), rec.isOverride
end

function A.Set(player, keyInput, isOverride)
  local key = A.NormalizeKey(keyInput)
  if not key then return false, nil end
  local guid = player:GetGUIDLow()
  local ov = (isOverride == nil) and true or (isOverride == true)
  cache[guid] = { key = key, isOverride = ov }
  saveToDb(guid, key, ov)
  if type(FG_PushPlateBadge) == "function" then
    FG_PushPlateBadge(player)
  end
  return true, A.GetInfo(key)
end

function A.Reset(player)
  local defKey = A.DefaultForClass(player:GetClass())
  return A.Set(player, defKey, false)
end

function A.TierSummary(player)
  if FG_Tiers and FG_Tiers.TierForLevel then
    local lvl = player:GetLevel()
    local tier = FG_Tiers.TierForLevel(lvl)
    return FG_Tiers.TierName(tier), tier
  end
  return "Tier 1", 1
end

function A.Show(player)
  local info, isOverride = A.Get(player)
  local tierName = A.TierSummary(player)
  local mode = isOverride and "custom selection" or "class default"
  player:SendBroadcastMessage(string.format(
    "%s|cff%s%s|r (%s) — %s | Castable Magic: |cffffd100%s|r",
    TAG, info.color, info.name, info.resource, mode, tierName
  ))
  player:SendBroadcastMessage("  " .. info.summary)
  player:SendBroadcastMessage("  Use |cffffd100#archetype list|r or |cffffd100#archetype set <name>|r (or visit any Adventurers' Guild Receptionist).")
end

function A.ShowList(player)
  local current = A.Get(player)
  player:SendBroadcastMessage(TAG .. "Four Base Adventurer Archetypes (one per 3.3.5a resource bar):")
  for _, info in ipairs(A.LIST) do
    local mark = (info.key == current.key) and " |cff88ff88[Active]|r" or ""
    player:SendBroadcastMessage(string.format(
      "  |cff%s%s|r (%s)%s — %s",
      info.color, info.name, info.resource, mark, info.summary
    ))
  end
end

-- Reusable gossip helper for Receptionists & Sanctuary Trainer
-- baseActionId: allocates baseActionId+1 .. baseActionId+4 for the 4 archetypes, +5 for reset
function A.AddSwitchMenu(player, baseActionId)
  local current = A.Get(player)
  for idx, info in ipairs(A.LIST) do
    local suffix = (info.key == current.key) and " [Active]" or ""
    player:GossipMenuAddItem(
      3,
      string.format("Archetype: %s (%s)%s", info.name, info.resource, suffix),
      1,
      baseActionId + idx
    )
  end
  player:GossipMenuAddItem(3, "Reset Archetype to Class Default", 1, baseActionId + 5)
end

function A.HandleSwitchAction(player, intid, baseActionId)
  local offset = intid - baseActionId
  if offset >= 1 and offset <= #A.LIST then
    local target = A.LIST[offset]
    A.Set(player, target.key, true)
    player:SendBroadcastMessage(string.format(
      "%sYour Base Archetype is now |cff%s%s|r (%s).",
      TAG, target.color, target.name, target.resource
    ))
    return true
  elseif offset == 5 then
    local _, info = A.Reset(player)
    player:SendBroadcastMessage(string.format(
      "%sReset to class default: |cff%s%s|r (%s).",
      TAG, info.color, info.name, info.resource
    ))
    return true
  end
  return false
end

-- Events: login initialization, logout cache cleanup, chat commands
RegisterPlayerEvent(3, function(event, player)
  if isBot(player) then return end
  A.Get(player)
end)

RegisterPlayerEvent(4, function(event, player)
  if not player then return end
  cache[player:GetGUIDLow()] = nil
end)

RegisterPlayerEvent(18, function(event, player, msg)
  if not msg or msg:sub(1, 10) ~= "#archetype" then return end
  local rest = msg:sub(11):gsub("^%s+", ""):gsub("%s+$", "")
  if rest == "" then
    A.Show(player)
    return false
  elseif rest:lower() == "list" then
    A.ShowList(player)
    return false
  elseif rest:lower() == "reset" then
    local _, info = A.Reset(player)
    player:SendBroadcastMessage(string.format(
      "%sReset to class default: |cff%s%s|r (%s).",
      TAG, info.color, info.name, info.resource
    ))
    return false
  elseif rest:lower():sub(1, 4) == "set " then
    local arg = rest:sub(5)
    local ok, info = A.Set(player, arg, true)
    if ok then
      player:SendBroadcastMessage(string.format(
        "%sBase Archetype set to |cff%s%s|r (%s).",
        TAG, info.color, info.name, info.resource
      ))
    else
      player:SendBroadcastMessage(TAG .. "Unknown archetype '" .. arg .. "'. Valid: mystic, vanguard, skirmisher, runeblade.")
    end
    return false
  end
  player:SendBroadcastMessage(TAG .. "Usage: #archetype | #archetype list | #archetype set <mystic|vanguard|skirmisher|runeblade> | #archetype reset")
  return false
end)
