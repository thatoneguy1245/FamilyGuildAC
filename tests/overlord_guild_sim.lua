-- Simulation test for Overlord / Lampwrights Guild Features:
--   fg_0_magic_tier_ladder.lua
--   fg_archetypes.lua
--   fg_adventurers_guild.lua
--   fg_guild_hall.lua
--   fg_plates.lua
-- Run with: lua tests/overlord_guild_sim.lua

local passed, failed = 0, 0
local function check(cond, label)
  if cond then
    passed = passed + 1
  else
    failed = failed + 1
    io.stderr:write("FAIL: " .. label .. "\n")
  end
end

-- Eluna & AIO mocks
local playerEvents = {}
local itemEvents = {}
local creatureEvents = {}
local gossipHello = {}
local gossipSelect = {}
local worldMessages = {}
local aioCalls = {}
local aioHandlers = {}

function RegisterPlayerEvent(ev, fn)
  playerEvents[ev] = playerEvents[ev] or {}
  table.insert(playerEvents[ev], fn)
end
function RegisterItemEvent(entry, ev, fn)
  itemEvents[entry] = itemEvents[entry] or {}
  itemEvents[entry][ev] = fn
end
function RegisterCreatureEvent(entry, ev, fn)
  creatureEvents[entry] = creatureEvents[entry] or {}
  creatureEvents[entry][ev] = fn
end
function RegisterCreatureGossipEvent(entry, ev, fn)
  if ev == 1 then gossipHello[entry] = fn else gossipSelect[entry] = fn end
end
function SendWorldMessage(msg) table.insert(worldMessages, msg) end

AIO = {
  Handle = function(player, handler, func, payload)
    table.insert(aioCalls, { player = player:GetName(), handler = handler, func = func, payload = payload })
  end,
  AddHandlers = function(name, tbl) aioHandlers[name] = tbl end,
}

-- Load scripts in server load order
dofile("scripts/lua/familyguild/fg_0_magic_tier_ladder.lua")
dofile("scripts/lua/familyguild/fg_archetypes.lua")
dofile("scripts/lua/familyguild/fg_adventurers_guild.lua")
dofile("scripts/lua/familyguild/fg_guild_hall.lua")
dofile("scripts/lua/familyguild/fg_plates.lua")

local function firePlayerEvent(ev, player, ...)
  for _, fn in ipairs(playerEvents[ev] or {}) do
    fn(ev, player, ...)
  end
end

local function makePlayer(opts)
  local p = {
    guid = opts.guid or 1001,
    name = opts.name or "Aldric",
    classId = opts.classId or 8,
    level = opts.level or 1,
    map = opts.map or 0,
    x = opts.x or -8833.0, y = opts.y or 628.0, z = opts.z or 94.0, o = opts.o or 1.0,
    inCombat = false,
    dead = false,
    items = {},
    quests = {},
    messages = {},
    gossip = {},
    spells = {},
  }
  function p:GetGUIDLow() return self.guid end
  function p:GetName() return self.name end
  function p:GetClass() return self.classId end
  function p:GetLevel() return self.level end
  function p:GetMapId() return self.map end
  function p:GetX() return self.x end
  function p:GetY() return self.y end
  function p:GetZ() return self.z end
  function p:GetO() return self.o end
  function p:IsBot() return false end
  function p:IsInCombat() return self.inCombat end
  function p:IsDead() return self.dead end
  function p:GetMaxHealth() return 1000 end
  function p:SetHealth(_) end
  function p:GetMaxPower(_) return 500 end
  function p:SetPower(_, _) end
  function p:HasItem(id) return (self.items[id] or 0) > 0 end
  function p:AddItem(id, n) self.items[id] = (self.items[id] or 0) + (n or 1) end
  function p:GetQuestRewardStatus(q) return self.quests[q] == true end
  function p:HasSpell(s) return self.spells[s] == true end
  function p:LearnSpell(s) self.spells[s] = true end
  function p:SendBroadcastMessage(m) table.insert(self.messages, m) end
  function p:Teleport(m, x, y, z, o) self.map, self.x, self.y, self.z, self.o = m, x, y, z, o end
  function p:GossipClearMenu() self.gossip = {} end
  function p:GossipMenuAddItem(icon, text, sender, intid) table.insert(self.gossip, { text = text, intid = intid }) end
  function p:GossipSendMenu() end
  function p:GossipComplete() end
  return p
end

local function makeCreature()
  local c = { yells = {} }
  function c:SendUnitYell(msg) table.insert(self.yells, msg) end
  return c
end

-- 1. Test all 15 playable classes auto-default cleanly to the 4 Base Archetypes
local expectedDefaults = {
  [1] = "VANGUARD", [2] = "MYSTIC", [3] = "MYSTIC", [4] = "SKIRMISHER", [5] = "MYSTIC",
  [6] = "RUNEBLADE", [7] = "MYSTIC", [8] = "MYSTIC", [9] = "MYSTIC", [10] = "MYSTIC",
  [11] = "MYSTIC", [12] = "MYSTIC", [13] = "SKIRMISHER", [14] = "MYSTIC", [15] = "VANGUARD",
}
for cid, exp in pairs(expectedDefaults) do
  check(FG_Archetypes.DefaultForClass(cid) == exp, "Class " .. cid .. " defaults to " .. exp)
end

