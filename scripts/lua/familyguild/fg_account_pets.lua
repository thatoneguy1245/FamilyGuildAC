-- Family Guild QoL: Account-Wide Companion Pets (mod-ale / Eluna)
-- Complements mod-account-mounts (which shares mounts) by sharing non-combat vanity
-- companion pets across every character on the same WoW account.
--
-- How it works:
--   1. Dynamically discovers all 3.3.5a companion pet teach-spells from
--      acore_world.item_template (class = 15 [Miscellaneous], subclass = 2 [Pet]),
--      requiring zero custom SQL tables or hardcoded partial spell lists.
--   2. On character login, queries acore_characters.character_spell across all
--      characters on the same account and teaches any missing companion pets.
--   3. When a player learns a new companion pet, announces that it is now unlocked
--      for every alt on the account.
--
-- Chat commands:
--   #pets        / #pets sync   -- manually sync account-wide companion pets now
--   #pets count                 -- show how many companion pets are unlocked on your account

local PLAYER_EVENT_ON_LOGIN       = 3
local PLAYER_EVENT_ON_CHAT        = 18
local PLAYER_EVENT_ON_LEARN_SPELL = 44

-- Populated lazily from acore_world.item_template (spellId -> true)
local PET_SPELLS = nil
local PET_SPELL_COUNT = 0

local function loadPetSpellCatalog()
  if PET_SPELLS ~= nil then
    return PET_SPELLS
  end
  PET_SPELLS = {}
  PET_SPELL_COUNT = 0

  -- In WoW 3.3.5a item_template, companion pet items have class=15, subclass=2.
  -- spellid_1 is typically 483 ("Learning") and spellid_2 is the actual Summon Pet spell,
  -- while a few items put the summon spell directly in spellid_1. Exclude spell 483/55884.
  local q = WorldDBQuery(
    "SELECT spellid_1, spellid_2 FROM item_template " ..
    "WHERE class = 15 AND subclass = 2 AND (spellid_1 > 0 OR spellid_2 > 0)"
  )
  if q then
    repeat
      local s1 = q:GetUInt32(0)
      local s2 = q:GetUInt32(1)
      if s2 and s2 > 0 and s2 ~= 483 and s2 ~= 55884 then
        if not PET_SPELLS[s2] then
          PET_SPELLS[s2] = true
          PET_SPELL_COUNT = PET_SPELL_COUNT + 1
        end
      elseif s1 and s1 > 0 and s1 ~= 483 and s1 ~= 55884 then
        if not PET_SPELLS[s1] then
          PET_SPELLS[s1] = true
          PET_SPELL_COUNT = PET_SPELL_COUNT + 1
        end
      end
    until not q:NextRow()
  end

  return PET_SPELLS
end

local function syncAccountPets(player, silent)
  if not player then
    return 0, 0
  end
  local catalog = loadPetSpellCatalog()
  if PET_SPELL_COUNT == 0 then
    return 0, 0
  end

  local accountId = tonumber(player:GetAccountId())
  if not accountId or accountId <= 0 then
    return 0, 0
  end

  local q = CharDBQuery(
    "SELECT DISTINCT cs.spell " ..
    "FROM character_spell cs " ..
    "INNER JOIN characters c ON c.guid = cs.guid " ..
    "WHERE c.account = " .. accountId .. " AND cs.active = 1"
  )
  if not q then
    return 0, 0
  end

  local learned = 0
  local accountTotal = 0
  repeat
    local spellId = q:GetUInt32(0)
    if catalog[spellId] then
      accountTotal = accountTotal + 1
      local okHas, hasIt = pcall(function() return player:HasSpell(spellId) end)
      if okHas and not hasIt then
        local okLearn = pcall(function() player:LearnSpell(spellId) end)
        if okLearn then
          learned = learned + 1
        end
      end
    end
  until not q:NextRow()

  if not silent and learned > 0 then
    player:SendBroadcastMessage(
      string.format("|cff66ccff[FamilyGuild]|r Synced |cffffff00%d|r account-wide companion pet(s) to this character.", learned)
    )
  end

  return learned, accountTotal
end

local function onLogin(event, player)
  syncAccountPets(player, false)
end

local function onLearnSpell(event, player, spellId)
  local catalog = loadPetSpellCatalog()
  if catalog[spellId] then
    player:SendBroadcastMessage(
      "|cff66ccff[FamilyGuild]|r Companion pet unlocked account-wide! Your other characters will receive it on login (or with |cffffff00#pets sync|r)."
    )
  end
end

local function onChat(event, player, msg)
  if not msg then
    return
  end
  local lower = msg:lower():gsub("^%s+", ""):gsub("%s+$", "")
  if lower == "#pets" or lower == "#pets sync" then
    local learned, total = syncAccountPets(player, true)
    if learned > 0 then
      player:SendBroadcastMessage(
        string.format("|cff66ccff[FamilyGuild]|r Synced |cffffff00%d|r new companion pet(s) (%d total unlocked on this account).", learned, total)
      )
    else
      player:SendBroadcastMessage(
        string.format("|cff66ccff[FamilyGuild]|r Companion pets are up to date (%d unlocked on this account).", total)
      )
    end
    return false
  elseif lower == "#pets count" then
    local _, total = syncAccountPets(player, true)
    player:SendBroadcastMessage(
      string.format("|cff66ccff[FamilyGuild]|r You have |cffffff00%d|r account-wide companion pet(s) unlocked (out of %d cataloged).", total, PET_SPELL_COUNT)
    )
    return false
  end
end

RegisterPlayerEvent(PLAYER_EVENT_ON_LOGIN, onLogin)
RegisterPlayerEvent(PLAYER_EVENT_ON_LEARN_SPELL, onLearnSpell)
RegisterPlayerEvent(PLAYER_EVENT_ON_CHAT, onChat)
