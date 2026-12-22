-- Family Guild: Separate Private Family Guild Hall ("The Family Sanctum")
-- Strictly separate from the public major-city Adventurers' Guild branches!
-- Reachable via:
--   * Right-clicking the Family Guild Hall Signet (item 901002, fits in keyring/bag)
--   * Typing #guildhall (enter) or #guildhall return (go back to saved world location)
--
-- Staffed inside the private sanctuary:
--   901201 Steward Aldous   <Family Guild Steward> (return portal, heal, city portals, signet)
--   901202 Vaultkeeper Maren <Family Guild Banker> (Banker)
--   901203 Purveyor Orin     <Family Guild Provisions> (Vendor + Repair)
--   901204 Seamstress Lyra   <Wardrobe & Transmog Attendant> (Transmog placeholder)
--   901205 Master Kaelen     <Sanctuary Arms & Arcane Trainer> (Archetype & Magic Tier trainer)

FG_GuildHall = FG_GuildHall or {}
local H = FG_GuildHall

local TAG = "|cffe066ff[Family Sanctum]|r "
local TEXT_ID = 68

H.ITEM_SIGNET  = 901002
H.NPC_STEWARD  = 901201
H.NPC_BANKER   = 901202
H.NPC_VENDOR   = 901203
H.NPC_TRANSMOG = 901204
H.NPC_TRAINER  = 901205

-- Configurable private sanctuary destination (default: GM Island private hall, Map 1)
H.SANCTUM = {
  map = 1,
  x = 16222.1,
  y = 16252.1,
  z = 12.59,
  o = 1.57,
  radius = 250.0,
}

-- Safe capital city portals from Steward Aldous (Open Azeroth Alpha 5 safe: Maps 0/1/530/571)
H.CITY_PORTALS = {
  { id = 101, label = "Portal: Stormwind City (Trade District)", map = 0,   x = -8833.0, y = 628.0,   z = 94.0,   o = 1.0 },
  { id = 102, label = "Portal: Ironforge (The Commons)",         map = 0,   x = -4918.0, y = -940.0,  z = 501.6,  o = 5.4 },
  { id = 103, label = "Portal: Darnassus (Tradesmen's Terrace)", map = 1,   x = 9949.5,  y = 2600.0,  z = 1316.2, o = 1.5 },
  { id = 104, label = "Portal: Orgrimmar (Valley of Strength)",  map = 1,   x = 1629.3,  y = -4373.4, z = 31.26,  o = 3.5 },
  { id = 105, label = "Portal: Thunder Bluff (Lower Rise)",      map = 1,   x = -1277.3, y = 124.8,   z = 131.3,  o = 5.2 },
  { id = 106, label = "Portal: Undercity (Trade Quarter)",       map = 0,   x = 1584.0,  y = 241.0,   z = -52.15, o = 0.0 },
  { id = 107, label = "Portal: Shattrath City (Terrace of Light)", map = 530, x = -1838.1, y = 5301.8, z = -12.43, o = 5.9 },
  { id = 108, label = "Portal: Dalaran (Adventurers' Guild HQ)",        map = 571, x = 5804.1,  y = 624.8,   z = 647.77, o = 1.6 },
}

local returnCache = {}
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
  local ok = pcall(function()
    return CharDBQuery("SELECT 1 FROM fg_guildhall_return LIMIT 1")
  end)
  dbAvailable = ok
  return dbAvailable
end

function H.IsInSanctum(player)
  if player:GetMapId() ~= H.SANCTUM.map then return false end
  local dx = player:GetX() - H.SANCTUM.x
  local dy = player:GetY() - H.SANCTUM.y
  return (dx * dx + dy * dy) <= (H.SANCTUM.radius * H.SANCTUM.radius)
end

local function saveReturnPoint(player)
  if H.IsInSanctum(player) then return end -- never overwrite return point with Sanctum itself
  local guid = player:GetGUIDLow()
  local pt = {
    map = player:GetMapId(),
    x = player:GetX(),
    y = player:GetY(),
    z = player:GetZ(),
    o = player:GetO(),
  }
  returnCache[guid] = pt
  if hasDbTable() and type(CharDBExecute) == "function" then
    pcall(function()
      CharDBExecute(string.format(
        "INSERT INTO fg_guildhall_return (guid, map, x, y, z, o) VALUES (%u, %u, %.3f, %.3f, %.3f, %.3f) " ..
        "ON DUPLICATE KEY UPDATE map = VALUES(map), x = VALUES(x), y = VALUES(y), z = VALUES(z), o = VALUES(o)",
        guid, pt.map, pt.x, pt.y, pt.z, pt.o
      ))
    end)
  end
end

