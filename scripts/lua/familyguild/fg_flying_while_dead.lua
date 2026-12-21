-- Family Guild QoL: Flying While Dead (mod-ale / Eluna)
-- Grants a spectral flying mount and 280% flight speed when releasing spirit as a ghost
-- so players can fly straight back to their corpses instead of running across a zone.
-- Automatically dismounts and restores normal movement speed upon resurrection.
--
-- Chat commands:
--   #ghostfly        / #ghostfly status  -- show whether ghost flight is enabled for this character
--   #ghostfly on     / #ghostfly off     -- toggle ghost flight per character (default: on)
--
-- Safe against Battlegrounds and Arenas (automatically skipped in PvP instances).
-- Requires zero C++ core patches; verified against pinned mod-ale (84b85cc) bindings:
--   PLAYER_EVENT_ON_LOGIN (3), PLAYER_EVENT_ON_REPOP (35), PLAYER_EVENT_ON_RESURRECT (36),
--   player:Mount(), player:Dismount(), player:SetCanFly(), player:SetSpeed().

local PLAYER_EVENT_ON_LOGIN     = 3
local PLAYER_EVENT_ON_CHAT      = 18
local PLAYER_EVENT_ON_REPOP     = 35
local PLAYER_EVENT_ON_RESURRECT = 36

-- UnitMoveType constants in WoW 3.3.5a / AzerothCore
local MOVE_RUN    = 1
local MOVE_FLIGHT = 6

-- Spectral ghost flying mounts (stock WotLK 3.3.5a display IDs)
local DISPLAY_SPECTRAL_GRYPHON    = 26691 -- Alliance
local DISPLAY_SPECTRAL_WIND_RIDER = 26692 -- Horde

local GHOST_GROUND_SPEED = 2.0  -- +100% run speed
local GHOST_FLIGHT_SPEED = 3.8  -- +280% epic flight speed
local NORMAL_SPEED       = 1.0

-- Per-character opt-out table (keyed by player GUID low); default is enabled
local disabledPlayers = {}

local function isEnabledFor(player)
  return not disabledPlayers[player:GetGUIDLow()]
end

local function isPvPInstance(player)
  local okBg, inBg = pcall(function() return player:InBattleground() end)
  if okBg and inBg then
    return true
  end
  local okArena, inArena = pcall(function() return player:InArena() end)
  if okArena and inArena then
    return true
  end
  return false
end

local function enableGhostFlight(player)
  if not player or not isEnabledFor(player) then
    return
  end
  if isPvPInstance(player) then
    return
  end

  local displayId = DISPLAY_SPECTRAL_WIND_RIDER
  if player:GetTeam() == 0 then -- TEAM_ALLIANCE == 0
    displayId = DISPLAY_SPECTRAL_GRYPHON
  end

  pcall(function() player:Mount(displayId) end)
  pcall(function() player:SetCanFly(true) end)
  pcall(function() player:SetSpeed(MOVE_RUN, GHOST_GROUND_SPEED, true) end)
  pcall(function() player:SetSpeed(MOVE_FLIGHT, GHOST_FLIGHT_SPEED, true) end)
end

local function disableGhostFlight(player)
  if not player then
    return
  end
  pcall(function() player:Dismount() end)
  pcall(function() player:SetCanFly(false) end)
  pcall(function() player:SetSpeed(MOVE_RUN, NORMAL_SPEED, true) end)
  pcall(function() player:SetSpeed(MOVE_FLIGHT, NORMAL_SPEED, true) end)
end

local function onRepop(event, player)
  enableGhostFlight(player)
end

local function onResurrect(event, player)
  disableGhostFlight(player)
end

local function onLogin(event, player)
  local okDead, isDead = pcall(function() return player:IsDead() end)
  if okDead and isDead then
    enableGhostFlight(player)
  end
end

local function onChat(event, player, msg)
  if not msg then
    return
  end
  local lower = msg:lower():gsub("^%s+", ""):gsub("%s+$", "")
  if lower == "#ghostfly" or lower == "#ghostfly status" then
    local state = isEnabledFor(player) and "ON" or "OFF"
    player:SendBroadcastMessage("|cff66ccff[FamilyGuild]|r Flying While Dead is currently |cffffff00" .. state .. "|r. Use |cffffff00#ghostfly on|r or |cffffff00#ghostfly off|r.")
    return false
  elseif lower == "#ghostfly on" then
    disabledPlayers[player:GetGUIDLow()] = nil
    player:SendBroadcastMessage("|cff66ccff[FamilyGuild]|r Flying While Dead |cff00ff00enabled|r.")
    local okDead, isDead = pcall(function() return player:IsDead() end)
    if okDead and isDead then
      enableGhostFlight(player)
    end
    return false
  elseif lower == "#ghostfly off" then
    disabledPlayers[player:GetGUIDLow()] = true
    local okDead, isDead = pcall(function() return player:IsDead() end)
    if okDead and isDead then
      disableGhostFlight(player)
    end
    player:SendBroadcastMessage("|cff66ccff[FamilyGuild]|r Flying While Dead |cffff6666disabled|r.")
    return false
  end
end

RegisterPlayerEvent(PLAYER_EVENT_ON_LOGIN, onLogin)
RegisterPlayerEvent(PLAYER_EVENT_ON_REPOP, onRepop)
RegisterPlayerEvent(PLAYER_EVENT_ON_RESURRECT, onResurrect)
RegisterPlayerEvent(PLAYER_EVENT_ON_CHAT, onChat)
