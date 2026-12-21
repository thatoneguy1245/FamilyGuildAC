-- Family Guild: Boss & NPC Spells for Players (90070-90085).
-- Player-safe versions of iconic boss/NPC spells (Lich King, Kel'Thuzad, dragons, Malygos,
-- Mimiron, Algalon, XT-002 ...), unlocked by Magic Tier level like the Overlord tier spells.
--
-- Chat commands:
--   #boss        / #boss list   -- list all 16 boss spells, unlock level/tier, and learned status
--   #boss learn                 -- learn every boss spell unlocked at or below your current level
--
-- Archivist Pell (900014): Eluna keeps only ONE gossip handler per creature event, and
-- fg_magic_tiers.lua already owns Archivist Pell's gossip menu. A second handler here would
-- replace the Magic Tiers menu, so boss spells are learned with #boss learn for now. Adding a
-- "Teach me my unlocked boss spells." line to Pell means adding one menu item inside
-- fg_magic_tiers.lua, which Overlord Spell Pack 2 (PR #15) is also editing; do that after it merges.
-- Also announces newly unlocked boss spells when you level up.


-- Magic Tier minimum levels (same table as fg_magic_tiers.lua).
local TIER_MIN = { 1, 5, 10, 17, 24, 31, 38, 47, 57, 70, 90 }
local TIER_NAME = { "Tier 1", "Tier 2", "Tier 3", "Tier 4", "Tier 5", "Tier 6", "Tier 7",
                    "Tier 8", "Tier 9", "Tier 10", "Super-Tier" }

-- { spellId, tier, name, source }
local BOSS_SPELLS = {
  { 90070,  4, "Lichbound Chains",   "Chains of Ice visual" },
  { 90071,  5, "Frost Breath",       "Sindragosa" },
  { 90072,  6, "Deep Flame Breath",  "Dragon Flame Breath" },
  { 90073,  6, "Harvest Soul",       "Lich King" },
  { 90074,  7, "Frost Blast",        "Kel'Thuzad" },
  { 90075,  7, "Eye Beam",           "Tharon'ja" },
  { 90076,  8, "Soul Reaper",        "Lich King" },
  { 90077,  8, "Arcane Storm",       "Malygos" },
  { 90078,  8, "Shadow Fissure",     "Obsidian Sanctum" },
  { 90079,  9, "Remorseless Winter", "Lich King" },
  { 90080,  9, "Shadow Trap",        "Lich King encounter" },
  { 90081,  9, "Lava Surge",         "Lava Burst visual" },
  { 90082, 10, "Defile",             "Lich King" },
  { 90083, 10, "Plasma Blast",       "Mimiron" },
  { 90084, 10, "Gravity Crush",      "XT-002 Gravity Bomb visual" },
  { 90085, 11, "Cosmic Smash",       "Algalon" },
}

local function tierForLevel(level)
  local t = 1
  for i, min in ipairs(TIER_MIN) do
    if level >= min then t = i end
  end
  return t
end

local function knows(player, spellId)
  local ok, res = pcall(function() return player:HasSpell(spellId) end)
  return ok and res
end

local function say(player, text)
  player:SendBroadcastMessage(text)
end

local function showBossSpells(player)
  local level = player:GetLevel()
  local tier = tierForLevel(level)
  say(player, "|cffb388ff[Boss Magic]|r Boss & NPC spells for players (Level " .. level .. ", " .. TIER_NAME[tier] .. "):")
  for _, sp in ipairs(BOSS_SPELLS) do
    local id, t, name, src = sp[1], sp[2], sp[3], sp[4]
    local status
    if knows(player, id) then
      status = "|cff88ff88*Learned|r"
    elseif tier >= t then
      status = "|cffffd100Unlocked|r"
    else
      status = "|cffaaaaaa" .. TIER_NAME[t] .. " (Lvl " .. TIER_MIN[t] .. ")|r"
    end
    say(player, string.format("  [%d] %-11s %-19s (%s) - %s", id, TIER_NAME[t], name, src, status))
  end
  say(player, "|cffb388ff[Boss Magic]|r Type |cffffd100#boss learn|r to learn your unlocked boss spells.")
end

local function teachBossSpells(player)
  local tier = tierForLevel(player:GetLevel())
  local learned = {}
  for _, sp in ipairs(BOSS_SPELLS) do
    local id, t, name = sp[1], sp[2], sp[3]
    if tier >= t and not knows(player, id) then
      local ok = pcall(function() player:LearnSpell(id) end)
      if ok then
        learned[#learned + 1] = name .. " (" .. TIER_NAME[t] .. ")"
      end
    end
  end
  local who = "Learned"
  if #learned > 0 then
    say(player, "|cffb388ff[Boss Magic]|r " .. who .. ": |cff88ff88" .. table.concat(learned, ", ") .. "|r.")
  else
    say(player, "|cffb388ff[Boss Magic]|r You already know every boss spell unlocked at " .. TIER_NAME[tier] .. ".")
  end
end

local function onChat(event, player, msg)
  local cmd = (msg or ""):lower():gsub("^%s+", ""):gsub("%s+$", "")
  if cmd == "#boss" or cmd == "#boss list" then
    showBossSpells(player)
    return false
  elseif cmd == "#boss learn" then
    teachBossSpells(player, false)
    return false
  end
end

local function onLevelChange(event, player, oldLevel)
  local newLevel = player:GetLevel()
  if not oldLevel or newLevel <= oldLevel then return end
  local before, now = tierForLevel(oldLevel), tierForLevel(newLevel)
  if now <= before then return end
  local unlocked = {}
  for _, sp in ipairs(BOSS_SPELLS) do
    if sp[2] > before and sp[2] <= now then
      unlocked[#unlocked + 1] = sp[3]
    end
  end
  if #unlocked > 0 then
    say(player, "|cffb388ff[Boss Magic]|r New boss spells unlocked: |cffffd100" .. table.concat(unlocked, ", ") .. "|r! Type |cffffd100#boss learn|r to learn them.")
  end
end

RegisterPlayerEvent(13, onLevelChange) -- PLAYER_EVENT_ON_LEVEL_CHANGE
RegisterPlayerEvent(18, onChat)        -- PLAYER_EVENT_ON_CHAT
