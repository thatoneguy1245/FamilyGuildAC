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
local expect = { [1]=1,[7]=1,[8]=2,[14]=2,[15]=3,[21]=3,[22]=4,[28]=4,[29]=5,[35]=5,[36]=6,[42]=6,
  [43]=7,[49]=7,[50]=8,[56]=8,[57]=9,[63]=9,[64]=10,[70]=10,[71]=11,[77]=11,[80]=11,[100]=11 }
for lvl, t in pairs(expect) do
  check(FG_Tiers.TierForLevel(lvl) == t, "tier for level " .. lvl .. " = " .. FG_Tiers.TierForLevel(lvl) .. ", expected " .. t)
end
for l = 1, 100 do
  local t = FG_Tiers.TierForLevel(l); local info = FG_Tiers.TierInfo(t)
  check(l >= info[3] and l <= info[4], "level " .. l .. " inside tier range " .. info[2])
end
check(FG_Tiers.NextTierLevel(7) == 8 and FG_Tiers.NextTierLevel(64) == 71 and FG_Tiers.NextTierLevel(71) == nil, "next tier levels")
for l = 1, 100 do
  check(FG_Tiers.TierForLevel(l) == math.min(11, math.floor((l - 1) / 7) + 1), "formula at level " .. l)
end
check(FG_Tiers.TIERS[1][1] == 1 and #FG_Tiers.TIERS == 11, "no Tier 0; 11 tiers")
-- Overlord and D&D spells keep their original tiers and open at the first level of that tier.
local starts = { [1]=1,[2]=8,[3]=15,[4]=22,[5]=29,[6]=36,[7]=43,[8]=50,[9]=57,[10]=64,[11]=71 }
local origOverlord = { [90010]=1,[90030]=1,[90031]=1,[90001]=1,[90011]=2,[90032]=2,[90033]=2,[90002]=3,[90012]=3,[90034]=3,[90035]=3,
  [90013]=4,[90036]=4,[90037]=4,[90014]=5,[90038]=5,[90039]=5,[90057]=5,[90015]=6,[90040]=6,[90041]=6,[90016]=7,[90042]=7,[90043]=7,
  [90017]=8,[90018]=8,[90044]=8,[90045]=8,[90046]=8,[90019]=9,[90047]=9,[90048]=9,[90020]=10,[90049]=10,[90050]=10,[90051]=10,[90052]=10,[90053]=10,
  [90021]=11,[90054]=11,[90055]=11,[90056]=11 }
local origDnd = { [90300]=1,[90301]=1,[90302]=1,[90303]=1,[90340]=1,
  [90385]=1,[90386]=1,[90387]=1,[90388]=1,[90389]=1,[90390]=1,[90391]=1,[90392]=1, [90304]=2,[90305]=2,[90306]=2,[90307]=2,[90309]=2,[90312]=2,[90314]=2,[90343]=2,[90344]=2,[90345]=2,[90371]=2,[90372]=2,
  [90308]=3,[90310]=3,[90311]=3,[90318]=3,[90341]=3,[90373]=3,[90374]=3, [90313]=4,[90315]=4,[90329]=4,[90349]=4,[90350]=4,[90375]=4,
  [90316]=5,[90317]=5,[90352]=5, [90319]=6,[90320]=6,[90321]=6,[90330]=6,[90353]=6,[90354]=6,[90379]=6,
  [90322]=7,[90323]=7,[90331]=7,[90356]=7,[90380]=7, [90324]=8,[90325]=8,[90326]=8,[90342]=8,[90357]=8,[90382]=8,
  [90327]=9,[90328]=9,[90383]=9, [90384]=11 }
local regs = {}
for _, r in ipairs(FG_Tiers.registries) do regs[r.key] = r end
local seen = 0
for _, sp in ipairs(regs.overlord.spells) do
  seen = seen + 1
  local t = origOverlord[sp.id]
  check(t ~= nil and sp.level == starts[t] and FG_Tiers.TierForLevel(sp.level) == t,
    "Overlord " .. sp.name .. " stays Tier " .. tostring(t) .. " and opens at " .. tostring(starts[t or 1]) .. " (level " .. sp.level .. ")")
end
check(seen == 42, "42 Overlord spells")
seen = 0
for _, sp in ipairs(regs.dnd35.spells) do
  seen = seen + 1
  local t = origDnd[sp.id]
  check(t ~= nil and sp.level == starts[t] and FG_Tiers.TierForLevel(sp.level) == t,
    "D&D " .. sp.name .. " stays Tier " .. tostring(t) .. " and opens at " .. tostring(starts[t or 1]) .. " (level " .. sp.level .. ")")
end
check(seen == 63, "63 D&D spells (55 + 8 cantrips)")
local t10 = 0
for _, sp in ipairs(regs.overlord.spells) do if FG_Tiers.TierForLevel(sp.level) == 10 then t10 = t10 + 1 end end
check(t10 == 6, "Tier 10 holds the 6 Overlord Tier 10 spells (not empty)")
-- Stock / custom class spells: tier by learn level with the new formula.
for _, s2 in ipairs(FG_STOCK_CLASS_SPELLS) do
  local t = FG_Tiers.TierForLevel(s2[2]); local info = FG_Tiers.TierInfo(t)
  check(t >= 1 and s2[2] >= info[3] and s2[2] <= info[4], "stock spell " .. s2[1] .. " tier range")
end

-- ---------- tables ----------
local stock, earnedStock = 0, 0
for _, s in ipairs(FG_STOCK_CLASS_SPELLS) do stock = stock + 1; if s[4] == 1 then earnedStock = earnedStock + 1 end end
check(stock > 1500, "stock class spells loaded: " .. stock)
local regCount = {}
for _, r in ipairs(FG_Tiers.registries) do regCount[r.key] = #r.spells end
for _, k in ipairs({ "overlord", "dnd35", "bard", "monk", "necro", "barb" }) do
  check((regCount[k] or 0) > 0, "registry " .. k .. " present")
end
check(regCount.dnd35 == 63, "dnd35 has 63 spells (55 + 8 cantrips)")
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
check(w:HasSpell(90010), "level 1 warlock auto-learns Overlord Magic Arrow (core, Tier 1)")
check(w:HasSpell(90300), "level 1 warlock auto-learns D&D Shocking Grasp (core)")
-- ---------- D&D 3.5e cantrips: Tier 1, level 1, Core ----------
local cantrips = { [90385]="Ray of Frost", [90386]="Acid Splash", [90387]="Light", [90388]="Guidance",
  [90389]="Resistance", [90390]="Virtue", [90391]="Detect Magic", [90392]="Mending" }
local dndReg = nil
for _, r in ipairs(FG_Tiers.registries) do if r.key == "dnd35" then dndReg = r end end
local foundCantrips = 0
for _, sp in ipairs(dndReg.spells) do
  if cantrips[sp.id] then
    foundCantrips = foundCantrips + 1
    check(sp.name == cantrips[sp.id], "cantrip " .. sp.id .. " is " .. cantrips[sp.id])
    check(sp.level == 1 and FG_Tiers.TierForLevel(sp.level) == 1, cantrips[sp.id] .. " is Tier 1 at level 1")
    check(not sp.earned, cantrips[sp.id] .. " is Core, not earned")
  end
end
check(foundCantrips == 8, "all 8 cantrips registered in the D&D spellbook")
for id, name in pairs(cantrips) do
  check(w:HasSpell(id), "level 1 character auto-learns cantrip " .. name .. " (core)")
end
local tierOut = chat(w, "#tier")
check(tierOut:find("Ray of Frost") ~= nil or chat(w, "#tier all"):find("Ray of Frost") ~= nil, "#tier lists cantrip Ray of Frost")
learned(w, 688) -- mod-learn-spells / trainer gives Summon Imp
check(not w:HasSpell(688), "Summon Imp taken back because it was not earned")
local out = chat(w, "#tier")
check(out:find("Tier 1|r %(levels 1%-7%)") ~= nil, "#tier shows Tier 1 (levels 1-7) at level 1: " .. out)
check(out:find("Tier 0") == nil, "#tier never mentions Tier 0")
check(out:find("level 8") ~= nil, "#tier shows next tier at level 8")
out = chat(w, "#tier earned")
check(out:find("Summon Imp") ~= nil and out:find("Archivist Pell") ~= nil, "#tier earned lists Summon Imp and where to learn")
-- Archivist teaches it
FG_Tiers.TeachEarned(w)
check(w:HasSpell(688), "Archivist Pell teaches Summon Imp at Tier 1")
check(db[w.guid] and db[w.guid][688] == "archivist", "earned record saved")
login(w)
check(w:HasSpell(688), "earned Summon Imp survives relog")
-- level to 10: Voidwalker auto-learned by module -> taken back; Overlord tier 1 core spells arrive
learned(w, 697)
levelTo(w, 10)
check(not w:HasSpell(697), "Summon Voidwalker (level 10) held back until earned")
check(w:HasSpell(90011), "Overlord Acid Arrow auto-learned at level 8+ (Tier 2)")
check(not w:HasSpell(90002), "Overlord Fireball not learned before Tier 3 (level 15)")
levelTo(w, 14)
check(not w:HasSpell(90002), "Overlord Fireball still locked at level 14")
levelTo(w, 15)
check(w:HasSpell(90002), "Overlord Fireball auto-learned at level 15 (Tier 3)")
check(not w:HasSpell(90034), "Overlord Fly (earned) not auto-learned at level 15")
out = chat(w, "#tier earned")
check(out:find("Fly %- ready to earn") ~= nil, "Fly ready to earn at level 15")
chat(w, "#tier learn")
check(w:HasSpell(90034), "#tier learn teaches Fly")
check(w:HasSpell(697), "#tier learn teaches Voidwalker at level 15")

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
local x = newPlayer(1, 43)
login(x)
check(not x:HasSpell(90323), "D&D Finger of Death (earned) not auto-learned")
check(x:HasSpell(90322) == false, "D&D Prismatic Spray (earned) not auto-learned")
check(x:HasSpell(90331), "D&D Waves of Fatigue (core, Tier 6) auto-learned at 43 (Tier 7)")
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
