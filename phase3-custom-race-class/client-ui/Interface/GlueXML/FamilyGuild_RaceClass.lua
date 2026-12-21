-- Family Guild Phase 3 — GlueXML definitions for all 12 custom/unlocked races
-- (Duskborn 12 + Goblin 9, Lizardfolk 13, Skeleton 15, Vrykul 16, Taunka 19,
--  Bloodborn 22, Fiendborn 23, Dark Elf 24, Frost Dwarf 25, Murloc 26, Worgen 27)
-- & 5 custom classes (Runecaster 10, Bard 12, Monk 13, Necromancer 14, Barbarian 15).
-- Requires a WotLK 3.3.5a (12340) client copy with GlueXML signature check unlocked.
-- Include this file from Interface/GlueXML/GlueXML.toc (or append to GlueStrings.lua / CharacterCreate.lua).

RACE_INFO_DUSKBORN = "Mortals tempered by the Lampwrights' eternal lanterns. Duskborn channel twilight energy with ease and walk freely among both Horde and Alliance towns in Family Guild."
RACE_INFO_DUSKBORN_FEMALE = RACE_INFO_DUSKBORN

RACE_INFO_GOBLIN = "Clever tinkerers and relentless opportunists armed with alchemical thrusters and razor-sharp wit."
RACE_INFO_GOBLIN_FEMALE = RACE_INFO_GOBLIN

RACE_INFO_LIZARDFOLK = "Armored, amphibious warriors of deep marsh and sea whose thick scales shrug off blows and whose lungs endure beneath the waves."
RACE_INFO_LIZARDFOLK_FEMALE = RACE_INFO_LIZARDFOLK

RACE_INFO_SKELETON = "Unliving bones bound by ancient arcane will. Tireless, fearless, and impervious to mortal panic."
RACE_INFO_SKELETON_FEMALE = RACE_INFO_SKELETON

RACE_INFO_VRYKUL = "Towering giantkin forged in northern frost, famed for indomitable vigor and thunderous battle cries."
RACE_INFO_VRYKUL_FEMALE = RACE_INFO_VRYKUL

RACE_INFO_TAUNKA = "Hardened boreal kin of the frozen wastes who answer winter storms with earth-shaking might."
RACE_INFO_TAUNKA_FEMALE = RACE_INFO_TAUNKA

RACE_INFO_BLOODBORN = "Aristocratic immortals of crimson night who regenerate swiftly and siphon vitality from their foes."
RACE_INFO_BLOODBORN_FEMALE = RACE_INFO_BLOODBORN

RACE_INFO_FIENDBORN = "Horned scions of infernal bloodlines whose arcane wards blunt hostile magic and silence nearby casters."
RACE_INFO_FIENDBORN_FEMALE = RACE_INFO_FIENDBORN

RACE_INFO_DARKELF = "Subterranean elves of lightning reflexes and shadow-craft, fading unseen into darkness at will."
RACE_INFO_DARKELF_FEMALE = RACE_INFO_DARKELF

RACE_INFO_FROSTDWARF = "Ice-carved dwarves of the northern peaks whose rime-forged skin sheds poison, disease, and frost alike."
RACE_INFO_FROSTDWARF_FEMALE = RACE_INFO_FROSTDWARF

RACE_INFO_MURLOC = "Nimble, slippery coastal raiders who wriggle out of any snare and overwhelm prey with boundless energy."
RACE_INFO_MURLOC_FEMALE = RACE_INFO_MURLOC

