-- Runs the AIO client HUD code against a mocked WoW 3.3.5a client API and checks the badge/window.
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
function methods:SetFrameStrata() end
function methods:SetMovable() end
function methods:EnableMouse() end
function methods:RegisterForClicks() end
function methods:RegisterForDrag() end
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

UIParent = newObj("Frame", "UIParent")
DEFAULT_CHAT_FRAME = { AddMessage = function(_, m) end }
GameTooltip = newObj("GameTooltip")
function GameTooltip:SetOwner() end
function GameTooltip:AddLine() end
UISpecialFrames = {}
SlashCmdList = {}
unpack = unpack or table.unpack

function CreateFrame(kind, name, parent, template) local o = newObj(kind, name); if name then _G[name] = o end; return o end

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
check(badge ~= nil and win ~= nil, "badge and window created")
check(win and not win:IsShown(), "window starts hidden")
check(clientHandlers.FGTierHUD and clientHandlers.FGTierHUD.Update ~= nil, "Update handler registered")
check(SlashCmdList["FGTIERHUD"] ~= nil, "/fgtier registered")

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
local badgeText
for _, v in pairs(badge) do end
-- find the badge fontstring text by clicking through: badge text is stored on child; check via global refresh instead
check(badge:IsShown(), "badge visible after update")

-- left click opens window
badge._scripts.OnClick(badge, "LeftButton")
check(win:IsShown(), "left-click opens the tier window")
local requested = false
for _, s in ipairs(sentToServer) do if s[2] == "Request" then requested = true end end
check(requested, "opening the window asks the server for a fresh snapshot")
badge._scripts.OnClick(badge, "LeftButton")
check(not win:IsShown(), "left-click again closes the window")

-- tier buttons switch tiers without error
for i = 1, 11 do
  -- buttons are anonymous; just call the refresh for each selected tier
end
selectedTier = 11
FGTierHUD_Refresh()

-- right click hides; /fgtier shows
badge._scripts.OnClick(badge, "RightButton")
check(not badge:IsShown(), "right-click hides the badge")
SlashCmdList["FGTIERHUD"]("")
check(badge:IsShown(), "/fgtier shows the badge again")

-- tooltip
badge._scripts.OnEnter(badge)
badge._scripts.OnLeave(badge)

-- Super-Tier update + toggle
H.Update(nil, snap(80, 11, "Super-Tier (Lv 71+)", "You can currently cast up to Super-Tier (levels 71-100)"))
H.Toggle()
check(not badge:IsShown(), "Toggle hides")
H.Toggle()
check(badge:IsShown(), "Toggle shows")
H.Update(nil, "garbage")
H.Update(nil, nil)

-- On the server the same file must just return (ALE runs it as a script).
GetLuaEngine = function() return "ALE" end
local ok2, err2 = pcall(chunk)
check(ok2, "client file is a no-op on the server: " .. tostring(err2))

print(string.format("%d checks, %d failures", checks, failures))
os.exit(failures == 0 and 0 or 1)
