-- Family Guild: 7-level Magic Tier ladder (shared helper + registry).
-- Loads first (file name sorts before the other fg_*.lua scripts).
--
-- Overlord-style schedule, one new tier every 7 levels:
--   Tier 0 (Cantrips) 1-6, Tier 1 7-13, Tier 2 14-20, ... Tier 10 70-76, Super-Tier 77-100.
--
-- Other Family Guild spell scripts (Overlord tiers, D&D 3.5e spellbook, Bard, Monk, Necromancer,
-- Barbarian) register their spell lists here with FG_Tiers.Register{...}. fg_magic_tiers.lua then
-- shows them in "#tier", auto-learns the CORE spells when the player reaches their tier, and makes
-- the EARNED spells learnable from Archivist Pell (or a quest / spell tome) once the tier is reached.

FG_Tiers = FG_Tiers or {}
local T = FG_Tiers

T.MAX_LEVEL = 100

-- { tier number (0-10, 11 = Super-Tier), name, min level, max level }
T.TIERS = {
  { 0,  "Tier 0 (Cantrips)",  1,  6 },
  { 1,  "Tier 1",             7, 13 },
  { 2,  "Tier 2",            14, 20 },
  { 3,  "Tier 3",            21, 27 },
  { 4,  "Tier 4",            28, 34 },
  { 5,  "Tier 5",            35, 41 },
  { 6,  "Tier 6",            42, 48 },
  { 7,  "Tier 7",            49, 55 },
  { 8,  "Tier 8",            56, 62 },
  { 9,  "Tier 9",            63, 69 },
  { 10, "Tier 10",           70, 76 },
  { 11, "Super-Tier",        77, 100 },
}

function T.TierForLevel(level)
  level = tonumber(level) or 1
  if level < 1 then level = 1 end
  local t = math.floor(level / 7)
  if t > 11 then t = 11 end
  return t
end

function T.TierInfo(tier)
  return T.TIERS[(tier or 0) + 1]
end

function T.TierName(tier)
  local info = T.TierInfo(tier)
  return info and info[2] or ("Tier " .. tostring(tier))
end

-- First level of a tier.
function T.MinLevel(tier)
  local info = T.TierInfo(tier)
  return info and info[3] or 1
end

-- Level at which the next tier opens, or nil at Super-Tier.
function T.NextTierLevel(level)
  local t = T.TierForLevel(level)
  local nxt = T.TierInfo(t + 1)
  return nxt and nxt[3] or nil, nxt and nxt[1] or nil
end

-- Registered custom spell lists.
-- Each registry: { key, label, classId (nil = every class),
--   spells = { { id=, level=, name=, earned=bool, source=, tierName= }, ... },
--   learnHint = text shown for unlearned core spells (e.g. "#dnd learn") }
T.registries = T.registries or {}

function T.Register(reg)
  for i, r in ipairs(T.registries) do
    if r.key == reg.key then T.registries[i] = reg return end
  end
  T.registries[#T.registries + 1] = reg
end

function T.RegistryFor(key)
  for _, r in ipairs(T.registries) do
    if r.key == key then return r end
  end
  return nil
end

-- Spells of a registry that apply to this player (class check), sorted by level.
function T.SpellsFor(player, reg)
  local out = {}
  if reg.classId and player:GetClass() ~= reg.classId then return out end
  for _, sp in ipairs(reg.spells) do out[#out + 1] = sp end
  return out
end

function T.Knows(player, spellId)
  local ok, res = pcall(function() return player:HasSpell(spellId) end)
  return ok and res or false
end

-- A custom spell is unlocked once the player reaches the tier of its learn level AND its learn level.
function T.IsUnlocked(player, sp)
  local level = player:GetLevel()
  return level >= sp.level and T.TierForLevel(level) >= T.TierForLevel(sp.level)
end

-- Learn every unlocked CORE spell of the registries that apply to this player.
-- Returns the list of names learned. Earned spells are never auto-learned here.
function T.AutoLearnCore(player, quiet)
  local learned = {}
  for _, reg in ipairs(T.registries) do
    for _, sp in ipairs(T.SpellsFor(player, reg)) do
      if not sp.earned and T.IsUnlocked(player, sp) and not T.Knows(player, sp.id) then
        local ok = pcall(function() player:LearnSpell(sp.id) end)
        if ok then learned[#learned + 1] = sp.name .. " (" .. T.TierName(T.TierForLevel(sp.level)) .. ")" end
      end
    end
  end
  if #learned > 0 and not quiet then
    player:SendBroadcastMessage("|cff66ccff[Magic Tiers]|r You learned " .. #learned .. " new core spell(s): |cff88ff88"
      .. table.concat(learned, ", ") .. "|r")
  end
  return learned
end

-- Called by fg_magic_tiers.lua when it loads (kept here so load order does not matter).
T.pendingSync = T.pendingSync or {}
