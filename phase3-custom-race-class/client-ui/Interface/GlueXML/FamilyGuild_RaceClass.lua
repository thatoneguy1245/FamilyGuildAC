-- Family Guild Phase 3 — GlueXML definitions for Duskborn (ID 12), Runecaster (ID 10) & Bard (ID 12)
-- Requires a WotLK 3.3.5a (12340) client copy with GlueXML signature check unlocked.
-- Include this file from Interface/GlueXML/GlueXML.toc (or append to GlueStrings.lua / CharacterCreate.lua).

RACE_INFO_DUSKBORN = "Mortals tempered by the Lampwrights' eternal lanterns. Duskborn channel twilight energy with ease and walk freely among both Horde and Alliance towns in Family Guild."
RACE_INFO_DUSKBORN_FEMALE = RACE_INFO_DUSKBORN

CLASS_INFO_RUNECASTER = "An arcane scholar and battle-warden of the Lampwrights Guild who etches glowing lantern-runes in midair for offense, protective wards, and restorative sigils."
CLASS_INFO_RUNECASTER_FEMALE = CLASS_INFO_RUNECASTER

CLASS_INFO_BARD = "An arcane minstrel and battlefield commander whose songs inspire allies to heroic feats, mend wounds, shatter enemy lines with sonic blasts, and lock foes in irresistible rhythms."
CLASS_INFO_BARD_FEMALE = CLASS_INFO_BARD

-- Character creation screen button metadata (used by CharacterCreate.lua)
if RACE_ICON_TCOORDS then
    -- Reuses the Blood Elf icon coords by default (swap to SCOURGE coords if using Undead model)
    RACE_ICON_TCOORDS["DUSKBORN_MALE"]   = { 0.5, 0.75, 0.25, 0.5 }
    RACE_ICON_TCOORDS["DUSKBORN_FEMALE"] = { 0.5, 0.75, 0.75, 1.0 }
end

if CLASS_ICON_TCOORDS then
    -- Reuses stock class-icon atlas coordinates until custom BLP art is added
    CLASS_ICON_TCOORDS["RUNECASTER"] = { 0.25, 0.49609375, 0.0, 0.25 }
    CLASS_ICON_TCOORDS["BARD"]       = { 0.25, 0.49609375, 0.25, 0.5 }
end

if MAX_RACES and MAX_RACES < 12 then
    MAX_RACES = 12
end

if MAX_CLASSES_PER_RACE and MAX_CLASSES_PER_RACE < 12 then
    MAX_CLASSES_PER_RACE = 12
end
