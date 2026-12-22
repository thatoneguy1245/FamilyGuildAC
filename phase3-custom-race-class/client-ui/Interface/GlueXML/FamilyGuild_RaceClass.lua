-- Family Guild Phase 3 — GlueXML definitions for all 16 custom/unlocked races
-- (Duskborn 12, Goblin 9, Lizardfolk 13, Pandaren 14, Skeleton 15, Vrykul 16,
--  Vulpera 17, Void Elf 18, Taunka 19, Kul Tiran 20, Bloodborn 22, Fiendborn 23,
--  Dark Elf 24, Frost Dwarf 25, Murloc 26, Worgen 27)
-- & 5 custom classes (Runecaster 10, Bard 12, Monk 13, Necromancer 14, Barbarian 15).
--
-- Client requirement: WotLK 3.3.5a (build 12340) Wow.exe with GlueXML signature
-- verification unlocked (e.g. anzz1/WoWPatcher335) so Interface/GlueXML/ loads.

-- Race lore descriptions (4 new retail WHE races + 12 existing custom/unlocked races)
RACE_INFO_PANDAREN = "Balanced wanderers of ancient Pandaria who pair serene endurance with lightning-quick martial strikes."
RACE_INFO_PANDAREN_FEMALE = RACE_INFO_PANDAREN

RACE_INFO_VULPERA = "Resourceful desert nomads of Vol'dun whose quick reflexes and well-stocked packs turn any skirmish in their favor."
RACE_INFO_VULPERA_FEMALE = RACE_INFO_VULPERA

RACE_INFO_VOIDELF = "Elven scholars who mastered the whispers of the Void, bending shadow and space to outmaneuver every foe."
RACE_INFO_VOIDELF_FEMALE = RACE_INFO_VOIDELF

RACE_INFO_KULTIRAN = "Stalwart seafarers of Kul Tiras forged by storm and tide, shrugging off punishment before answering with a thunderous haymaker."
RACE_INFO_KULTIRAN_FEMALE = RACE_INFO_KULTIRAN

RACE_INFO_DUSKBORN = "Mortals tempered by the eternal lanterns of the Adventurers' Guild. Duskborn channel twilight energy with ease and walk freely among both Horde and Alliance towns in Family Guild."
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

-- Class lore descriptions (both CLASS_* for stock/WHE CharacterCreate.lua and CLASS_INFO_* for compatibility)
CLASS_RUNECASTER = "An arcane scholar and battle-warden of the Adventurers' Guild who etches glowing lantern-runes in midair for offense, protective wards, and restorative sigils."
CLASS_RUNECASTER_FEMALE = CLASS_RUNECASTER
CLASS_INFO_RUNECASTER = CLASS_RUNECASTER
CLASS_INFO_RUNECASTER_FEMALE = CLASS_RUNECASTER

CLASS_BARD = "An arcane minstrel and battlefield commander whose songs inspire allies to heroic feats, mend wounds, shatter enemy lines with sonic blasts, and lock foes in irresistible rhythms."
CLASS_BARD_FEMALE = CLASS_BARD
CLASS_INFO_BARD = CLASS_BARD
CLASS_INFO_BARD_FEMALE = CLASS_BARD

CLASS_MONK = "A disciplined martial artist who channels inner ki into blinding palm strikes, spinning kicks, iron-hard defense, and restorative mist."
CLASS_MONK_FEMALE = CLASS_MONK
CLASS_INFO_MONK = CLASS_MONK
CLASS_INFO_MONK_FEMALE = CLASS_MONK

CLASS_NECROMANCER = "A master of grave magic and dark arcana who raises undead servants, drains life force, and unleashes devastating necrotic plagues and curses."
CLASS_NECROMANCER_FEMALE = CLASS_NECROMANCER
CLASS_INFO_NECROMANCER = CLASS_NECROMANCER
CLASS_INFO_NECROMANCER_FEMALE = CLASS_NECROMANCER

CLASS_BARBARIAN = "A ferocious primal warrior fueled by battle rage, cleaving through enemy lines with unstoppable fury, titanic strikes, and rallying warcries."
CLASS_BARBARIAN_FEMALE = CLASS_BARBARIAN
CLASS_INFO_BARBARIAN = CLASS_BARBARIAN
CLASS_INFO_BARBARIAN_FEMALE = CLASS_BARBARIAN

