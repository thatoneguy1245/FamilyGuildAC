-- Family Guild: D&D 3.5e Playable Spellbook (90300-90392, including the 8 Tier 1 cantrips 90385-90392)
-- Arcane (Wizard/Sorcerer), Divine (Cleric/Paladin) and Nature (Druid/Ranger) spells that are not
-- already covered by stock WoW 3.3.5a or the Overlord Spell Packs. Open to every class.
--
-- Chat commands:
--   #dnd                          -- summary: how many spellbook spells you have unlocked / learned
--   #dnd list                     -- list every spellbook spell with unlock level and status
--   #dnd list arcane|divine|nature -- list one tradition only
--   #dnd learn                    -- learn every CORE spellbook spell unlocked at or below your level
--                                 --   (earned signature spells come from Archivist Pell: #tier earned)
--
-- Also announces newly unlocked spellbook spells when you level up, and reminds you on login
-- if unlocked spells are still unlearned.
-- Unlock levels follow the every-7-levels Magic Tier ladder (see #tier): a spellbook spell opens at the
-- first level of its tier. The list is registered with FG_Tiers, so CORE spellbook spells are learned
-- automatically on login / level-up, while EARNED signature spells (last column true) must be learned
-- from Archivist Pell, a trainer, a quest, or a spell tome once their tier is reached.

-- { spellId, unlock level, name, tradition, tier name, earned }
local SPELLS = {
  -- Arcane
  { 90300,  1, "Shocking Grasp", "Arcane", "Tier 1", false },
  { 90301,  1, "Color Spray", "Arcane", "Tier 1", false },
  { 90302,  1, "Grease", "Arcane", "Tier 1", false },
  { 90303,  1, "Sleep", "Arcane", "Tier 1", false },
  { 90304,  8, "Ray of Enfeeblement", "Arcane", "Tier 2", false },
  { 90305,  8, "Expeditious Retreat", "Arcane", "Tier 2", false },
  { 90306,  8, "Glitterdust", "Arcane", "Tier 2", false },
  { 90307,  8, "Blur", "Arcane", "Tier 2", false },
  { 90309,  8, "Acidic Sphere", "Arcane", "Tier 2", false },
  { 90312,  8, "Chromatic Orb", "Arcane", "Tier 2", false },
  { 90314,  8, "Chill Touch", "Arcane", "Tier 2", false },
  { 90308, 15, "Web", "Arcane", "Tier 3", false },
  { 90310, 15, "Haste", "Arcane", "Tier 3", false },
  { 90311, 15, "Stinking Cloud", "Arcane", "Tier 3", false },
  { 90318, 15, "Ghoul Touch", "Arcane", "Tier 3", false },
  { 90313, 22, "Stoneskin", "Arcane", "Tier 4", false },
  { 90315, 22, "Black Tentacles", "Arcane", "Tier 4", false },
  { 90329, 22, "Contagion", "Arcane", "Tier 4", false },
  { 90316, 29, "Cloudkill", "Arcane", "Tier 5", false },
  { 90317, 29, "Cone of Enervation", "Arcane", "Tier 5", false },
  { 90319, 36, "Disintegrate", "Arcane", "Tier 6", true },
  { 90320, 36, "Globe of Invulnerability", "Arcane", "Tier 6", false },
  { 90321, 36, "Flesh to Stone", "Arcane", "Tier 6", true },
  { 90330, 36, "Waves of Exhaustion", "Arcane", "Tier 6", false },
  { 90322, 43, "Prismatic Spray", "Arcane", "Tier 7", true },
  { 90323, 43, "Finger of Death", "Arcane", "Tier 7", true },
  { 90331, 43, "Waves of Fatigue", "Arcane", "Tier 7", false },
  { 90324, 50, "Polar Ray", "Arcane", "Tier 8", false },
  { 90325, 50, "Sunburst", "Arcane", "Tier 8", true },
  { 90326, 50, "Horrid Wilting", "Arcane", "Tier 8", true },
  { 90327, 57, "Power Word: Stun", "Arcane", "Tier 9", true },
  { 90328, 57, "Power Word: Kill", "Arcane", "Tier 9", true },
  -- Cantrips (classic D&D 3.5e 0-level spells): Tier 1, level 1, Core (auto-learned), 5 mana each
  { 90385,  1, "Ray of Frost", "Arcane", "Tier 1", false },
  { 90386,  1, "Acid Splash", "Arcane", "Tier 1", false },
  { 90387,  1, "Light", "Arcane", "Tier 1", false },
  { 90391,  1, "Detect Magic", "Arcane", "Tier 1", false },
  { 90388,  1, "Guidance", "Divine", "Tier 1", false },
  { 90389,  1, "Resistance", "Divine", "Tier 1", false },
  { 90390,  1, "Virtue", "Divine", "Tier 1", false },
  { 90392,  1, "Mending", "Divine", "Tier 1", false },
  -- Divine
  { 90340,  1, "Doom", "Divine", "Tier 1", false },
  { 90343,  8, "Aid", "Divine", "Tier 2", false },
  { 90344,  8, "Divine Favor", "Divine", "Tier 2", false },
  { 90345,  8, "Sanctuary", "Divine", "Tier 2", false },
  { 90341, 15, "Sound Burst", "Divine", "Tier 3", false },
  { 90349, 22, "Shield Other", "Divine", "Tier 4", false },
  { 90350, 22, "Death Ward", "Divine", "Tier 4", false },
  { 90352, 29, "Righteous Might", "Divine", "Tier 5", false },
  { 90353, 36, "Harm", "Divine", "Tier 6", false },
  { 90354, 36, "Blade Barrier", "Divine", "Tier 6", false },
  { 90356, 43, "Destruction", "Divine", "Tier 7", true },
  { 90342, 50, "Holy Word", "Divine", "Tier 8", true },
  { 90357, 50, "Holy Aura", "Divine", "Tier 8", true },
  -- Nature
  { 90371,  8, "Flame Blade", "Nature", "Tier 2", false },
  { 90372,  8, "Heat Metal", "Nature", "Tier 2", false },
  { 90373, 15, "Poison", "Nature", "Tier 3", false },
  { 90374, 15, "Spike Growth", "Nature", "Tier 3", false },
  { 90375, 22, "Sleet Storm", "Nature", "Tier 4", false },
  { 90379, 36, "Creeping Doom", "Nature", "Tier 6", true },
  { 90380, 43, "Sunbeam", "Nature", "Tier 7", true },
  { 90382, 50, "Earthquake", "Nature", "Tier 8", true },
  { 90383, 57, "Whirlwind", "Nature", "Tier 9", true },
  { 90384, 71, "Storm of Vengeance", "Nature", "Super-Tier", true },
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
      elseif level >= sp[2] and sp[6] then
        status = "|cffff8800Earn (|r|cffffd100#tier earned|r|cffff8800)|r"
      elseif level >= sp[2] then
        status = "|cffffd100Unlocked|r"
      else
        status = "|cffaaaaaaLvl " .. sp[2] .. "|r"
      end
      say(player, string.format("  [%d] %-10s Lvl %2d %-26s (%s) - %s", sp[1], sp[5], sp[2], sp[3], sp[4], status))
    end
  end
  say(player, TAG .. " Core spells are learned automatically as you reach each tier (|cffffd100#dnd learn|r also works). Earned spells come from Archivist Pell.")
end

local function learnSpells(player)
  local level = player:GetLevel()
  local learned, earnedWaiting = {}, 0
  for _, sp in ipairs(SPELLS) do
    if level >= sp[2] and not knows(player, sp[1]) then
      if sp[6] then
        earnedWaiting = earnedWaiting + 1
      else
        local ok = pcall(function() player:LearnSpell(sp[1]) end)
        if ok then learned[#learned + 1] = sp[3] end
      end
    end
  end
  if #learned > 0 then
    say(player, TAG .. " Learned " .. #learned .. " spell(s): |cff88ff88" .. table.concat(learned, ", ") .. "|r.")
  else
    say(player, TAG .. " You already know every core spellbook spell unlocked at level " .. level .. ".")
  end
  if earnedWaiting > 0 then
    say(player, TAG .. earnedWaiting .. " earned signature spell(s) are ready. Learn them from Archivist Pell (|cffffd100#tier earned|r).")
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
  if FG_Tiers then FG_Tiers.AutoLearnCore(player, false) end
  local newly = {}
  for _, sp in ipairs(SPELLS) do
    if sp[2] > oldLevel and sp[2] <= newLevel then
      newly[#newly + 1] = sp[3] .. " (" .. sp[4] .. ")"
    end
  end
  if #newly > 0 then
    say(player, TAG .. " New spellbook spells unlocked at level " .. newLevel .. ": |cffffd100"
      .. table.concat(newly, ", ") .. "|r! Core spells are learned automatically; earned spells come from Archivist Pell.")
  end
end

local function onLogin(event, player)
  if FG_Tiers then FG_Tiers.AutoLearnCore(player, true) end
  local level = player:GetLevel()
  local pending, earned = 0, 0
  for _, sp in ipairs(SPELLS) do
    if level >= sp[2] and not knows(player, sp[1]) then
      if sp[6] then earned = earned + 1 else pending = pending + 1 end
    end
  end
  if pending > 0 then
    say(player, TAG .. " You have |cffffd100" .. pending .. "|r unlearned core spellbook spell(s). Type |cffffd100#dnd learn|r to learn them.")
  end
  if earned > 0 then
    say(player, TAG .. " You have |cffff8800" .. earned .. "|r earned signature spell(s) ready. Visit Archivist Pell or type |cffffd100#tier earned|r.")
  end
end

-- Register with the shared Magic Tier ladder so #tier lists the spellbook.
if FG_Tiers then
  local list = {}
  for _, sp in ipairs(SPELLS) do
    list[#list + 1] = { id = sp[1], level = sp[2], name = sp[3], earned = sp[6] and true or false }
  end
  FG_Tiers.Register{ key = "dnd35", label = "D&D 3.5e spellbook", spells = list, learnHint = "#dnd learn" }
end

RegisterPlayerEvent(3, onLogin)        -- PLAYER_EVENT_ON_LOGIN
RegisterPlayerEvent(18, onChat)        -- PLAYER_EVENT_ON_CHAT
RegisterPlayerEvent(13, onLevelChange) -- PLAYER_EVENT_ON_LEVEL_CHANGE
