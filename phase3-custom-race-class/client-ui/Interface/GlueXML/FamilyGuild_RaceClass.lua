-- Family Guild Phase 3 — GlueXML definitions for Duskborn (ID 12) & custom classes:
-- Runecaster (10), Bard (12), Monk (13), Necromancer (14), Barbarian (15).
-- Requires a WotLK 3.3.5a (12340) client copy with GlueXML signature check unlocked.
-- Include this file from Interface/GlueXML/GlueXML.toc (or append to GlueStrings.lua / CharacterCreate.lua).

RACE_INFO_DUSKBORN = "Mortals tempered by the Lampwrights' eternal lanterns. Duskborn channel twilight energy with ease and walk freely among both Horde and Alliance towns in Family Guild."
RACE_INFO_DUSKBORN_FEMALE = RACE_INFO_DUSKBORN

CLASS_INFO_RUNECASTER = "An arcane scholar and battle-warden of the Lampwrights Guild who etches glowing lantern-runes in midair for offense, protective wards, and restorative sigils."
CLASS_INFO_RUNECASTER_FEMALE = CLASS_INFO_RUNECASTER

CLASS_INFO_BARD = "An arcane minstrel and battlefield commander whose songs inspire allies to heroic feats, mend wounds, shatter enemy lines with sonic blasts, and lock foes in irresistible rhythms."
CLASS_INFO_BARD_FEMALE = CLASS_INFO_BARD

CLASS_INFO_MONK = "A disciplined martial artist who channels inner ki into blinding palm strikes, spinning kicks, iron-hard defense, and restorative mist."
CLASS_INFO_MONK_FEMALE = CLASS_INFO_MONK

CLASS_INFO_NECROMANCER = "A master of grave magic and dark arcana who raises undead servants, drains life force, and unleashes devastating necrotic plagues and curses."
CLASS_INFO_NECROMANCER_FEMALE = CLASS_INFO_NECROMANCER

CLASS_INFO_BARBARIAN = "A ferocious primal warrior fueled by battle rage, cleaving through enemy lines with unstoppable fury, titanic strikes, and rallying warcries."
CLASS_INFO_BARBARIAN_FEMALE = CLASS_INFO_BARBARIAN

-- Character creation screen button metadata (used by CharacterCreate.lua)
if RACE_ICON_TCOORDS then
    RACE_ICON_TCOORDS["DUSKBORN_MALE"]   = { 0.5, 0.75, 0.25, 0.5 }
    RACE_ICON_TCOORDS["DUSKBORN_FEMALE"] = { 0.5, 0.75, 0.75, 1.0 }
end

if CLASS_ICON_TCOORDS then
    CLASS_ICON_TCOORDS["RUNECASTER"]  = { 0.25, 0.49609375, 0.0,  0.25 }
    CLASS_ICON_TCOORDS["BARD"]        = { 0.25, 0.49609375, 0.25, 0.5  }
    CLASS_ICON_TCOORDS["MONK"]        = { 0.49609375, 0.7421875, 0.0,  0.25 }
    CLASS_ICON_TCOORDS["NECROMANCER"] = { 0.7421875,  0.98828125, 0.25, 0.5 }
    CLASS_ICON_TCOORDS["BARBARIAN"]   = { 0.0,  0.25, 0.0,  0.25 }
end

if MAX_RACES and MAX_RACES < 12 then
    MAX_RACES = 12
end

if MAX_CLASSES_PER_RACE and MAX_CLASSES_PER_RACE < 15 then
    MAX_CLASSES_PER_RACE = 15
end