-- Round race icon atlas coordinates (Interface\Glues\CharacterCreate\UI-CharacterCreate-RacesRound.blp)
if RACE_ICON_TCOORDS then
    -- 4 new retail WHE races (native portraits in UI-CharacterCreate-RacesRound.blp)
    RACE_ICON_TCOORDS["PANDAREN_MALE"]     = { 0.1875,  0.21875, 0.0,  0.25 }
    RACE_ICON_TCOORDS["PANDAREN_FEMALE"]   = { 0.1875,  0.21875, 0.5,  0.75 }
    RACE_ICON_TCOORDS["VULPERA_MALE"]      = { 0.3125,  0.34375, 0.25, 0.5  }
    RACE_ICON_TCOORDS["VULPERA_FEMALE"]    = { 0.3125,  0.34375, 0.75, 1.0  }
    RACE_ICON_TCOORDS["VOIDELF_MALE"]      = { 0.21875, 0.25,    0.0,  0.25 }
    RACE_ICON_TCOORDS["VOIDELF_FEMALE"]    = { 0.21875, 0.25,    0.5,  0.75 }
    RACE_ICON_TCOORDS["KULTIRAN_MALE"]     = { 0.28125, 0.3125,  0.0,  0.25 }
    RACE_ICON_TCOORDS["KULTIRAN_FEMALE"]   = { 0.28125, 0.3125,  0.5,  0.75 }

    -- Upgraded Goblin & Worgen (native portraits in UI-CharacterCreate-RacesRound.blp)
    RACE_ICON_TCOORDS["GOBLIN_MALE"]       = { 0.15625, 0.1875,  0.25, 0.5  }
    RACE_ICON_TCOORDS["GOBLIN_FEMALE"]     = { 0.15625, 0.1875,  0.75, 1.0  }
    RACE_ICON_TCOORDS["WORGEN_MALE"]       = { 0.15625, 0.1875,  0.0,  0.25 }
    RACE_ICON_TCOORDS["WORGEN_FEMALE"]     = { 0.15625, 0.1875,  0.5,  0.75 }

    -- Custom & Overlord/D&D races mapped to matching portraits in UI-CharacterCreate-RacesRound.blp
    RACE_ICON_TCOORDS["DUSKBORN_MALE"]     = { 0.5,     0.53125, 0.0,  0.25 } -- High Elf portrait
    RACE_ICON_TCOORDS["DUSKBORN_FEMALE"]   = { 0.5,     0.53125, 0.5,  0.75 }
    RACE_ICON_TCOORDS["LIZARDFOLK_MALE"]   = { 0.53125, 0.5625,  0.25, 0.5  } -- Naga portrait
    RACE_ICON_TCOORDS["LIZARDFOLK_FEMALE"] = { 0.53125, 0.5625,  0.75, 1.0  }
    RACE_ICON_TCOORDS["SKELETON_MALE"]     = { 0.03125, 0.0625,  0.25, 0.5  } -- Undead portrait
    RACE_ICON_TCOORDS["SKELETON_FEMALE"]   = { 0.03125, 0.0625,  0.75, 1.0  }
    RACE_ICON_TCOORDS["VRYKUL_MALE"]       = { 0.0,     0.03125, 0.0,  0.25 } -- Human portrait
    RACE_ICON_TCOORDS["VRYKUL_FEMALE"]     = { 0.0,     0.03125, 0.5,  0.75 }
    RACE_ICON_TCOORDS["TAUNKA_MALE"]       = { 0.25,    0.28125, 0.25, 0.5  } -- Highmountain Tauren portrait
    RACE_ICON_TCOORDS["TAUNKA_FEMALE"]     = { 0.25,    0.28125, 0.75, 1.0  }
    RACE_ICON_TCOORDS["BLOODBORN_MALE"]    = { 0.125,   0.15625, 0.25, 0.5  } -- Blood Elf portrait
    RACE_ICON_TCOORDS["BLOODBORN_FEMALE"]  = { 0.125,   0.15625, 0.75, 1.0  }
    RACE_ICON_TCOORDS["FIENDBORN_MALE"]    = { 0.25,    0.28125, 0.0,  0.25 } -- Lightforged Draenei portrait
    RACE_ICON_TCOORDS["FIENDBORN_FEMALE"]  = { 0.25,    0.28125, 0.5,  0.75 }
    RACE_ICON_TCOORDS["DARKELF_MALE"]      = { 0.21875, 0.25,    0.25, 0.5  } -- Nightborne portrait
    RACE_ICON_TCOORDS["DARKELF_FEMALE"]    = { 0.21875, 0.25,    0.75, 1.0  }
    RACE_ICON_TCOORDS["FROSTDWARF_MALE"]   = { 0.3125,  0.34375, 0.0,  0.25 } -- Dark Iron Dwarf portrait
    RACE_ICON_TCOORDS["FROSTDWARF_FEMALE"] = { 0.3125,  0.34375, 0.5,  0.75 }
    RACE_ICON_TCOORDS["MURLOC_MALE"]       = { 0.5625,  0.59375, 0.25, 0.5  } -- Murloc portrait
    RACE_ICON_TCOORDS["MURLOC_FEMALE"]     = { 0.5625,  0.59375, 0.75, 1.0  }
end

if CLASS_ICON_TCOORDS then
    CLASS_ICON_TCOORDS["RUNECASTER"]  = { 0.25,       0.49609375, 0.0,  0.25 }
    CLASS_ICON_TCOORDS["BARD"]        = { 0.25,       0.49609375, 0.25, 0.5  }
    CLASS_ICON_TCOORDS["MONK"]        = { 0.49609375, 0.7421875,  0.0,  0.25 }
    CLASS_ICON_TCOORDS["NECROMANCER"] = { 0.7421875,  0.98828125, 0.25, 0.5  }
    CLASS_ICON_TCOORDS["BARBARIAN"]   = { 0.0,        0.25,       0.0,  0.25 }
end

if MAX_RACES and MAX_RACES < 39 then
    MAX_RACES = 39
end

if MAX_CLASSES_PER_RACE and MAX_CLASSES_PER_RACE < 15 then
    MAX_CLASSES_PER_RACE = 15
end
