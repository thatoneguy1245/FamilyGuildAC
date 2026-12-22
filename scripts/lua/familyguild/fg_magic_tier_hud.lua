-- Family Guild: live on-screen Magic Tier HUD (server side, AIO / Rochet2 AIO + mod-ale).
--
-- David's ask: "can you make it so I can see what tier I can cast?"
--
-- The server builds a small snapshot of the player's Magic Tiers (same every-7-levels ladder as
-- fg_0_magic_tier_ladder.lua: Tier 1 1-7 ... Tier 10 64-70, Super-Tier 71-100) and sends it to the
-- AIO client code in fg_magic_tier_hud_client.lua, which shows a small tier button such as
-- "Tier 3 (Lv 15-21)" inside the Character Info window (PaperDollFrame, C key). Nothing is drawn on
-- the main screen during play. Clicking the button opens a window listing Core vs Earned spells per tier.
--
-- Updates: login, level-up, learning a spell, earning a spell (polled every few seconds while online),
-- and whenever the client asks (opening the window, /fgtier).
--
-- Chat:  #tier hud   -> opens (or closes) the Magic Tiers window on the client
--
-- Requires scripts/lua/AIO_Server/ (vendored Rochet2/AIO) and the AIO_Client addon on each PC.
-- If AIO is not installed the script prints a warning and does nothing else (the server keeps running).

local T = FG_Tiers
assert(T, "fg_0_magic_tier_ladder.lua must be installed next to fg_magic_tier_hud.lua")

-- ALE runs AIO_Server/AIO.lua as a script, which defines the global AIO. Calling require("AIO")
-- afterwards would load it a second time and trip AIO's "already loaded" check, so use the global
-- first and only fall back to require.
local AIO = _G.AIO
if type(AIO) ~= "table" then
  local ok, mod = pcall(require, "AIO")
  if ok and type(mod) == "table" then AIO = mod end
end
if not AIO then
  print("[Family Guild] fg_magic_tier_hud: AIO not found (install scripts/lua/AIO_Server). Tier HUD disabled.")
  return
end
if not AIO.IsMainState() then
  return
end

local CHANNEL = "FGTierHUD"

--------------------------------------------------------------------------------
-- Client addon registration (AIO sends the file to players; the client caches it)
--------------------------------------------------------------------------------
-- The client file sits next to this file. ALE chunk names are paths relative to the server root
-- (lua_scripts/...), so try that path first, then a few common layouts.
local function readFile(path)
  local f = io.open(path, "rb")
  if not f then return nil end
  local s = f:read("*all")
  f:close()
  return s
end

local CLIENT_FILE = "fg_magic_tier_hud_client.lua"
local function loadClientCode()
  local here = debug.getinfo(1, "S").source:sub(2)
  local dir = here:match("^(.*)[/\\][^/\\]*$") or "."
  local candidates = {
    dir .. "/" .. CLIENT_FILE,
    "lua_scripts/scripts/familyguild/" .. CLIENT_FILE,
    "lua_scripts/familyguild/" .. CLIENT_FILE,
  }
  for _, p in ipairs(candidates) do
    local code = readFile(p)
    if code then return code, p end
  end
  return nil, table.concat(candidates, ", ")
end

local clientCode, clientPath = loadClientCode()
if clientCode then
  AIO.AddAddonCode("FGTierHUDClient", clientCode)
else
  print("[Family Guild] fg_magic_tier_hud: cannot read " .. CLIENT_FILE .. " (tried " .. tostring(clientPath) .. "). Tier HUD disabled.")
  return
end

--------------------------------------------------------------------------------
-- Snapshot building (pure data; unit-tested in tests/magic_tier_hud_sim.lua)
--------------------------------------------------------------------------------
local HUD = {}
T.HUD = HUD

local function isBot(player)
  local ok, res = pcall(function() return player:IsBot() end)
  return ok and res or false
end

local function teamOf(player)
  local ok, t = pcall(function() return player:GetTeam() end)
  if not ok then return 0 end
  return (t == 0) and 1 or 2 -- TeamId: 0 = Alliance, 1 = Horde
end

function HUD.BadgeText(level)
  local t = T.TierForLevel(level)
  local info = T.TierInfo(t)
  if t == 11 then
    return info[2] .. " (Lv " .. info[3] .. "+)"
  end
  return info[2] .. " (Lv " .. info[3] .. "-" .. info[4] .. ")"
end

function HUD.CastLine(level)
  local info = T.TierInfo(T.TierForLevel(level))
  return "You can currently cast up to " .. info[2] .. " (levels " .. info[3] .. "-" .. info[4] .. ")"
end

