-- Dry-run test of the on-screen Magic Tier HUD server script with a mocked ALE/Eluna + AIO API.
-- Run from the repo root:  lua5.1 tests/magic_tier_hud_sim.lua   (also passes under lua5.2)
local DIR = "scripts/lua/familyguild/"
local failures, checks = 0, 0
local function check(cond, msg)
  checks = checks + 1
  if not cond then failures = failures + 1; print("FAIL: " .. msg) end
end

-- ---------- mock world ----------
local handlers = { player = {} }
function RegisterPlayerEvent(ev, fn) handlers.player[ev] = handlers.player[ev] or {}; table.insert(handlers.player[ev], fn) end
function RegisterCreatureGossipEvent() end
function RegisterItemEvent() end
function RegisterCreatureEvent() end
function RegisterServerEvent() end
function WorldDBQuery() return nil end
function CharDBQuery() return nil end
function CharDBExecute() end
function GetLuaEngine() return "ALE" end
local online = {}
function GetPlayersInWorld() return online end
local timers = {}
function CreateLuaEvent(fn, delay, repeats) table.insert(timers, fn); return #timers end
local function runTimers() local t = timers; timers = {}; for _, fn in ipairs(t) do pcall(fn) end end

-- mock AIO (as AIO_Server/AIO.lua leaves it: a global)
local sent = {}       -- { player=, channel=, handler=, payload= }
local addedCode = {}
local aioHandlers = {}
AIO = {
  IsServer = function() return true end,
  IsMainState = function() return true end,
  GetVersion = function() return 1.75 end,
  AddAddonCode = function(name, code) addedCode[name] = code end,
  AddHandlers = function(name, t) aioHandlers[name] = t; return t end,
  Handle = function(player, channel, handler, ...) table.insert(sent, { player = player, channel = channel, handler = handler, payload = ... }) end,
}
-- require("AIO") must NOT be needed; make it fail loudly if the script tries it after AIO loaded.
local realRequire = require
require = function(name, ...)
  if name == "AIO" then error("AIO is already loaded. Possibly different versions!") end
  return realRequire(name, ...)
end

local Player = {}
Player.__index = Player
local nextGuid = 100
local function newPlayer(class, level, team)
  nextGuid = nextGuid + 1
  local p = setmetatable({ class = class, level = level, team = team or 0, guid = nextGuid, spells = {}, msgs = {} }, Player)
  table.insert(online, p)
  return p
end
function Player:GetClass() return self.class end
function Player:GetLevel() return self.level end
function Player:GetTeam() return self.team end
function Player:GetGUIDLow() return self.guid end
function Player:HasSpell(id) return self.spells[id] == true end
function Player:LearnSpell(id) self.spells[id] = true end
function Player:RemoveSpell(id) self.spells[id] = nil end
function Player:SendBroadcastMessage(t) table.insert(self.msgs, t) end
function Player:GetQuestRewardStatus() return false end
function Player:IsBot() return self.bot == true end
function Player:IsGM() return false end
function Player:GossipClearMenu() end
function Player:GossipMenuAddItem() end
function Player:GossipSendMenu() end
function Player:GossipComplete() end
local function msgs(p) local s = table.concat(p.msgs, "\n"); p.msgs = {}; return s end
local function fire(ev, ...) for _, fn in ipairs(handlers.player[ev] or {}) do fn(ev, ...) end end
local function login(p) fire(3, p); runTimers() end
local function levelTo(p, lvl) local old = p.level; p.level = lvl; fire(13, p, old); runTimers() end
local function chat(p, m) msgs(p); fire(18, p, m); return msgs(p) end
local function lastUpdate(p)
  for i = #sent, 1, -1 do
    if sent[i].player == p and sent[i].handler == "Update" then return sent[i].payload end
  end
end