RACE_INFO_WORGEN = "Feral lupine hunters driven by pack instinct and ferocious bursts of blinding attack speed."
RACE_INFO_WORGEN_FEMALE = RACE_INFO_WORGEN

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
    RACE_ICON_TCOORDS["DUSKBORN_MALE"]     = { 0.5, 0.75, 0.25, 0.5 }
    RACE_ICON_TCOORDS["DUSKBORN_FEMALE"]   = { 0.5, 0.75, 0.75, 1.0 }
    RACE_ICON_TCOORDS["GOBLIN_MALE"]       = { 0.75, 1.0, 0.25, 0.5 }
    RACE_ICON_TCOORDS["GOBLIN_FEMALE"]     = { 0.75, 1.0, 0.75, 1.0 }
    RACE_ICON_TCOORDS["LIZARDFOLK_MALE"]   = { 0.5, 0.75, 0.25, 0.5 }
    RACE_ICON_TCOORDS["LIZARDFOLK_FEMALE"] = { 0.5, 0.75, 0.75, 1.0 }
    RACE_ICON_TCOORDS["SKELETON_MALE"]     = { 0.25, 0.5, 0.25, 0.5 }
    RACE_ICON_TCOORDS["SKELETON_FEMALE"]   = { 0.25, 0.5, 0.75, 1.0 }
    RACE_ICON_TCOORDS["VRYKUL_MALE"]       = { 0.0, 0.25, 0.0,  0.25 }
    RACE_ICON_TCOORDS["VRYKUL_FEMALE"]     = { 0.0, 0.25, 0.5,  0.75 }
    RACE_ICON_TCOORDS["TAUNKA_MALE"]       = { 0.0, 0.25, 0.25, 0.5 }
    RACE_ICON_TCOORDS["TAUNKA_FEMALE"]     = { 0.0, 0.25, 0.75, 1.0 }
    RACE_ICON_TCOORDS["BLOODBORN_MALE"]    = { 0.5, 0.75, 0.25, 0.5 }
    RACE_ICON_TCOORDS["BLOODBORN_FEMALE"]  = { 0.5, 0.75, 0.75, 1.0 }
    RACE_ICON_TCOORDS["FIENDBORN_MALE"]    = { 0.75, 1.0, 0.0,  0.25 }
    RACE_ICON_TCOORDS["FIENDBORN_FEMALE"]  = { 0.75, 1.0, 0.5,  0.75 }
    RACE_ICON_TCOORDS["DARKELF_MALE"]      = { 0.75, 1.0, 0.0,  0.25 }
    RACE_ICON_TCOORDS["DARKELF_FEMALE"]    = { 0.75, 1.0, 0.5,  0.75 }
    RACE_ICON_TCOORDS["FROSTDWARF_MALE"]   = { 0.25, 0.5, 0.0,  0.25 }
    RACE_ICON_TCOORDS["FROSTDWARF_FEMALE"] = { 0.25, 0.5, 0.5,  0.75 }
    RACE_ICON_TCOORDS["MURLOC_MALE"]       = { 0.5, 0.75, 0.0,  0.25 }
    RACE_ICON_TCOORDS["MURLOC_FEMALE"]     = { 0.5, 0.75, 0.5,  0.75 }
    RACE_ICON_TCOORDS["WORGEN_MALE"]       = { 0.0, 0.25, 0.0,  0.25 }
    RACE_ICON_TCOORDS["WORGEN_FEMALE"]     = { 0.0, 0.25, 0.5,  0.75 }
end

if CLASS_ICON_TCOORDS then
    CLASS_ICON_TCOORDS["RUNECASTER"]  = { 0.25, 0.49609375, 0.0,  0.25 }
    CLASS_ICON_TCOORDS["BARD"]        = { 0.25, 0.49609375, 0.25, 0.5  }
    CLASS_ICON_TCOORDS["MONK"]        = { 0.49609375, 0.7421875, 0.0,  0.25 }
    CLASS_ICON_TCOORDS["NECROMANCER"] = { 0.7421875,  0.98828125, 0.25, 0.5 }
    CLASS_ICON_TCOORDS["BARBARIAN"]   = { 0.0,  0.25, 0.0,  0.25 }
end

if MAX_RACES and MAX_RACES < 27 then
    MAX_RACES = 27
end

if MAX_CLASSES_PER_RACE and MAX_CLASSES_PER_RACE < 15 then
    MAX_CLASSES_PER_RACE = 15
end
