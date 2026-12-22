-- Family Guild: Magic Tier button inside the Character Info window (client side, delivered by AIO).
--
-- This file lives on the SERVER next to fg_magic_tier_hud.lua. AIO reads it at startup and sends it
-- to each player's AIO_Client addon, which runs it. Nothing needs to be copied into the client
-- except the AIO_Client addon itself.
--
-- David: "I don't want a tier badge on the screen all of the time as it might get in the way."
-- So there is NO floating on-screen badge. A small button such as "Tier 3 (Lv 15-21)" sits inside
-- the Character Info window (CharacterFrame / PaperDollFrame, opened with the C key). It is only
-- visible while that window is open. Clicking it opens the Magic Tiers window (Core vs Earned
-- spells for each tier). /fgtier, /tierhud and #tier hud open the Magic Tiers window directly.

-- On the server ALE also runs this file as a script. The server script fg_magic_tier_hud.lua already
-- registers this file's code with AIO.AddAddonCode, so on the server just stop here.
if type(GetLuaEngine) == "function" then
  return
end

local AIO = AIO
if type(AIO) ~= "table" then
  -- AIO_Client addon is not installed on this PC: do nothing.
  return
end

local CHANNEL = "FGTierHUD"
local handlers = AIO.AddHandlers(CHANNEL, {})

local snapshot
local selectedTier

local STATUS_COLOR = {
  learned = "|cff88ff88",
  ready = "|cffffd100",
  locked = "|cff888888",
}
local STATUS_MARK = {
  learned = "*",
  ready = "",
  locked = "",
}

---------------------------------------------------------------------------
-- Tier button inside the Character Info window
---------------------------------------------------------------------------
-- Parented to PaperDollFrame (the "Character" tab of CharacterFrame) so it shows only while the
-- character sheet is open, and hides with it. Never parented to UIParent.
local sheet = PaperDollFrame or CharacterFrame
local badge = CreateFrame("Button", "FGTierHUDBadge", sheet or UIParent)
badge:SetSize(130, 22)
badge:SetFrameLevel((sheet and sheet.GetFrameLevel and sheet:GetFrameLevel() or 1) + 5)
badge:EnableMouse(true)
badge:RegisterForClicks("LeftButtonUp")
badge:SetBackdrop({
  bgFile = "Interface\\Tooltips\\UI-Tooltip-Background",
  edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
  tile = true, tileSize = 16, edgeSize = 12,
  insets = { left = 3, right = 3, top = 3, bottom = 3 },
})
badge:SetBackdropColor(0.05, 0.08, 0.15, 0.9)
badge:SetBackdropBorderColor(0.4, 0.8, 1, 1)
-- Top centre of the character sheet, just under the character name / title bar.
badge:SetPoint("TOP", sheet or UIParent, "TOP", 8, -42)

local badgeText = badge:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
badgeText:SetPoint("CENTER", badge, "CENTER", 0, 0)
badgeText:SetText("Magic Tier ...")

-- If the character sheet was not available at load time, never show the button on the main screen.
if not sheet then badge:Hide() end

---------------------------------------------------------------------------
-- Window
---------------------------------------------------------------------------
local win = CreateFrame("Frame", "FGTierHUDWindow", UIParent)
win:SetSize(560, 420)
win:SetPoint("CENTER", UIParent, "CENTER", 0, 40)
win:SetFrameStrata("DIALOG")
win:SetMovable(true)
win:EnableMouse(true)
win:RegisterForDrag("LeftButton")
win:SetScript("OnDragStart", function(self) self:StartMoving() end)
win:SetScript("OnDragStop", function(self) self:StopMovingOrSizing() end)
win:SetClampedToScreen(true)
win:SetBackdrop({
  bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background",
  edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
  tile = true, tileSize = 32, edgeSize = 32,
  insets = { left = 11, right = 12, top = 12, bottom = 11 },
})
win:Hide()
if UISpecialFrames then table.insert(UISpecialFrames, "FGTierHUDWindow") end -- Esc closes it

