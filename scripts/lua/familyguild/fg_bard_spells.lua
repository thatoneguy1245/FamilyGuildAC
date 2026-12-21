-- Family Guild Phase 3: Bard Class Spell Trainer & Level-Up Helper (Class ID 12)
-- D&D 3.5e / Overlord-inspired Bardic Music, Sonic Offense, Support, and Control kit.
--
-- Chat commands:
--   #bard        / #bard list   -- list all 16 Bard spells (90120-90135), unlock levels, and learned status
--   #bard learn                 -- teach every Bard spell unlocked at or below your current level (Bards only)
--
-- Also announces newly unlocked Bard songs/spells automatically when a Bard levels up.

local CLASS_BARD = 12

-- { spellId, minLevel, name, category }
local BARD_SPELLS = {
  { 90120,  1, "Sonic Chord",         "Sonic Offense" },
  { 90121,  1, "Inspire Courage",     "Bardic Music"  },
  { 90122,  1, "Soothing Melody",     "Healing"       },
  { 90123,  6, "Fascinate",           "Control"       },
  { 90124, 10, "Countersong",         "Bardic Music"  },
  { 90125, 14, "Shatter",             "Sonic Offense" },
  { 90126, 18, "Inspire Competence",  "Bardic Music"  },
  { 90127, 22, "Sound Burst",         "Sonic Offense" },
  { 90128, 28, "Resonant Mend",       "Healing"       },
  { 90129, 34, "Haste Tempo",         "Bardic Music"  },
  { 90130, 40, "Dirge of Doom",       "Control"       },
  { 90131, 46, "Inspire Greatness",   "Bardic Music"  },
  { 90132, 52, "Song of Freedom",     "Bardic Music"  },
  { 90133, 58, "Inspire Heroics",     "Bardic Music"  },
  { 90134, 66, "Greater Shout",       "Sonic Offense" },
  { 90135, 75, "Irresistible Rhythm", "Control"       },
}

local function knows(player, spellId)
  local ok, res = pcall(function() return player:HasSpell(spellId) end)
  return ok and res
end

local function say(player, text)
  player:SendBroadcastMessage(text)
end

local function showBardSpells(player)
  local level = player:GetLevel()
  local isBard = (player:GetClass() == CLASS_BARD)
  say(player, "|cfff5c242[Bard Repertoire]|r D&D 3.5e / Overlord Bard Songs & Spells (Level " .. level .. "):")
  for _, sp in ipairs(BARD_SPELLS) do
    local id, req, name, cat = sp[1], sp[2], sp[3], sp[4]
    local learned = knows(player, id)
    local status
    if learned then
      status = "|cff88ff88*Learned|r"
    elseif level >= req then
      status = "|cffffd100Unlocked|r"
    else
      status = "|cffaaaaaaLvl " .. req .. "|r"
    end
    say(player, string.format("  [%d] Lvl %2d %-20s (%-13s) - %s", id, req, name, cat, status))
  end
  if isBard then
    say(player, "|cfff5c242[Bard]|r Type |cffffd100#bard learn|r to learn all unlocked Bard songs & spells.")
  else
    say(player, "|cfff5c242[Bard]|r Create a Bard (Class ID 12, any race) to learn this repertoire.")
  end
end

local function teachBardSpells(player)
  if player:GetClass() ~= CLASS_BARD then
    say(player, "|cfff5c242[Bard]|r Only Bards can learn Bardic Music spells. Type |cffffd100#bard list|r to browse the repertoire.")
    return
  end
  local level = player:GetLevel()
  local learned = {}
  for _, sp in ipairs(BARD_SPELLS) do
    local id, req, name = sp[1], sp[2], sp[3]
    if level >= req and not knows(player, id) then
      local ok = pcall(function() player:LearnSpell(id) end)
      if ok then
        learned[#learned + 1] = name .. " (Lvl " .. req .. ")"
      end
    end
  end
  if #learned > 0 then
    say(player, "|cfff5c242[Bard]|r Learned: |cff88ff88" .. table.concat(learned, ", ") .. "|r.")
  else
    say(player, "|cfff5c242[Bard]|r You already know every Bard spell unlocked at level " .. level .. ".")
  end
end

local function onChat(event, player, msg)
  local cmd = (msg or ""):lower():gsub("^%s+", ""):gsub("%s+$", "")
  if cmd == "#bard" or cmd == "#bard list" then
    showBardSpells(player)
    return false
  elseif cmd == "#bard learn" then
    teachBardSpells(player)
    return false
  end
end

local function onLevelChange(event, player, oldLevel)
  if player:GetClass() ~= CLASS_BARD then
    return
  end
  local newLevel = player:GetLevel()
  if newLevel <= oldLevel then
    return
  end
  local newlyUnlocked = {}
  for _, sp in ipairs(BARD_SPELLS) do
    local req, name = sp[2], sp[3]
    if req > oldLevel and req <= newLevel then
      newlyUnlocked[#newlyUnlocked + 1] = name
    end
  end
  if #newlyUnlocked > 0 then
    say(player, "|cfff5c242[Bard]|r New Bard songs unlocked at level " .. newLevel .. ": |cffffd100" .. table.concat(newlyUnlocked, ", ") .. "|r! Type |cffffd100#bard learn|r to learn them.")
  end
end

RegisterPlayerEvent(18, onChat)        -- PLAYER_EVENT_ON_CHAT
RegisterPlayerEvent(13, onLevelChange) -- PLAYER_EVENT_ON_LEVEL_CHANGE