-- Collect the spells that apply to this player: stock class spells + every registered custom list.
local function collectSpells(player)
  local out, seen = {}, {}
  local class, team = player:GetClass(), teamOf(player)
  for _, s in ipairs(FG_STOCK_CLASS_SPELLS or {}) do
    local e = { id = s[1], level = s[2], classId = s[3], earned = s[4] == 1, team = s[5] or 0, name = s[6], source = "Class" }
    if e.classId == class and (e.team == 0 or e.team == team) and not seen[e.id] then
      seen[e.id] = true
      out[#out + 1] = e
    end
  end
  for _, reg in ipairs(T.registries or {}) do
    if not reg.classId or reg.classId == class then
      for _, sp in ipairs(reg.spells) do
        if not seen[sp.id] then
          seen[sp.id] = true
          out[#out + 1] = { id = sp.id, level = sp.level, earned = sp.earned and true or false,
                            name = sp.name, source = reg.label or reg.key }
        end
      end
    end
  end
  -- Overlord tier spells are registered by fg_magic_tiers.lua itself; if that script is missing,
  -- fall back to its catalogue when exposed.
  return out
end

-- status: "learned" | "ready" (core not learned yet / earned ready to earn) | "locked"
local function statusOf(player, e, unlocked)
  if T.Knows(player, e.id) then return "learned" end
  if unlocked then return "ready" end
  return "locked"
end

function HUD.BuildSnapshot(player)
  local level = player:GetLevel()
  local myTier = T.TierForLevel(level)
  local spells = collectSpells(player)
  local tiers = {}
  for tier = 1, 11 do
    local info = T.TierInfo(tier)
    tiers[tier] = { tier = tier, name = info[2], min = info[3], max = info[4],
                    unlocked = tier <= myTier, core = {}, earned = {} }
  end
  local counts = { coreLearned = 0, coreTotal = 0, earnedLearned = 0, earnedReady = 0 }
  for _, e in ipairs(spells) do
    local tier = T.TierForLevel(e.level)
    local unlocked = level >= e.level and myTier >= tier
    local st = statusOf(player, e, unlocked)
    local row = { n = e.name, l = e.level, s = st, src = e.source }
    local bucket = tiers[tier]
    if e.earned then
      bucket.earned[#bucket.earned + 1] = row
      if st == "learned" then counts.earnedLearned = counts.earnedLearned + 1
      elseif st == "ready" then counts.earnedReady = counts.earnedReady + 1 end
    else
      bucket.core[#bucket.core + 1] = row
      if unlocked then
        counts.coreTotal = counts.coreTotal + 1
        if st == "learned" then counts.coreLearned = counts.coreLearned + 1 end
      end
    end
  end
  local function byLevel(a, b)
    if a.l ~= b.l then return a.l < b.l end
    return a.n < b.n
  end
  for _, b in ipairs(tiers) do
    table.sort(b.core, byLevel)
    table.sort(b.earned, byLevel)
  end
  local nxtLevel, nxtTier = T.NextTierLevel(level)
  return {
    level = level,
    tier = myTier,
    tierName = T.TierName(myTier),
    badge = HUD.BadgeText(level),
    castLine = HUD.CastLine(level),
    nextLevel = nxtLevel,
    nextTier = nxtTier and T.TierName(nxtTier) or nil,
    counts = counts,
    tiers = tiers,
  }
end

--------------------------------------------------------------------------------
-- Sending
--------------------------------------------------------------------------------
local lastSent = {} -- guid -> fingerprint, to avoid resending identical snapshots

local function fingerprint(snap)
  local parts = { snap.level }
  for _, t in ipairs(snap.tiers) do
    for _, list in ipairs({ t.core, t.earned }) do
      for _, r in ipairs(list) do parts[#parts + 1] = r.n .. r.s end
    end
  end
  return table.concat(parts, "|")
end

function HUD.Send(player, force)
  if not player or isBot(player) then return end
  local ok, snap = pcall(HUD.BuildSnapshot, player)
  if not ok then
    print("[Family Guild] fg_magic_tier_hud: snapshot error: " .. tostring(snap))
    return
  end
  local g = player:GetGUIDLow()
  local fp = fingerprint(snap)
  if not force and lastSent[g] == fp then return end
  lastSent[g] = fp
  AIO.Handle(player, CHANNEL, "Update", snap)
end

local handlers = AIO.AddHandlers(CHANNEL, {})

-- Client asks for a fresh snapshot (after AIO init, opening the window, /fgtier).
function handlers.Request(player)
  HUD.Send(player, true)
end

--------------------------------------------------------------------------------
-- Events
--------------------------------------------------------------------------------
local function later(player, delay)
  local function run()
    -- The player object stays valid while the player is online.
    pcall(HUD.Send, player, false)
  end
  if CreateLuaEvent then CreateLuaEvent(run, delay or 500, 1) else run() end
end

RegisterPlayerEvent(3, function(event, player) -- login
  lastSent[player:GetGUIDLow()] = nil
  later(player, 3000) -- after AIO has initialised the client UI
end)

RegisterPlayerEvent(13, function(event, player) -- level change
  later(player, 800) -- after fg_magic_tiers.lua has auto-learned the new tier's core spells
end)

RegisterPlayerEvent(44, function(event, player) -- learned spell
  later(player, 300)
end)

RegisterPlayerEvent(4, function(event, player) -- logout
  lastSent[player:GetGUIDLow()] = nil
end)

-- Earned spells granted by Archivist Pell / #tier learn do not always fire "learned spell" in a way
-- we can see after the fact, so re-check online players every 10 seconds (cheap: only sends on change).
if CreateLuaEvent then
  CreateLuaEvent(function()
    local ok, players = pcall(GetPlayersInWorld)
    if not ok or not players then return end
    for _, p in ipairs(players) do HUD.Send(p, false) end
  end, 10000, 0)
end

local function trim(s) return (s or ""):lower():gsub("^%s+", ""):gsub("%s+$", "") end

RegisterPlayerEvent(18, function(event, player, msg)
  if trim(msg) == "#tier hud" then
    HUD.Send(player, true)
    AIO.Handle(player, CHANNEL, "Toggle")
    player:SendBroadcastMessage("|cff66ccff[Magic Tiers]|r Opened the Magic Tiers window. (Needs the AIO_Client addon.)")
    return false
  end
end)
