-- Family Guild: D&D 3.5e Playable Spellbook (90300-90384)
-- Arcane (Wizard/Sorcerer), Divine (Cleric/Paladin) and Nature (Druid/Ranger) spells that are not
-- already covered by stock WoW 3.3.5a or the Overlord Spell Packs. Open to every class.
--
-- Chat commands:
--   #dnd                          -- summary: how many spellbook spells you have unlocked / learned
--   #dnd list                     -- list every spellbook spell with unlock level and status
--   #dnd list arcane|divine|nature -- list one tradition only
--   #dnd learn                    -- learn every spellbook spell unlocked at or below your level
--
-- Also announces newly unlocked spellbook spells when you level up, and reminds you on login
-- if unlocked spells are still unlearned. Unlock levels follow the Magic Tiers (see #tier).

-- { spellId, unlock level, name, tradition, tier name }
local SPELLS = {
  -- Arcane
  { 90300,  1, "Shocking Grasp", "Arcane", "Tier 1" },
  { 90301,  1, "Color Spray", "Arcane", "Tier 1" },
  { 90302,  1, "Grease", "Arcane", "Tier 1" },
  { 90303,  1, "Sleep", "Arcane", "Tier 1" },
  { 90304,  5, "Ray of Enfeeblement", "Arcane", "Tier 2" },
  { 90305,  5, "Expeditious Retreat", "Arcane", "Tier 2" },
  { 90306,  5, "Glitterdust", "Arcane", "Tier 2" },
  { 90307,  5, "Blur", "Arcane", "Tier 2" },
  { 90309,  5, "Acidic Sphere", "Arcane", "Tier 2" },
  { 90312,  5, "Chromatic Orb", "Arcane", "Tier 2" },
  { 90314,  5, "Chill Touch", "Arcane", "Tier 2" },
  { 90308, 10, "Web", "Arcane", "Tier 3" },
  { 90310, 10, "Haste", "Arcane", "Tier 3" },
  { 90311, 10, "Stinking Cloud", "Arcane", "Tier 3" },
  { 90318, 10, "Ghoul Touch", "Arcane", "Tier 3" },
  { 90313, 17, "Stoneskin", "Arcane", "Tier 4" },
  { 90315, 17, "Black Tentacles", "Arcane", "Tier 4" },
  { 90329, 17, "Contagion", "Arcane", "Tier 4" },
  { 90316, 24, "Cloudkill", "Arcane", "Tier 5" },
  { 90317, 24, "Cone of Enervation", "Arcane", "Tier 5" },
  { 90319, 31, "Disintegrate", "Arcane", "Tier 6" },
  { 90320, 31, "Globe of Invulnerability", "Arcane", "Tier 6" },
  { 90321, 31, "Flesh to Stone", "Arcane", "Tier 6" },
  { 90330, 31, "Waves of Exhaustion", "Arcane", "Tier 6" },
  { 90322, 38, "Prismatic Spray", "Arcane", "Tier 7" },
  { 90323, 38, "Finger of Death", "Arcane", "Tier 7" },
  { 90331, 38, "Waves of Fatigue", "Arcane", "Tier 7" },
  { 90324, 47, "Polar Ray", "Arcane", "Tier 8" },
  { 90325, 47, "Sunburst", "Arcane", "Tier 8" },
  { 90326, 47, "Horrid Wilting", "Arcane", "Tier 8" },
  { 90327, 57, "Power Word: Stun", "Arcane", "Tier 9" },
  { 90328, 57, "Power Word: Kill", "Arcane", "Tier 9" },
  -- Divine
  { 90340,  1, "Doom", "Divine", "Tier 1" },
  { 90343,  5, "Aid", "Divine", "Tier 2" },
  { 90344,  5, "Divine Favor", "Divine", "Tier 2" },
  { 90345,  5, "Sanctuary", "Divine", "Tier 2" },
  { 90341, 10, "Sound Burst", "Divine", "Tier 3" },
  { 90349, 17, "Shield Other", "Divine", "Tier 4" },
  { 90350, 17, "Death Ward", "Divine", "Tier 4" },
  { 90352, 24, "Righteous Might", "Divine", "Tier 5" },
  { 90353, 31, "Harm", "Divine", "Tier 6" },
  { 90354, 31, "Blade Barrier", "Divine", "Tier 6" },
  { 90356, 38, "Destruction", "Divine", "Tier 7" },
  { 90342, 47, "Holy Word", "Divine", "Tier 8" },
  { 90357, 47, "Holy Aura", "Divine", "Tier 8" },
  -- Nature
  { 90371,  5, "Flame Blade", "Nature", "Tier 2" },
  { 90372,  5, "Heat Metal", "Nature", "Tier 2" },
  { 90373, 10, "Poison", "Nature", "Tier 3" },
  { 90374, 10, "Spike Growth", "Nature", "Tier 3" },
  { 90375, 17, "Sleet Storm", "Nature", "Tier 4" },
  { 90379, 31, "Creeping Doom", "Nature", "Tier 6" },
  { 90380, 38, "Sunbeam", "Nature", "Tier 7" },
  { 90382, 47, "Earthquake", "Nature", "Tier 8" },
  { 90383, 57, "Whirlwind", "Nature", "Tier 9" },
  { 90384, 90, "Storm of Vengeance", "Nature", "Super-Tier" },
}

local TRADITIONS = { arcane = "Arcane", divine = "Divine", nature = "Nature" }
local TAG = "|cffb388ff[3.5e Spellbook]|r"

local function knows(player, spellId)
  local ok, res = pcall(function() return player:HasSpell(spellId) end)
  return ok and res
end

local function say(player, text)
  player:SendBroadcastMessage(text)
end

local function summary(player)
  local level = player:GetLevel()
  say(player, TAG .. " D&D 3.5e Playable Spellbook (level " .. level .. "):")
  for _, trad in ipairs({ "Arcane", "Divine", "Nature" }) do
    local total, unlocked, learned = 0, 0, 0
    for _, sp in ipairs(SPELLS) do
      if sp[4] == trad then
        total = total + 1
        if level >= sp[2] then unlocked = unlocked + 1 end
        if knows(player, sp[1]) then learned = learned + 1 end
      end
    end
    say(player, string.format("  %-7s %2d spells, %2d unlocked, %2d learned   (#dnd list %s)", trad, total, unlocked, learned, trad:lower()))
  end
  say(player, TAG .. " Type |cffffd100#dnd list|r to see spells, |cffffd100#dnd learn|r to learn the ones you have unlocked.")
end

local function listSpells(player, trad)
  local level = player:GetLevel()
  say(player, TAG .. " " .. (trad or "All traditions") .. " (level " .. level .. "):")
  for _, sp in ipairs(SPELLS) do
    if not trad or sp[4] == trad then
      local status
      if knows(player, sp[1]) then
        status = "|cff88ff88*Learned|r"
      elseif level >= sp[2] then
        status = "|cffffd100Unlocked|r"
      else
        status = "|cffaaaaaaLvl " .. sp[2] .. "|r"
      end
      say(player, string.format("  [%d] %-10s Lvl %2d %-26s (%s) - %s", sp[1], sp[5], sp[2], sp[3], sp[4], status))
    end
  end
  say(player, TAG .. " Type |cffffd100#dnd learn|r to learn every unlocked spell.")
end

local function learnSpells(player)
  local level = player:GetLevel()
  local learned = {}
  for _, sp in ipairs(SPELLS) do
    if level >= sp[2] and not knows(player, sp[1]) then
      local ok = pcall(function() player:LearnSpell(sp[1]) end)
      if ok then learned[#learned + 1] = sp[3] end
    end
  end
  if #learned > 0 then
    say(player, TAG .. " Learned " .. #learned .. " spell(s): |cff88ff88" .. table.concat(learned, ", ") .. "|r.")
  else
    say(player, TAG .. " You already know every spellbook spell unlocked at level " .. level .. ".")
  end
end

local function onChat(event, player, msg)
  local cmd = (msg or ""):lower():gsub("^%s+", ""):gsub("%s+$", ""):gsub("%s+", " ")
  if cmd == "#dnd" then summary(player) return false end
  if cmd == "#dnd list" then listSpells(player, nil) return false end
  local t = cmd:match("^#dnd list (%a+)$")
  if t then
    if TRADITIONS[t] then listSpells(player, TRADITIONS[t])
    else say(player, TAG .. " Unknown tradition. Use: #dnd list arcane | divine | nature") end
    return false
  end
  if cmd == "#dnd learn" then learnSpells(player) return false end
  if cmd:match("^#dnd ") then
    say(player, TAG .. " Commands: #dnd, #dnd list [arcane|divine|nature], #dnd learn")
    return false
  end
end

local function onLevelChange(event, player, oldLevel)
  local newLevel = player:GetLevel()
  oldLevel = oldLevel or (newLevel - 1)
  if newLevel <= oldLevel then return end
  local newly = {}
  for _, sp in ipairs(SPELLS) do
    if sp[2] > oldLevel and sp[2] <= newLevel then
      newly[#newly + 1] = sp[3] .. " (" .. sp[4] .. ")"
    end
  end
  if #newly > 0 then
    say(player, TAG .. " New spellbook spells unlocked at level " .. newLevel .. ": |cffffd100"
      .. table.concat(newly, ", ") .. "|r! Type |cffffd100#dnd learn|r to learn them.")
  end
end

local function onLogin(event, player)
  local level = player:GetLevel()
  local pending = 0
  for _, sp in ipairs(SPELLS) do
    if level >= sp[2] and not knows(player, sp[1]) then pending = pending + 1 end
  end
  if pending > 0 then
    say(player, TAG .. " You have |cffffd100" .. pending .. "|r unlearned spellbook spell(s) unlocked at level "
      .. level .. ". Type |cffffd100#dnd learn|r to learn them.")
  end
end

RegisterPlayerEvent(3, onLogin)        -- PLAYER_EVENT_ON_LOGIN
RegisterPlayerEvent(18, onChat)        -- PLAYER_EVENT_ON_CHAT
RegisterPlayerEvent(13, onLevelChange) -- PLAYER_EVENT_ON_LEVEL_CHANGE