-- 2. Login grants Adventurer Plate (901001) & Guild Hall Signet (901002) and pushes AIO badge
local p = makePlayer({ guid = 5001, name = "David", classId = 10, level = 15 })
firePlayerEvent(3, p)
check(p:HasItem(901001), "Login grants Lampwrights Adventurer Plate (901001)")
check(p:HasItem(901002), "Login grants Family Guild Hall Signet (901002)")
check(#aioCalls >= 1 and aioCalls[#aioCalls].handler == "FG_PlateBadge", "Login pushes AIO FG_PlateBadge update")
check(aioHandlers.FG_PlateBadge and type(aioHandlers.FG_PlateBadge.Request) == "function", "AIO FG_PlateBadge.Request handler registered")

-- 3. Archetype inspection, switching, and reset
local arch = FG_Archetypes.Get(p)
check(arch.key == "MYSTIC", "Runecaster (10) starts as Mystic")
firePlayerEvent(18, p, "#archetype set runeblade")
arch = FG_Archetypes.Get(p)
check(arch.key == "RUNEBLADE", "#archetype set runeblade updates character archetype")
firePlayerEvent(18, p, "#archetype reset")
arch = FG_Archetypes.Get(p)
check(arch.key == "MYSTIC", "#archetype reset restores class default")

-- 4. Adventurer Plate item right-click cancels dummy spell (returns false) and shows Rank/Archetype/Magic Tier
p.messages = {}
local plateRet = itemEvents[901001][2](2, p, nil, nil)
check(plateRet == false, "Adventurer Plate ITEM_EVENT_ON_USE returns false to cancel Hearthstone cast")
local joined = table.concat(p.messages, "\n")
check(joined:find("Copper") ~= nil and joined:find("Mystic") ~= nil and joined:find("Tier 3") ~= nil,
  "Adventurer Plate displays Rank (Copper), Archetype (Mystic), and Castable Magic Tier (Tier 3 at lvl 15)")

-- 5. #plate prints exactly once (no duplicate between fg_plates.lua and fg_adventurers_guild.lua)
p.messages = {}
firePlayerEvent(18, p, "#plate")
local headerCount = 0
for _, m in ipairs(p.messages) do
  if m:find("=== Adventurer Plate:") then headerCount = headerCount + 1 end
end
check(headerCount == 1, "#plate prints plate card exactly once")

-- 6. Repeatable Bounties + 8-Rank progression via Rank Examiner (901102)
local reception = makeCreature()
local examiner = makeCreature()
creatureEvents[901101][34](34, p, reception, { GetId = function() return 901310 end })
local info = FG_GetPlayerPlateInfo(p)
check(info.bountiesCompleted == 1, "Copper bounty turn-in increments bountiesCompleted")

-- Promote Copper -> Iron at level 15 with 1 bounty via Rank Examiner gossip
gossipSelect[901102](2, p, examiner, 1, 20)
info = FG_GetPlayerPlateInfo(p)
check(info.rankIndex == 2 and info.rankName == "Iron", "Rank Examiner promotes qualified lvl 15 player to Iron")
check(#examiner.yells == 1, "Rank Examiner announces Iron promotion")

-- Promote through Adamantite via promotion quest turn-in at level 92
p.level = 92
p.quests[901304] = true
creatureEvents[901102][34](34, p, examiner, { GetId = function() return 901304 end })
info = FG_GetPlayerPlateInfo(p)
check(info.rankIndex == 8 and info.rankName == "Adamantite", "Adamantite promotion quest advances player to rank 8")
check(info.magicTier == 11 and info.magicTierName == "Super-Tier", "FG_GetPlayerPlateInfo reports Super-Tier at level 92")

-- 7. Separate Private Family Guild Hall: Signet & #guildhall with return-to-previous-location
p.map, p.x, p.y, p.z, p.o = 571, 5804.1, 624.8, 647.77, 1.6
-- Combat blocks teleport
p.inCombat = true
local sigRetCombat = itemEvents[901002][2](2, p, nil, nil)
check(sigRetCombat == false and p.map == 571, "Guild Hall Signet blocks teleport while in combat")
p.inCombat = false

-- Enter Private Family Sanctum via Signet
local sigRetEnter = itemEvents[901002][2](2, p, nil, nil)
check(sigRetEnter == false, "Guild Hall Signet returns false to cancel Hearthstone cast")
check(FG_GuildHall.IsInSanctum(p), "Guild Hall Signet teleports player to Private Family Sanctum")
check(p.map == 1 and math.abs(p.x - 16222.1) < 0.1, "Sanctum coordinates match private GM Island hall")

-- Entering again while inside does NOT overwrite saved return point
firePlayerEvent(18, p, "#guildhall")
check(FG_GuildHall.IsInSanctum(p), "Second #guildhall while inside keeps player in Sanctum")

-- Clicking Signet again while inside returns player to exact Dalaran coordinates
itemEvents[901002][2](2, p, nil, nil)
check(p.map == 571 and math.abs(p.x - 5804.1) < 0.1 and math.abs(p.y - 624.8) < 0.1,
  "Guild Hall Signet returns player to exact saved previous location")

-- Test #guildhall + Steward Aldous return gossip
firePlayerEvent(18, p, "#guildhall")
check(FG_GuildHall.IsInSanctum(p), "#guildhall command teleports into Sanctum")
gossipSelect[901201](2, p, makeCreature(), 1, 10)
check(p.map == 571 and math.abs(p.x - 5804.1) < 0.1, "Steward Aldous returns player to saved location")

print(string.format("overlord_guild_sim: %d passed, %d failed", passed, failed))
if failed > 0 then os.exit(1) end
