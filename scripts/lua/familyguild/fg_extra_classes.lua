-- Family Guild Phase 3 — Monk (13), Necromancer (14), and Barbarian (15) Class Spells
-- Commands:
--   #monk  / #monk list  / #monk learn   (Class 13, Energy, 28 abilities: 90200-90227)
--   #necro / #necro list / #necro learn  (Class 14, Mana,   26 spells:    90230-90255)
--   #barb  / #barb list  / #barb learn   (Class 15, Rage,   26 abilities: 90260-90285)
-- Automatically notifies players on login and level-up when new class abilities unlock.

local CLASSES = {
  monk = {
    id = 13,
    name = "Monk",
    color = "|cff00ff96",
    cmd = "#monk",
    spells = {
      { 90200,   1, "Tiger Palm",          "Swift open-palm ki strike" },
      { 90201,   1, "Soothing Mist",       "Restorative jade ki heal" },
      { 90202,   4, "Roll",                "Agile forward tumbling dash" },
      { 90203,   8, "Blackout Kick",       "Heavy spinning roundhouse kick" },
      { 90204,  12, "Leg Sweep",           "AoE sweeping knockdown stun" },
      { 90205,  16, "Detox",               "Cleanse poison, disease, and magic" },
      { 90206,  20, "Spear Hand Strike",   "Interrupt enemy spellcasting" },
      { 90207,  24, "Ki Sprint",           "Unarmored ki movement speed burst" },
      { 90208,  28, "Stunning Fist",       "Focused pressure-point stun" },
      { 90209,  32, "Rising Sun Kick",     "High-impact upward ki kick" },
      { 90210,  36, "Spinning Crane Kick", "Whirling AoE melee kick" },
      { 90211,  40, "Paralysis",           "Incapacitate target until damaged" },
      { 90212,  44, "Iron Skin",           "Harden body with ki to halve damage" },
      { 90213,  48, "Instant Counter",     "Fluid martial evasion stance" },
      { 90214,  52, "Chi Wave",            "Ranged jade ki bolt" },
      { 90215,  56, "Diffuse Magic",       "Shed harmful spells and resist magic" },
      { 90216,  60, "Flying Serpent Kick", "High-speed gap closer behind foe" },
      { 90217,  64, "Zen Meditation",      "Rapidly regenerate Energy" },
      { 90218,  68, "Inner Ki Surge",      "Attack speed & extra-target cleave" },
      { 90219,  72, "Chi Burst",           "Party-wide restorative emerald wave" },
      { 90220,  76, "Fortifying Brew",     "Temporarily surge maximum health" },
      { 90221,  80, "Touch of Karma",      "Protective ki absorb barrier" },
      { 90222,  84, "Ki Strike",           "Sunder enemy armor with compressed ki" },
      { 90223,  88, "Empty Body",          "Vanish from combat into stealth" },
      { 90224,  91, "Slow Fall",           "Drift gently downward from any height" },
      { 90225,  94, "Fists of Fury",       "Blinding cascade of rapid palm strikes" },
      { 90226,  97, "Palm of Ruin",        "Devastating compressed-ki shockwave" },
      { 90227, 100, "Touch of Death",      "Lethal ki finisher on wounded foes" },
    },
  },
  necro = {
    id = 14,
    name = "Necromancer",
    color = "|cff5ce1e6",
    cmd = "#necro",
    spells = {
      { 90230,   1, "Chill Touch",           "Grave-cold necrotic shadow bolt" },
      { 90231,   1, "Bone Armor",            "Protective bone-ward armor & spell power" },
      { 90232,   4, "Ray of Enfeeblement",   "Reduce enemy attack power" },
      { 90233,   8, "Cause Fear",            "Send target fleeing in terror" },
      { 90234,  12, "Animate Dead",          "Raise an undead servant" , true },
      { 90235,  16, "Bone Spear",            "Instant piercing bone-and-shadow lance" },
      { 90236,  20, "Vampiric Touch",        "Drain health from the target" },
      { 90237,  24, "Contagion",             "Virulent necrotic disease DoT" },
      { 90238,  28, "Spectral Hand",         "Ghostly grasp slowing enemy movement" },
      { 90239,  32, "Blindness",             "Disorient enemy in grave darkness" },
      { 90240,  36, "Death Ward",            "Absorb incoming shadow damage" },
      { 90241,  40, "Enervation",            "Heavy negative-energy shadow blast" },
      { 90242,  44, "Siphon Soul",           "Drain mana from target" },
      { 90243,  48, "Corpse Explosion",      "Volatile AoE necrotic detonation" },
      { 90244,  52, "Ghoul Touch",           "Horrify target and heal caster" },
      { 90245,  56, "Unholy Blight",         "Escalating necrotic curse DoT" },
      { 90246,  60, "Create Greater Undead", "Summon a legion of risen undead" , true },
      { 90247,  64, "Howl of Terror",        "AoE fear around caster" },
      { 90248,  68, "Circle of Death",       "Channeled AoE shadow devastation" },
      { 90249,  72, "Shadow Shield",         "Protective bone-and-shadow barrier" },
      { 90250,  76, "Soul Bind",             "Resurrect a fallen ally" , true },
      { 90251,  80, "Lich Form",             "Undead aspect: immune to fear/charm/sleep" , true },
      { 90252,  85, "Finger of Death",       "Shield-piercing lethal necrotic ray" },
      { 90253,  90, "Horrid Wilting",        "Ground-targeted AoE necrotic decay" },
      { 90254,  95, "Dark Transformation",   "Spell haste and reduced mana costs" },
      { 90255, 100, "Wail of the Banshee",   "Capstone AoE shadow burst and stun" },
    },
  },
  barb = {
    id = 15,
    name = "Barbarian",
    color = "|cffe05a2b",
    cmd = "#barb",
    spells = {
      { 90260,   1, "Brutal Strike",       "Heavy Rage-empowered melee strike" },
      { 90261,   1, "Barbarian Rage",      "Primal damage boost and fear immunity" },
      { 90262,   4, "Primal Surge",        "Generate immediate Rage" },
      { 90263,   8, "Mighty Charge",       "Gap-closing stun that builds Rage" },
      { 90264,  12, "Reckless Cleave",     "Two-target sweeping melee cleave" },
      { 90265,  16, "Crippling Blow",      "Severely slow enemy movement" },
      { 90266,  20, "Warcry",              "Party-wide attack power buff" },
      { 90267,  24, "Sundering Blow",      "Shred enemy armor" },
      { 90268,  28, "Fast Movement",       "Untamed barbarian sprint burst" },
      { 90269,  32, "Intimidating Roar",   "AoE fear around caster" },
      { 90270,  36, "Uncanny Dodge",       "Instinctive dodge surge" },
      { 90271,  40, "Overhead Smash",      "Crushing blow reducing enemy healing" },
      { 90272,  44, "Whirlwind Frenzy",    "Spinning AoE melee cleave" },
      { 90273,  48, "Iron Hide",           "Heavy physical damage reduction" },
      { 90274,  52, "Indomitable Will",    "Break and resist fear/CC" },
      { 90275,  56, "Wild Lunge",          "In-combat gap closer and stun" },
      { 90276,  60, "Greater Rage",        "Massive critical strike surge" },
      { 90277,  64, "Bloodlust Frenzy",    "Savage strike with self-healing" },
      { 90278,  68, "Seismic Slam",        "Frontal cone AoE shockwave stun" },
      { 90279,  72, "Executioner's Axe",   "Devastating execute below 20% HP" },
      { 90280,  76, "Rallying Shout",      "Party-wide maximum health buff" },
      { 90281,  80, "Second Wind",         "Rapid battlefield health regeneration" },
      { 90282,  85, "Savage Blow",         "Heavy physical bleed DoT" },
      { 90283,  90, "Mighty Rage",         "Massive temporary max health surge" },
      { 90284,  95, "Titan's Grip Strike", "Colossal melee weapon slam" },
      { 90285, 100, "Bladestorm Rampage",  "Capstone unstoppable spinning storm" },
    },
  },
}

