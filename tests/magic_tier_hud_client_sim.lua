-- Runs the AIO client Magic Tier code against a mocked WoW 3.3.5a client API.
-- Checks that the tier button lives inside the Character Info window (PaperDollFrame) and that
-- nothing is drawn on the main screen (UIParent) during normal play.
-- Run from the repo root:  lua5.1 tests/magic_tier_hud_client_sim.lua
local failures, checks = 0, 0
local function check(cond, msg) checks = checks + 1; if not cond then failures = failures + 1; print("FAIL: " .. msg) end end

local methods = {}
local function newObj(kind, name)
  local o = { _kind = kind, _name = name, _shown = true, _scripts = {}, _text = "", _points = {} }
  return setmetatable(o, { __index = methods })
end
function methods:SetSize(w, h) self._w, self._h = w, h end
function methods:SetWidth(w) self._w = w end
function methods:SetHeight(h) self._h = h end
function methods:GetWidth() return self._w or 0 end
function methods:SetPoint(...) table.insert(self._points, { ... }) end
function methods:GetPoint(i) local p = self._points[i]; if not p then return nil end; return unpack(p) end
function methods:ClearAllPoints() self._points = {} end
function methods:SetFrameStrata(s) self._strata = s end
function methods:SetFrameLevel(l) self._level = l end
function methods:GetFrameLevel() return self._level or 1 end
function methods:SetMovable(m) self._movable = m end
function methods:EnableMouse() end
function methods:RegisterForClicks(...) self._clicks = { ... } end
function methods:RegisterForDrag(...) self._drag = { ... } end
function methods:SetClampedToScreen() end
function methods:SetBackdrop() end
function methods:SetBackdropColor() end
function methods:SetBackdropBorderColor() end
function methods:SetScript(k, fn) self._scripts[k] = fn end
function methods:GetScript(k) return self._scripts[k] end
function methods:CreateFontString() return newObj("FontString") end
function methods:CreateTexture() return newObj("Texture") end
function methods:SetFont() end
function methods:SetText(t) self._text = t end
function methods:GetText() return self._text end
function methods:SetJustifyH() end
function methods:SetJustifyV() end
function methods:GetStringWidth() return #(self._text or "") * 6 end
function methods:GetStringHeight() return 100 end
function methods:Show() self._shown = true end
function methods:Hide() self._shown = false end
function methods:IsShown() return self._shown end
function methods:StartMoving() end
function methods:StopMovingOrSizing() end
function methods:LockHighlight() end
function methods:UnlockHighlight() end
function methods:RegisterEvent(e) self._event = e end
function methods:SetScrollChild() end
function methods:SetVerticalScroll() end
function methods:GetName() return self._name end
function methods:GetParent() return self._parent end

UIParent = newObj("Frame", "UIParent")
CharacterFrame = newObj("Frame", "CharacterFrame")
PaperDollFrame = newObj("Frame", "PaperDollFrame")
CharacterFrame._shown = false
PaperDollFrame._shown = false
DEFAULT_CHAT_FRAME = { AddMessage = function(_, m) end }
GameTooltip = newObj("GameTooltip")
function GameTooltip:SetOwner() end
function GameTooltip:AddLine() end
UISpecialFrames = {}
SlashCmdList = {}
unpack = unpack or table.unpack

local created = {}
function CreateFrame(kind, name, parent, template)
  local o = newObj(kind, name)
  o._parent = parent
  if name then _G[name] = o end
  table.insert(created, o)
  return o
end

local clientHandlers = {}
local sentToServer = {}
AIO = {
  AddAddon = function() return nil end, -- client side
  AddHandlers = function(name, t) clientHandlers[name] = t; return t end,
  Handle = function(channel, handler, ...) table.insert(sentToServer, { channel, handler }) end,
  SavePosition = function() end,
  AddSavedVarChar = function() end,
}

local chunk, err = loadfile("scripts/lua/familyguild/fg_magic_tier_hud_client.lua")
check(chunk ~= nil, "client file loads: " .. tostring(err))
local ok, rerr = pcall(chunk)
check(ok, "client file runs on client: " .. tostring(rerr))