local title = win:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
title:SetPoint("TOP", win, "TOP", 0, -18)
title:SetText("Magic Tiers")

local close = CreateFrame("Button", nil, win, "UIPanelCloseButton")
close:SetPoint("TOPRIGHT", win, "TOPRIGHT", -6, -6)

local headline = win:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
headline:SetPoint("TOP", title, "BOTTOM", 0, -6)
headline:SetWidth(520)
headline:SetText("")

local subline = win:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
subline:SetPoint("TOP", headline, "BOTTOM", 0, -3)
subline:SetWidth(520)
subline:SetText("")

-- Tier selector buttons (two rows: Tier 1-6, Tier 7-10 + Super-Tier)
local tierButtons = {}
for i = 1, 11 do
  local b = CreateFrame("Button", nil, win, "UIPanelButtonTemplate")
  local col = (i - 1) % 6
  local row = math.floor((i - 1) / 6)
  b:SetSize(i == 11 and 86 or 80, 20)
  b:SetPoint("TOPLEFT", win, "TOPLEFT", 22 + col * 86, -78 - row * 22)
  b:SetText(i == 11 and "Super" or ("Tier " .. i))
  b:SetScript("OnClick", function()
    selectedTier = i
    if FGTierHUD_Refresh then FGTierHUD_Refresh() end
  end)
  tierButtons[i] = b
end

local tierLabel = win:CreateFontString(nil, "OVERLAY", "GameFontNormal")
tierLabel:SetPoint("TOPLEFT", win, "TOPLEFT", 24, -128)
tierLabel:SetText("")

-- Scrollable spell list
local scroll = CreateFrame("ScrollFrame", "FGTierHUDScroll", win, "UIPanelScrollFrameTemplate")
scroll:SetPoint("TOPLEFT", win, "TOPLEFT", 24, -146)
scroll:SetPoint("BOTTOMRIGHT", win, "BOTTOMRIGHT", -46, 40)

local content = CreateFrame("Frame", nil, scroll)
content:SetSize(490, 10)
scroll:SetScrollChild(content)

local listText = content:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
listText:SetPoint("TOPLEFT", content, "TOPLEFT", 0, 0)
listText:SetWidth(480)
listText:SetJustifyH("LEFT")
listText:SetJustifyV("TOP")
listText:SetText("")

local legend = win:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
legend:SetPoint("BOTTOM", win, "BOTTOM", 0, 20)
legend:SetText("|cff88ff88* learned|r   |cffffd100gold = core not learned / earned ready|r   |cffff8800orange = earned|r   |cff888888grey = higher tier|r")

---------------------------------------------------------------------------
-- Rendering
---------------------------------------------------------------------------
local function spellLine(r, earned)
  local color = STATUS_COLOR[r.s] or "|cffffffff"
  if earned and r.s == "ready" then color = "|cffff8800" end
  local extra = ""
  if r.s == "locked" then extra = " (level " .. tostring(r.l) .. ")" end
  if earned and r.s == "ready" then extra = " (ready to earn)" end
  return "   " .. color .. STATUS_MARK[r.s] .. tostring(r.n) .. extra .. "|r"
end

