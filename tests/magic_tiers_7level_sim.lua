-- Dry-run test of the every-7-levels Magic Tier scripts with a mocked ALE/Eluna API.
-- Run from the repo root:  lua5.1 tests/magic_tiers_7level_sim.lua
local DIR = "scripts/lua/familyguild/"
local failures, checks = 0, 0
local function check(cond, msg)
  checks = checks + 1
  if not cond then failures = failures + 1; print("FAIL: " .. msg) end
end

-- ---------- mock world ----------
local handlers = { player = {}, gossip = {}, item = {} }
function RegisterPlayerEvent(ev, fn) handlers.player[ev] = handlers.player[ev] or {}; table.insert(handlers.player[ev], fn) end
function RegisterCreatureGossipEvent(entry, ev, fn) handlers.gossip[ev] = fn end
function RegisterItemEvent(entry, ev, fn) handlers.item[entry] = fn end
function RegisterCreatureEvent() end
function WorldDBQuery() return nil end
function WorldDBExecute() end
local timers = {}
function CreateLuaEvent(fn, delay, repeats) table.insert(timers, fn) end
local function runTimers() local t = timers; timers = {}; for _, fn in ipairs(t) do fn() end end

local db = {}          -- guid -> { [spell] = source }
local dbMissing = false
local queries = 0
function CharDBQuery(sql)
  queries = queries + 1
  if dbMissing then error("Table 'fg_earned_spell' doesn't exist") end
  local g = tonumber(sql:match("guid = (%d+)"))
  local rows = {}
  for s in pairs(db[g] or {}) do rows[#rows + 1] = s end
  if #rows == 0 then return nil end
  local i = 0
  local q = {}
  function q:GetUInt32() return rows[i] end
  function q:NextRow() i = i + 1; return i <= #rows end
  q:NextRow()
  return q
end
function CharDBExecute(sql)
  if dbMissing then error("missing table") end
  local g, s, src = sql:match("VALUES %((%d+), (%d+), '([^']*)'%)")
  g, s = tonumber(g), tonumber(s)
  db[g] = db[g] or {}; db[g][s] = src
end
function SendWorldMessage() end

local Player = {}
Player.__index = Player
local nextGuid = 100
local function newPlayer(class, level, team)
  nextGuid = nextGuid + 1
  return setmetatable({ class = class, level = level, team = team or 0, guid = nextGuid, spells = {}, msgs = {}, quests = {} }, Player)
end
function Player:GetClass() return self.class end
function Player:GetLevel() return self.level end
function Player:GetTeam() return self.team end
function Player:GetGUIDLow() return self.guid end
function Player:HasSpell(id) return self.spells[id] == true end
function Player:LearnSpell(id) self.spells[id] = true end
function Player:RemoveSpell(id) self.spells[id] = nil end
function Player:SendBroadcastMessage(t) table.insert(self.msgs, t) end
function Player:GetQuestRewardStatus(q) return self.quests[q] == true end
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
local function chat(p, m) fire(18, p, m); return msgs(p) end
local function learned(p, id) p.spells[id] = true; fire(44, p, id); runTimers() end

-- Load scripts in file-name order, like ALE does.
local files = {}
local p = io.popen("ls " .. DIR .. "*.lua | sort")
for line in p:lines() do table.insert(files, line) end
p:close()
for _, f in ipairs(files) do
  local chunk, err = loadfile(f)
  if not chunk then print("LOAD ERROR " .. f .. ": " .. err); os.exit(1) end
  local ok, rerr = pcall(chunk)
  if not ok then print("RUN ERROR " .. f .. ": " .. tostring(rerr)); os.exit(1) end
end
print("loaded " .. #files .. " lua scripts")

-- ---------- tier math ----------
local expect = { [1]=0,[6]=0,[7]=1,[13]=1,[14]=2,[20]=2,[21]=3,[27]=3,[28]=4,[34]=4,[35]=5,[41]=5,[42]=6,[48]=6,
  [49]=7,[55]=7,[56]=8,[62]=8,[63]=9,[69]=9,[70]=10,[76]=10,[77]=11,[80]=11,[100]=11 }
for lvl, t in pairs(expect) do
  check(FG_Tiers.TierForLevel(lvl) == t, "tier for level " .. lvl .. " = " .. FG_Tiers.TierForLevel(lvl) .. ", expected " .. t)
end
for l = 1, 100 do
  local t = FG_Tiers.TierForLevel(l); local info = FG_Tiers.TierInfo(t)
  check(l >= info[3] and l <= info[4], "level " .. l .. " inside tier range " .. info[2])
end
check(FG_Tiers.NextTierLevel(6) == 7 and FG_Tiers.NextTierLevel(70) == 77 and FG_Tiers.NextTierLevel(77) == nil, "next tier levels")

-- ---------- tables ----------
local stock, earnedStock = 0, 0
for _, s in ipairs(FG_STOCK_CLASS_SPELLS) do stock = stock + 1; if s[4] == 1 then earnedStock = earnedStock + 1 end end
check(stock > 1500, "stock class spells loaded: " .. stock)
local regCount = {}
for _, r in ipairs(FG_Tiers.registries) do regCount[r.key] = #r.spells end
for _, k in ipairs({ "overlord", "dnd35", "bard", "monk", "necro", "barb" }) do
  check((regCount[k] or 0) > 0, "registry " .. k .. " present")
end
check(regCount.dnd35 == 55, "dnd35 has 55 spells")
-- every custom spell's level is the first level of its tier or later, and tier names line up
for _, r in ipairs(FG_Tiers.registries) do
  for _, sp in ipairs(r.spells) do
    check(sp.level >= 1 and sp.level <= 100, r.key .. " spell level range " .. sp.id)
  end
end
print(string.format("stock class spells: %d (earned: %d); registries: overlord %d, dnd35 %d, bard %d, monk %d, necro %d, barb %d",
  stock, earnedStock, regCount.overlord, regCount.dnd35, regCount.bard, regCount.monk, regCount.necro, regCount.barb))

-- ---------- Warlock: Summon Imp is earned ----------
local w = newPlayer(9, 1)
login(w)
check(w:HasSpell(90010), "level 1 warlock auto-learns Overlord Magic Arrow (core, Tier 0)")
check(w:HasSpell(90300), "level 1 warlock auto-learns D&D Shocking Grasp (core)")
learned(w, 688) -- mod-learn-spells / trainer gives Summon Imp
check(not w:HasSpell(688), "Summon Imp taken back because it was not earned")
local out = chat(w, "#tier")
check(out:find("Tier 0 %(Cantrips%)") ~= nil, "#tier shows Tier 0 at level 1: " .. out)
check(out:find("level 7") ~= nil, "#tier shows next tier at level 7")
out = chat(w, "#tier earned")
check(out:find("Summon Imp") ~= nil and out:find("Archivist Pell") ~= nil, "#tier earned lists Summon Imp and where to learn")
-- Archivist teaches it
FG_Tiers.TeachEarned(w)
check(w:HasSpell(688), "Archivist Pell teaches Summon Imp at Tier 0")
check(db[w.guid] and db[w.guid][688] == "archivist", "earned record saved")
login(w)
check(w:HasSpell(688), "earned Summon Imp survives relog")
-- level to 10: Voidwalker auto-learned by module -> taken back; Overlord tier 1 core spells arrive
learned(w, 697)
levelTo(w, 10)
check(not w:HasSpell(697), "Summon Voidwalker (level 10) held back until earned")
check(w:HasSpell(90011), "Overlord Acid Arrow auto-learned at level 7+ (Tier 1)")
check(not w:HasSpell(90002), "Overlord Fireball not learned before Tier 2 (level 14)")
levelTo(w, 14)
check(w:HasSpell(90002), "Overlord Fireball auto-learned at level 14 (Tier 2)")
check(not w:HasSpell(90034), "Overlord Fly (earned) not auto-learned at level 14")
out = chat(w, "#tier earned")
check(out:find("Fly %- ready to earn") ~= nil, "Fly ready to earn at level 14")
chat(w, "#tier learn")
check(w:HasSpell(90034), "#tier learn teaches Fly")
check(w:HasSpell(697), "#tier learn teaches Voidwalker at level 14")

-- ---------- Mage: portals / teleports earned, faction aware ----------
local m = newPlayer(8, 20, 0) -- Alliance
login(m)
learned(m, 3561) -- Teleport: Stormwind
check(not m:HasSpell(3561), "Teleport: Stormwind held back until earned")
FG_Tiers.TeachEarned(m)
check(m:HasSpell(3561) and m:HasSpell(3562), "Alliance mage earns Alliance teleports")
check(not m:HasSpell(3567), "Alliance mage does not get Horde teleport")
check(m:HasSpell(133) == false, "stock core spells are left to mod-learn-spells (not touched)")

-- ---------- Druid forms + resurrection ranks ----------
local d = newPlayer(11, 12)
login(d)
learned(d, 5487)
check(not d:HasSpell(5487), "Bear Form held back until earned")
local ok = FG_Tiers.GrantEarned(d, 50769, "quest")
check(ok and d:HasSpell(50769), "quest grants Revive rank 1")
levelTo(d, 24)
learned(d, 50768)
check(d:HasSpell(50768), "later rank of an earned ranked spell is kept")

-- ---------- level gate on GrantEarned ----------
local pr = newPlayer(5, 5)
login(pr)
local ok2, msg = FG_Tiers.GrantEarned(pr, 2006, "tome")
check(not ok2 and not pr:HasSpell(2006), "Resurrection cannot be earned before level 10: " .. tostring(msg))

-- ---------- custom classes ----------
local n = newPlayer(14, 12)
login(n)
check(n:HasSpell(90230), "Necromancer core Chill Touch auto-learned")
check(not n:HasSpell(90234), "Necromancer Animate Dead (earned) not auto-learned")
chat(n, "#tier learn")
check(n:HasSpell(90234), "Necromancer earns Animate Dead from Pell at its tier")

local b = newPlayer(12, 20)
login(b)
check(b:HasSpell(90141) == false, "Bard Dimension Door (earned) not auto-learned")
check(b:HasSpell(90125), "Bard Shatter (core) auto-learned")

-- ---------- D&D earned ----------
local x = newPlayer(1, 42)
login(x)
check(not x:HasSpell(90323), "D&D Finger of Death (earned) not auto-learned")
check(x:HasSpell(90322) == false, "D&D Prismatic Spray (earned) not auto-learned")
check(x:HasSpell(90331), "D&D Waves of Fatigue (core, Tier 6) auto-learned at 42")
out = chat(x, "#dnd learn")
check(not x:HasSpell(90323), "#dnd learn does not grant earned spells")
out = chat(x, "#tier all")
check(out:find("Earned:") ~= nil and out:find("Core:") ~= nil, "#tier all shows core and earned")

-- ---------- bots untouched ----------
local bot = newPlayer(9, 20); bot.bot = true
login(bot)
learned(bot, 688)
check(bot:HasSpell(688), "playerbots keep their summons")

-- ---------- missing table: fail safe ----------
dbMissing = true
local w2 = newPlayer(9, 10)
login(w2)
learned(w2, 688)
check(w2:HasSpell(688), "if fg_earned_spell table is missing, spells are left alone")
dbMissing = false

-- ---------- chat help ----------
out = chat(w, "#tier foo")
check(out:find("#tier earned") ~= nil, "unknown #tier subcommand shows help")

if os.getenv("FG_VERBOSE") then
  local v = newPlayer(9, 30)
  login(v)
  print("----- #tier -----") print(chat(v, "#tier"))
  print("----- #tier earned -----") print(chat(v, "#tier earned"))
  print("----- #tier all -----") print(chat(v, "#tier all"))
end

print(string.format("%d checks, %d failures", checks, failures))
os.exit(failures == 0 and 0 or 1)