local badge = _G.FGTierHUDBadge
local win = _G.FGTierHUDWindow
check(badge ~= nil and win ~= nil, "tier button and window created")
check(win and not win:IsShown(), "window starts hidden")
check(clientHandlers.FGTierHUD and clientHandlers.FGTierHUD.Update ~= nil, "Update handler registered")
check(SlashCmdList["FGTIERHUD"] ~= nil, "/fgtier registered")

-- Placement: inside the character sheet, not on the main screen.
check(badge and badge:GetParent() == PaperDollFrame, "tier button is a child of PaperDollFrame (Character Info window)")
check(badge and badge:GetParent() ~= UIParent, "tier button is NOT attached to UIParent")
local uiParentButtons = 0
for _, o in ipairs(created) do
  if o._parent == UIParent and o._kind == "Button" then uiParentButtons = uiParentButtons + 1 end
end
check(uiParentButtons == 0, "no buttons created on UIParent")
check(badge and not badge._movable, "tier button is not movable (fixed in the character sheet)")
check(badge and badge._drag == nil, "tier button has no drag handler")
local p1 = badge and badge._points[1]
check(p1 and p1[2] == PaperDollFrame, "tier button anchored to PaperDollFrame")

local function snap(level, tier, badgeText, castLine)
  local tiers = {}
  for i = 1, 11 do
    local mn = (i - 1) * 7 + 1
    tiers[i] = { tier = i, name = i == 11 and "Super-Tier" or ("Tier " .. i), min = mn, max = i == 11 and 100 or mn + 6,
      unlocked = i <= tier,
      core = { { n = "Core Spell " .. i, l = mn, s = i <= tier and "learned" or "locked" } },
      earned = { { n = "Earned Spell " .. i, l = mn, s = i < tier and "learned" or (i == tier and "ready" or "locked") } } }
  end
  return { level = level, tier = tier, tierName = tiers[tier].name, badge = badgeText, castLine = castLine,
           nextLevel = tier < 11 and tier * 7 + 1 or nil, nextTier = tier < 11 and ("Tier " .. (tier + 1)) or nil,
           counts = { coreLearned = 3, coreTotal = 4, earnedLearned = 0, earnedReady = 1 }, tiers = tiers }
end

local H = clientHandlers.FGTierHUD
H.Update(nil, snap(17, 3, "Tier 3 (Lv 15-21)", "You can currently cast up to Tier 3 (levels 15-21)"))
-- Updates must not pop anything onto the main screen.
check(not win:IsShown(), "server update does not open the window")

-- click on the character-sheet button opens the tier window
badge._scripts.OnClick(badge, "LeftButton")
check(win:IsShown(), "clicking the character-sheet button opens the tier window")
local requested = false
for _, s in ipairs(sentToServer) do if s[2] == "Request" then requested = true end end
check(requested, "opening the window asks the server for a fresh snapshot")
badge._scripts.OnClick(badge, "LeftButton")
check(not win:IsShown(), "clicking again closes the window")

selectedTier = 11
FGTierHUD_Refresh()

-- tooltip
badge._scripts.OnEnter(badge)
badge._scripts.OnLeave(badge)

-- /fgtier opens the window directly; /fgtier hide closes it
SlashCmdList["FGTIERHUD"]("")
check(win:IsShown(), "/fgtier opens the tier window")
SlashCmdList["FGTIERHUD"]("hide")
check(not win:IsShown(), "/fgtier hide closes the tier window")

-- #tier hud (server Toggle) opens the window directly
H.Update(nil, snap(80, 11, "Super-Tier (Lv 71+)", "You can currently cast up to Super-Tier (levels 71-100)"))
H.Toggle()
check(win:IsShown(), "#tier hud opens the tier window")
H.Toggle()
check(not win:IsShown(), "#tier hud again closes the tier window")
check(badge:GetParent() == PaperDollFrame, "button stays inside the character sheet after updates")
H.Update(nil, "garbage")
H.Update(nil, nil)

-- On the server the same file must just return (ALE runs it as a script).
GetLuaEngine = function() return "ALE" end
local ok2, err2 = pcall(chunk)
check(ok2, "client file is a no-op on the server: " .. tostring(err2))

print(string.format("%d checks, %d failures", checks, failures))
os.exit(failures == 0 and 0 or 1)
