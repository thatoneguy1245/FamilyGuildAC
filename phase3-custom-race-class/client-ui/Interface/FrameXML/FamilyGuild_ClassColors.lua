-- Family Guild Phase 3 — In-Game FrameXML definitions for custom classes:
-- Runecaster (10), Bard (12), Monk (13), Necromancer (14), Barbarian (15).
-- Registers class colors, localized names, and icon coordinates so party frames,
-- chat class-coloring, and character sheets display custom classes cleanly.

if RAID_CLASS_COLORS then
    RAID_CLASS_COLORS["RUNECASTER"]  = { r = 0.58, g = 0.44, b = 0.96, colorStr = "ff9470f5" }
    RAID_CLASS_COLORS["BARD"]        = { r = 0.96, g = 0.76, b = 0.26, colorStr = "fff5c242" }
    RAID_CLASS_COLORS["MONK"]        = { r = 0.00, g = 1.00, b = 0.59, colorStr = "ff00ff96" }
    RAID_CLASS_COLORS["NECROMANCER"] = { r = 0.36, g = 0.88, b = 0.90, colorStr = "ff5ce1e6" }
    RAID_CLASS_COLORS["BARBARIAN"]   = { r = 0.88, g = 0.35, b = 0.17, colorStr = "ffe05a2b" }
end

if LOCALIZED_CLASS_NAMES_MALE then
    LOCALIZED_CLASS_NAMES_MALE["RUNECASTER"]  = "Runecaster"
    LOCALIZED_CLASS_NAMES_MALE["BARD"]        = "Bard"
    LOCALIZED_CLASS_NAMES_MALE["MONK"]        = "Monk"
    LOCALIZED_CLASS_NAMES_MALE["NECROMANCER"] = "Necromancer"
    LOCALIZED_CLASS_NAMES_MALE["BARBARIAN"]   = "Barbarian"
end

if LOCALIZED_CLASS_NAMES_FEMALE then
    LOCALIZED_CLASS_NAMES_FEMALE["RUNECASTER"]  = "Runecaster"
    LOCALIZED_CLASS_NAMES_FEMALE["BARD"]        = "Bard"
    LOCALIZED_CLASS_NAMES_FEMALE["MONK"]        = "Monk"
    LOCALIZED_CLASS_NAMES_FEMALE["NECROMANCER"] = "Necromancer"
    LOCALIZED_CLASS_NAMES_FEMALE["BARBARIAN"]   = "Barbarian"
end

if CLASS_ICON_TCOORDS then
    CLASS_ICON_TCOORDS["RUNECASTER"]  = { 0.25, 0.49609375, 0.0,  0.25 }
    CLASS_ICON_TCOORDS["BARD"]        = { 0.25, 0.49609375, 0.25, 0.5  }
    CLASS_ICON_TCOORDS["MONK"]        = { 0.49609375, 0.7421875, 0.0,  0.25 }
    CLASS_ICON_TCOORDS["NECROMANCER"] = { 0.7421875,  0.98828125, 0.25, 0.5 }
    CLASS_ICON_TCOORDS["BARBARIAN"]   = { 0.0,  0.25, 0.0,  0.25 }
end