local function renderList()
  if not snapshot then return end
  local t = snapshot.tiers[selectedTier or snapshot.tier]
  if not t then return end
  local state = t.unlocked and "|cff88ff88unlocked|r" or "|cff888888locked|r"
  local range = (t.tier == 11) and ("levels " .. t.min .. "+") or ("levels " .. t.min .. "-" .. t.max)
  tierLabel:SetText(t.name .. " (" .. range .. ") - " .. state .. (t.tier == snapshot.tier and "  |cff66ccff<-- your tier|r" or ""))
  for i, b in ipairs(tierButtons) do
    if i == t.tier then b:LockHighlight() else b:UnlockHighlight() end
  end
  local lines = {}
  lines[#lines + 1] = "|cff66ccffCore spells|r |cffaaaaaa(learned automatically at this tier)|r"
  if #t.core == 0 then lines[#lines + 1] = "   |cff888888none listed for your class|r" end
  for _, r in ipairs(t.core) do lines[#lines + 1] = spellLine(r, false) end
  lines[#lines + 1] = " "
  lines[#lines + 1] = "|cffff8800Earned spells|r |cffaaaaaa(Archivist Pell, #tier learn, quests, tomes)|r"
  if #t.earned == 0 then lines[#lines + 1] = "   |cff888888none listed for your class|r" end
  for _, r in ipairs(t.earned) do lines[#lines + 1] = spellLine(r, true) end
  listText:SetText(table.concat(lines, "\n"))
  local h = listText:GetStringHeight() or 10
  content:SetHeight(math.max(h + 10, 10))
  scroll:SetVerticalScroll(0)
end

function FGTierHUD_Refresh()
  if not snapshot then return end
  badgeText:SetText(snapshot.badge or "Magic Tier")
  local w = (badgeText:GetStringWidth() or 100) + 22
  badge:SetWidth(math.max(w, 110))
  headline:SetText("|cffffd100" .. tostring(snapshot.castLine or "") .. "|r")
  local c = snapshot.counts or {}
  local nxt = snapshot.nextLevel and ("Next: " .. tostring(snapshot.nextTier) .. " at level " .. tostring(snapshot.nextLevel)) or "Highest tier reached"
  subline:SetText("Level " .. tostring(snapshot.level) .. "   |   " .. nxt .. "   |   Core learned "
    .. tostring(c.coreLearned or 0) .. "/" .. tostring(c.coreTotal or 0) .. "   |   Earned ready: " .. tostring(c.earnedReady or 0))
  renderList()
end

---------------------------------------------------------------------------
-- Interaction
---------------------------------------------------------------------------
local function openWindow()
  selectedTier = snapshot and snapshot.tier or 1
  AIO.Handle(CHANNEL, "Request")
  FGTierHUD_Refresh()
  win:Show()
end

local function toggleWindow()
  if win:IsShown() then win:Hide() else openWindow() end
end

badge:SetScript("OnClick", function()
  toggleWindow()
end)

badge:SetScript("OnEnter", function(self)
  GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
  if snapshot then
    GameTooltip:AddLine(snapshot.castLine or "", 1, 0.82, 0)
    GameTooltip:AddLine("Click: show Core and Earned spells by tier", 1, 1, 1)
  else
    GameTooltip:AddLine("Magic Tier: waiting for the server...", 1, 1, 1)
  end
  GameTooltip:Show()
end)
badge:SetScript("OnLeave", function() GameTooltip:Hide() end)

SLASH_FGTIERHUD1 = "/fgtier"
SLASH_FGTIERHUD2 = "/tierhud"
SlashCmdList["FGTIERHUD"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "hide" then win:Hide() return end
  toggleWindow()
end

---------------------------------------------------------------------------
-- Server messages
---------------------------------------------------------------------------
function handlers.Update(player, snap)
  if type(snap) ~= "table" then return end
  local prevTier = snapshot and snapshot.tier
  snapshot = snap
  if not selectedTier then selectedTier = snap.tier end
  FGTierHUD_Refresh()
  if prevTier and snap.tier and snap.tier > prevTier then
    DEFAULT_CHAT_FRAME:AddMessage("|cff66ccff[Magic Tiers]|r " .. tostring(snap.castLine))
  end
end

-- #tier hud: open (or close) the Magic Tiers window. Never shows anything on the main screen.
function handlers.Toggle(player)
  toggleWindow()
end

-- Ask for the first snapshot once the UI is up.
local init = CreateFrame("Frame")
init:RegisterEvent("PLAYER_ENTERING_WORLD")
init:SetScript("OnEvent", function()
  AIO.Handle(CHANNEL, "Request")
end)