local function getReturnPoint(player)
  local guid = player:GetGUIDLow()
  if returnCache[guid] then return returnCache[guid] end
  if hasDbTable() then
    local ok, q = pcall(function()
      return CharDBQuery("SELECT map, x, y, z, o FROM fg_guildhall_return WHERE guid = " .. tostring(guid))
    end)
    if ok and q then
      local pt = {
        map = q:GetUInt32(0),
        x = q:GetFloat(1),
        y = q:GetFloat(2),
        z = q:GetFloat(3),
        o = q:GetFloat(4),
      }
      returnCache[guid] = pt
      return pt
    end
  end
  return nil
end

local function canTeleport(player)
  local inCombat = false
  pcall(function() inCombat = player:IsInCombat() end)
  if inCombat then
    player:SendBroadcastMessage(TAG .. "You cannot teleport while in combat.")
    return false
  end
  local isDead = false
  pcall(function() isDead = player:IsDead() end)
  if isDead then
    player:SendBroadcastMessage(TAG .. "You cannot use the Guild Hall Signet while dead.")
    return false
  end
  return true
end

function H.EnterSanctum(player)
  if not canTeleport(player) then return false end
  if H.IsInSanctum(player) then
    player:SendBroadcastMessage(TAG .. "You are already inside the Private Family Sanctum. Use |cffffd100#guildhall return|r or speak with Steward Aldous to return.")
    return false
  end
  saveReturnPoint(player)
  player:Teleport(H.SANCTUM.map, H.SANCTUM.x, H.SANCTUM.y, H.SANCTUM.z, H.SANCTUM.o)
  player:SendBroadcastMessage(TAG .. "Welcome home to the Private Family Sanctum. Your previous location has been saved.")
  return true
end

function H.ReturnFromSanctum(player)
  if not canTeleport(player) then return false end
  local pt = getReturnPoint(player)
  if not pt then
    player:SendBroadcastMessage(TAG .. "No saved return location found. Speak with Steward Aldous for a capital city portal.")
    return false
  end
  player:Teleport(pt.map, pt.x, pt.y, pt.z, pt.o)
  player:SendBroadcastMessage(TAG .. "Returned you to your previous location.")
  return true
end

function H.EnsureSignet(player, quiet)
  local ok, has = pcall(function() return player:HasItem(H.ITEM_SIGNET, 1, true) end)
  if ok and has then return true end
  local added = pcall(function() player:AddItem(H.ITEM_SIGNET, 1) end)
  if added and not quiet then
    player:SendBroadcastMessage(TAG .. "You received your |cffa335ee[Family Guild Hall Signet]|r (fits in your keyring or bag; right-click to visit or leave the Sanctum).")
  end
  return added
end

--------------------------------------------------------------------------------
-- Item Event: Right-click Guild Hall Signet (901002)
--------------------------------------------------------------------------------
if type(RegisterItemEvent) == "function" then
RegisterItemEvent(H.ITEM_SIGNET, 2, function(event, player, item, target)
  if H.IsInSanctum(player) then
    H.ReturnFromSanctum(player)
  else
    H.EnterSanctum(player)
  end
  return false -- cancel dummy Hearthstone spell cast
end)
end

--------------------------------------------------------------------------------
-- NPC 901201: Steward Aldous <Family Guild Steward>
--------------------------------------------------------------------------------
RegisterCreatureGossipEvent(H.NPC_STEWARD, 1, function(event, player, creature)
  player:GossipClearMenu()
  player:GossipMenuAddItem(2, "Return to my Previous World Location", 1, 10)
  player:GossipMenuAddItem(4, "Sanctuary Rest (Restore Health & Mana)", 1, 20)
  player:GossipMenuAddItem(2, "Capital City Portals", 1, 30)
  player:GossipMenuAddItem(6, "Issue / Replace Guild Hall Signet & Adventurer Plate", 1, 40)
  player:GossipSendMenu(TEXT_ID, creature)
end)

RegisterCreatureGossipEvent(H.NPC_STEWARD, 2, function(event, player, creature, sender, intid)
  if intid == 10 then
    H.ReturnFromSanctum(player)
    player:GossipComplete()
  elseif intid == 20 then
    pcall(function() player:SetHealth(player:GetMaxHealth()) end)
    pcall(function() player:SetPower(player:GetMaxPower(0), 0) end)
    player:SendBroadcastMessage(TAG .. "Steward Aldous restores your strength and spirit.")
    player:GossipComplete()
  elseif intid == 30 then
    player:GossipClearMenu()
    for _, p in ipairs(H.CITY_PORTALS) do
      player:GossipMenuAddItem(2, p.label, 1, p.id)
    end
    player:GossipMenuAddItem(0, "< Back", 1, 99)
    player:GossipSendMenu(TEXT_ID, creature)
  elseif intid == 40 then
    H.EnsureSignet(player, false)
    if FG_AdventurersGuild and FG_AdventurersGuild.EnsurePlateItem then
      FG_AdventurersGuild.EnsurePlateItem(player, false)
    end
    player:GossipComplete()
  elseif intid == 99 then
    player:GossipClearMenu()
    player:GossipMenuAddItem(2, "Return to my Previous World Location", 1, 10)
    player:GossipMenuAddItem(4, "Sanctuary Rest (Restore Health & Mana)", 1, 20)
    player:GossipMenuAddItem(2, "Capital City Portals", 1, 30)
    player:GossipMenuAddItem(6, "Issue / Replace Guild Hall Signet & Adventurer Plate", 1, 40)
    player:GossipSendMenu(TEXT_ID, creature)
  else
    for _, p in ipairs(H.CITY_PORTALS) do
      if p.id == intid then
        if canTeleport(player) then
          player:Teleport(p.map, p.x, p.y, p.z, p.o)
        end
        player:GossipComplete()
        return
      end
    end
    player:GossipComplete()
  end
end)

