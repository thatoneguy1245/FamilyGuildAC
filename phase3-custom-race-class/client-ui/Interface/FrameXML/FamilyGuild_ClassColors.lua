-- Family Guild Phase 3 — In-Game FrameXML definitions for Runecaster (ID 10) & Bard (ID 12)
-- Registers class colors, localized names, and icon coordinates so party frames,
-- chat class-coloring, and character sheets display custom classes cleanly.

if RAID_CLASS_COLORS then
    RAID_CLASS_COLORS["RUNECASTER"] = { r = 0.58, g = 0.44, b = 0.96, colorStr = "ff9470f5" }
    RAID_CLASS_COLORS["BARD"]       = { r = 0.96, g = 0.76, b = 0.26, colorStr = "fff5c242" }
end

if LOCALIZED_CLASS_NAMES_MALE then
    LOCALIZED_CLASS_NAMES_MALE["RUNECASTER"] = "Runecaster"
    LOCALIZED_CLASS_NAMES_MALE["BARD"]       = "Bard"
end

if LOCALIZED_CLASS_NAMES_FEMALE then
    LOCALIZED_CLASS_NAMES_FEMALE["RUNECASTER"] = "Runecaster"
    LOCALIZED_CLASS_NAMES_FEMALE["BARD"]       = "Bard"
end

if CLASS_ICON_TCOORDS then
    CLASS_ICON_TCOORDS["RUNECASTER"] = { 0.25, 0.49609375, 0.0, 0.25 }
    CLASS_ICON_TCOORDS["BARD"]       = { 0.25, 0.49609375, 0.25, 0.5 }
end