local CLASS_BY_ID = {}
for _, cfg in pairs(CLASSES) do
  CLASS_BY_ID[cfg.id] = cfg
end

local function say(player, text)
  player:SendBroadcastMessage(text)
end

local function knows(player, spellId)
  return player:HasSpell(spellId)
end

local function showClassSpells(player, cfg)
  local level = player:GetLevel()
  local isClass = (player:GetClass() == cfg.id)
  say(player, cfg.color .. "[" .. cfg.name .. "]|r Ability Kit (Level " .. level .. (isClass and "" or " — not a " .. cfg.name) .. "):")
  local knownCount, availCount = 0, 0
  for _, sp in ipairs(cfg.spells) do
    local sid, req, name, desc = sp[1], sp[2], sp[3], sp[4]
    local tag
    if knows(player, sid) then
      tag = "|cff88ff88[KNOWN]|r"
      knownCount = knownCount + 1
    elseif level >= req then
      tag = "|cffffd100[READY]|r"
      availCount = availCount + 1
    else
      tag = "|cff888888[Lvl " .. req .. "]|r"
    end
    say(player, "  " .. tag .. " |cffffffff" .. name .. "|r (Lvl " .. req .. ") — " .. desc)
  end
  if isClass and availCount > 0 then
    say(player, cfg.color .. "[" .. cfg.name .. "]|r Type |cffffd100" .. cfg.cmd .. " learn|r to learn " .. availCount .. " available ability/abilities (" .. knownCount .. "/" .. #cfg.spells .. " known).")
  else
    say(player, cfg.color .. "[" .. cfg.name .. "]|r " .. knownCount .. "/" .. #cfg.spells .. " abilities known.")
  end
end

local function teachClassSpells(player, cfg)
  if player:GetClass() ~= cfg.id and not player:IsGM() then
    say(player, cfg.color .. "[" .. cfg.name .. "]|r Only " .. cfg.name .. " characters can learn " .. cfg.name .. " abilities.")
    return
  end
  local level = player:GetLevel()
  local learned = {}
  for _, sp in ipairs(cfg.spells) do
    local sid, req, name = sp[1], sp[2], sp[3]
    if level >= req and not knows(player, sid) and not sp[5] then
      player:LearnSpell(sid)
      if knows(player, sid) then
        learned[#learned + 1] = name .. " (Lvl " .. req .. ")"
      end
    end
  end
  if #learned > 0 then
    say(player, cfg.color .. "[" .. cfg.name .. "]|r Learned (" .. #learned .. "): |cff88ff88" .. table.concat(learned, ", ") .. "|r.")
  else
    say(player, cfg.color .. "[" .. cfg.name .. "]|r You already know every " .. cfg.name .. " ability unlocked at level " .. level .. ".")
  end
end

local function onChat(event, player, msg)
  local cmd = (msg or ""):lower():gsub("^%s+", ""):gsub("%s+$", "")
  for key, cfg in pairs(CLASSES) do
    local prefix = "#" .. key
    if cmd == prefix or cmd == prefix .. " list" then
      showClassSpells(player, cfg)
      return false
    elseif cmd == prefix .. " learn" then
      teachClassSpells(player, cfg)
      return false
    end
  end
end

local function onLevelChange(event, player, oldLevel)
  local cfg = CLASS_BY_ID[player:GetClass()]
  if not cfg then
    return
  end
  local newLevel = player:GetLevel()
  if newLevel <= oldLevel then
    return
  end
  if FG_Tiers then FG_Tiers.AutoLearnCore(player, false) end
  local newlyUnlocked = {}
  for _, sp in ipairs(cfg.spells) do
    local req, name = sp[2], sp[3]
    if req > oldLevel and req <= newLevel then
      newlyUnlocked[#newlyUnlocked + 1] = name
    end
  end
  if #newlyUnlocked > 0 then
    say(player, cfg.color .. "[" .. cfg.name .. "]|r New " .. cfg.name .. " abilities unlocked at level " .. newLevel .. ": |cffffd100" .. table.concat(newlyUnlocked, ", ") .. "|r! Type |cffffd100" .. cfg.cmd .. " learn|r to learn them.")
  end
end

local function onLogin(event, player)
  local cfg = CLASS_BY_ID[player:GetClass()]
  if not cfg then
    return
  end
  if FG_Tiers then FG_Tiers.AutoLearnCore(player, true) end
  local level = player:GetLevel()
  local pending = 0
  for _, sp in ipairs(cfg.spells) do
    if level >= sp[2] and not knows(player, sp[1]) then
      pending = pending + 1
    end
  end
  if pending > 0 then
    say(player, cfg.color .. "[" .. cfg.name .. "]|r You have |cffffd100" .. pending .. "|r unlearned " .. cfg.name .. " ability/abilities unlocked at level " .. level .. " — type |cffffd100" .. cfg.cmd .. " learn|r to learn them!")
  end
end

RegisterPlayerEvent(3, onLogin)        -- PLAYER_EVENT_ON_LOGIN
RegisterPlayerEvent(18, onChat)        -- PLAYER_EVENT_ON_CHAT
RegisterPlayerEvent(13, onLevelChange) -- PLAYER_EVENT_ON_LEVEL_CHANGE

-- Register with the shared Magic Tier ladder (every-7-levels tiers, core vs earned).
-- Optional 5th column = true marks an EARNED spell (not auto-learned; Archivist Pell / trainer / quest / tome).
if FG_Tiers then
  for key, cfg in pairs(CLASSES) do
    local list = {}
    for _, sp in ipairs(cfg.spells) do
      list[#list + 1] = { id = sp[1], level = sp[2], name = sp[3], earned = sp[5] and true or false }
    end
    FG_Tiers.Register{ key = key, label = cfg.name, classId = cfg.id, spells = list, learnHint = cfg.cmd .. " learn" }
  end
end