--------------------------------------------------------------------------------
-- NPC 901204: Seamstress Lyra <Wardrobe & Transmog Attendant> (Placeholder)
--------------------------------------------------------------------------------
RegisterCreatureGossipEvent(H.NPC_TRANSMOG, 1, function(event, player, creature)
  player:GossipClearMenu()
  player:GossipMenuAddItem(0, "About the Private Sanctuary Wardrobe", 1, 10)
  player:GossipSendMenu(TEXT_ID, creature)
end)

RegisterCreatureGossipEvent(H.NPC_TRANSMOG, 2, function(event, player, creature, sender, intid)
  player:SendBroadcastMessage(TAG .. "Seamstress Lyra holds the Family Sanctum wardrobe wing (ready for transmog module hookup).")
  player:GossipComplete()
end)

--------------------------------------------------------------------------------
-- NPC 901205: Master Kaelen <Sanctuary Arms & Arcane Trainer>
--------------------------------------------------------------------------------
RegisterCreatureGossipEvent(H.NPC_TRAINER, 1, function(event, player, creature)
  player:GossipClearMenu()
  player:GossipMenuAddItem(3, "Choose or Switch my Base Archetype", 1, 10)
  player:GossipMenuAddItem(0, "Inspect my Adventurer Plate & Castable Magic Tier", 1, 20)
  player:GossipMenuAddItem(3, "Sync Core Spells for my Current Magic Tier", 1, 30)
  player:GossipSendMenu(TEXT_ID, creature)
end)

RegisterCreatureGossipEvent(H.NPC_TRAINER, 2, function(event, player, creature, sender, intid)
  if intid == 10 then
    player:GossipClearMenu()
    if FG_Archetypes and FG_Archetypes.AddSwitchMenu then
      FG_Archetypes.AddSwitchMenu(player, 300)
    end
    player:GossipMenuAddItem(0, "< Back", 1, 99)
    player:GossipSendMenu(TEXT_ID, creature)
  elseif intid == 20 then
    if FG_AdventurersGuild and FG_AdventurersGuild.ShowPlateCard then
      FG_AdventurersGuild.ShowPlateCard(player)
    end
    player:GossipComplete()
  elseif intid == 30 then
    if FG_Tiers and FG_Tiers.AutoLearnCore then
      local learned = FG_Tiers.AutoLearnCore(player, false)
      if #learned == 0 then
        player:SendBroadcastMessage(TAG .. "Your core spells for this tier are already up to date. Type |cffffd100#tier earned|r to check earned spells.")
      end
    end
    player:GossipComplete()
  elseif intid == 99 then
    player:GossipClearMenu()
    player:GossipMenuAddItem(3, "Choose or Switch my Base Archetype", 1, 10)
    player:GossipMenuAddItem(0, "Inspect my Adventurer Plate & Castable Magic Tier", 1, 20)
    player:GossipMenuAddItem(3, "Sync Core Spells for my Current Magic Tier", 1, 30)
    player:GossipSendMenu(TEXT_ID, creature)
  elseif intid >= 301 and intid <= 305 then
    if FG_Archetypes and FG_Archetypes.HandleSwitchAction then
      FG_Archetypes.HandleSwitchAction(player, intid, 300)
    end
    player:GossipComplete()
  else
    player:GossipComplete()
  end
end)

--------------------------------------------------------------------------------
-- Login / Logout / Chat Hooks
--------------------------------------------------------------------------------
RegisterPlayerEvent(3, function(event, player)
  if isBot(player) then return end
  H.EnsureSignet(player, true)
end)

RegisterPlayerEvent(4, function(event, player)
  if not player then return end
  returnCache[player:GetGUIDLow()] = nil
end)

RegisterPlayerEvent(18, function(event, player, msg)
  if not msg or msg:sub(1, 10) ~= "#guildhall" then return end
  local rest = msg:sub(11):gsub("^%s+", ""):gsub("%s+$", ""):lower()
  if rest == "" or rest == "enter" then
    H.EnterSanctum(player)
    return false
  elseif rest == "return" or rest == "leave" or rest == "back" then
    H.ReturnFromSanctum(player)
    return false
  elseif rest == "signet" then
    H.EnsureSignet(player, false)
    return false
  end
  player:SendBroadcastMessage(TAG .. "Usage: #guildhall | #guildhall return | #guildhall signet")
  return false
end)