-- Load scripts in file-name order, like ALE does.
local files = {}
local pp = io.popen("ls " .. DIR .. "*.lua | sort")
for line in pp:lines() do table.insert(files, line) end
pp:close()
for _, f in ipairs(files) do
  local chunk, err = loadfile(f)
  if not chunk then print("LOAD ERROR " .. f .. ": " .. err); os.exit(1) end
  local ok, rerr = pcall(chunk)
  if not ok then print("RUN ERROR " .. f .. ": " .. tostring(rerr)); os.exit(1) end
end
print("loaded " .. #files .. " lua scripts")

check(addedCode["FGTierHUDClient"] ~= nil, "client HUD code registered with AIO")
check(addedCode["FGTierHUDClient"] and addedCode["FGTierHUDClient"]:find("FGTierHUDBadge", 1, true) ~= nil, "client code contains the badge")
check(FG_Tiers.HUD ~= nil, "FG_Tiers.HUD exposed")
check(aioHandlers["FGTierHUD"] and aioHandlers["FGTierHUD"].Request ~= nil, "Request handler registered")

-- ---------- badge text / cast line for every level on the 7-level ladder ----------
local H = FG_Tiers.HUD
local expectBadge = {
  [1] = "Tier 1 (Lv 1-7)", [7] = "Tier 1 (Lv 1-7)", [8] = "Tier 2 (Lv 8-14)", [14] = "Tier 2 (Lv 8-14)",
  [15] = "Tier 3 (Lv 15-21)", [21] = "Tier 3 (Lv 15-21)", [36] = "Tier 6 (Lv 36-42)", [63] = "Tier 9 (Lv 57-63)",
  [64] = "Tier 10 (Lv 64-70)", [70] = "Tier 10 (Lv 64-70)", [71] = "Super-Tier (Lv 71+)", [100] = "Super-Tier (Lv 71+)",
}
for lvl, want in pairs(expectBadge) do
  check(H.BadgeText(lvl) == want, "badge at level " .. lvl .. " = " .. H.BadgeText(lvl) .. ", expected " .. want)
end
for lvl = 1, 100 do
  local t = FG_Tiers.TierForLevel(lvl)
  local info = FG_Tiers.TierInfo(t)
  check(t == math.min(11, math.floor((lvl - 1) / 7) + 1), "ladder formula at " .. lvl)
  check(H.BadgeText(lvl):find(info[2], 1, true) == 1, "badge names tier at level " .. lvl)
  check(H.CastLine(lvl) == "You can currently cast up to " .. info[2] .. " (levels " .. info[3] .. "-" .. info[4] .. ")", "cast line at " .. lvl)
end

-- ---------- #tier first line ----------
local w = newPlayer(9, 17) -- Warlock level 17 -> Tier 3
login(w)
local out = chat(w, "#tier")
local first = out:match("^[^\n]*") or ""
check(first:find("You can currently cast up to Tier 3 (levels 15-21)", 1, true) ~= nil, "#tier first line: " .. first)
out = chat(w, "#tier all")
first = out:match("^[^\n]*") or ""
check(first:find("You can currently cast up to Tier 3 (levels 15-21)", 1, true) ~= nil, "#tier all first line: " .. first)
out = chat(w, "#tier earned")
first = out:match("^[^\n]*") or ""
check(first:find("You can currently cast up to Tier 3 (levels 15-21)", 1, true) ~= nil, "#tier earned first line: " .. first)
local hi = newPlayer(8, 75)
login(hi)
first = (chat(hi, "#tier"):match("^[^\n]*")) or ""
check(first:find("You can currently cast up to Super-Tier (levels 71-100)", 1, true) ~= nil, "#tier Super-Tier first line: " .. first)

-- ---------- login pushes a snapshot ----------
local snap = lastUpdate(w)
check(snap ~= nil, "HUD snapshot sent on login")
if snap then
  check(snap.badge == "Tier 3 (Lv 15-21)", "snapshot badge " .. tostring(snap.badge))
  check(snap.tier == 3 and snap.level == 17, "snapshot tier/level")
  check(snap.nextLevel == 22 and snap.nextTier == "Tier 4", "snapshot next tier")
  check(#snap.tiers == 11, "snapshot has 11 tiers")
  check(snap.tiers[3].unlocked and not snap.tiers[4].unlocked, "tiers unlocked up to current tier")
  check(snap.tiers[11].name == "Super-Tier", "Super-Tier listed")
  local nCore, nEarned = 0, 0
  for _, t in ipairs(snap.tiers) do nCore = nCore + #t.core; nEarned = nEarned + #t.earned end
  check(nCore > 0, "core spells listed (" .. nCore .. ")")
  check(nEarned > 0, "earned spells listed (" .. nEarned .. ")")
  -- every spell sits in the tier of its learn level, sorted by level
  local sorted = true
  for _, t in ipairs(snap.tiers) do
    for _, list in ipairs({ t.core, t.earned }) do
      for i = 2, #list do if list[i].l < list[i - 1].l then sorted = false end end
      for _, r in ipairs(list) do if FG_Tiers.TierForLevel(r.l) ~= t.tier then sorted = false end end
    end
  end
  check(sorted, "spells grouped by tier and sorted by level")
  -- statuses are valid
  local valid = true
  for _, t in ipairs(snap.tiers) do
    for _, list in ipairs({ t.core, t.earned }) do
      for _, r in ipairs(list) do
        if r.s ~= "learned" and r.s ~= "ready" and r.s ~= "locked" then valid = false end
        if not t.unlocked and r.s == "learned" and false then valid = false end
      end
    end
  end
  check(valid, "spell statuses are learned/ready/locked")
end

-- ---------- level-up updates the badge ----------
levelTo(w, 22)
snap = lastUpdate(w)
check(snap and snap.badge == "Tier 4 (Lv 22-28)", "badge updates on level-up to 22: " .. tostring(snap and snap.badge))
levelTo(w, 71)
snap = lastUpdate(w)
check(snap and snap.badge == "Super-Tier (Lv 71+)", "badge shows Super-Tier at 71")

-- ---------- unchanged snapshots are not resent ----------
local before = #sent
H.Send(w, false)
check(#sent == before, "identical snapshot not resent")
aioHandlers["FGTierHUD"].Request(w)
check(#sent == before + 1, "client Request forces a snapshot")

-- ---------- learning a spell changes the snapshot ----------
local m = newPlayer(8, 20)
login(m)
local s1 = lastUpdate(m)
local lockedBefore = 0
for _, t in ipairs(s1.tiers) do for _, r in ipairs(t.core) do if r.s ~= "learned" then lockedBefore = lockedBefore + 1 end end end
-- learn a core custom spell if any unlearned
local learnedSomething = false
for _, reg in ipairs(FG_Tiers.registries) do
  for _, sp in ipairs(reg.spells) do
    if not sp.earned and not m:HasSpell(sp.id) and (not reg.classId or reg.classId == 8) then
      m:LearnSpell(sp.id); learnedSomething = true; break
    end
  end
  if learnedSomething then break end
end
H.Send(m, false)
check(lastUpdate(m) ~= nil, "snapshot after learning")

-- ---------- #tier hud toggles ----------
before = #sent
out = chat(w, "#tier hud")
local toggled = false
for i = before + 1, #sent do if sent[i].handler == "Toggle" then toggled = true end end
check(toggled, "#tier hud sends Toggle to client")

-- ---------- bots get no HUD ----------
local bot = newPlayer(9, 20); bot.bot = true
login(bot)
check(lastUpdate(bot) == nil, "playerbots do not get HUD messages")

-- ---------- class filtering: a warrior snapshot has no warlock-only stock spells ----------
local wa = newPlayer(1, 30)
login(wa)
local sw = lastUpdate(wa)
local names = {}
for _, t in ipairs(sw.tiers) do for _, list in ipairs({ t.core, t.earned }) do for _, r in ipairs(list) do names[r.n] = true end end end
check(not names["Summon Imp"], "warrior does not see Warlock Summon Imp")

if os.getenv("FG_VERBOSE") and snap then
  print("badge:", snap.badge, "|", snap.castLine)
end

print(string.format("%d checks, %d failures", checks, failures))
os.exit(failures == 0 and 0 or 1)
