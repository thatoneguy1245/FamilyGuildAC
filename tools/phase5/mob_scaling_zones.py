# Level 81-100 endgame leveling areas: custom Overlord-themed mob packs.
# Every spawn position is an EXISTING stock creature spawn on map 571 (Northrend) from
# AzerothCore 2a2211cd8 (creature table), moved SOURCE_OFFSET yards, so the ground height is known-good.
# Format: (x, y, z, source stock creature guid, source stock creature name)

ENTRY_MIN, ENTRY_MAX = 900200, 900299
GUID_BASE = 9000200          # custom spawn guids 9000201.. ; Adventurers' Guild uses 9000051-9000074
SOURCE_OFFSET = 3.0
FACTION_MONSTER = 14        # stock "Monster": hostile to players (FactionGroup 8, EnemyGroup 1 = players)

BANDS = [
    {
        "band": "81-85", "zone": "Crystalsong Forest", "spot": "western forest (Unbound / Shandaral grove), south-west of Dalaran",
        "tele": ".go xyz 5259.5 -374.8 172.0 571",
        "center": (5259.52, -374.786, 172.029),
        "levels": (81, 85),
        "mobs": [
            # entry, name, subname, minlevel, maxlevel, rank, unit_class, type, family, model, source_template
            (900200, "Nazarick Forest Watcher", "Overlord Vanguard", 81, 82, 0, 1, 6, 0, 11078, 33499),
            (900201, "Nazarick Spirit Wisp", "Overlord Vanguard", 82, 83, 0, 2, 6, 0, 27518, 31231),
            (900202, "Nazarick Corrupted Ent", "Overlord Vanguard", 83, 85, 0, 2, 4, 0, 10621, 30862),
            (900203, "Verdant Warden of the Grove", "Rare", 85, 85, 4, 2, 4, 0, 9590, 31041),
            (900204, "Shizu, Keeper of the Grove", "Overlord Elite", 85, 85, 1, 2, 4, 0, 27478, 30861),
        ],
        "spawns": {
            900200: [(5247.81, -327.14, 168.169, 0, "Unbound Ent"), (5284.45, -377.736, 176.575, 0, "Unbound Ent"),
                     (5229.61, -416.316, 165.132, 0, "Unbound Ent"), (5320.96, -420.611, 182.176, 0, "Unbound Ent"),
                     (5278.82, -487.114, 166.611, 0, "Unbound Ent"), (5241.87, -475.024, 165.261, 0, "Unbound Ent"),
                     (5268.05, -256.435, 165.874, 0, "Unbound Ent")],
            900201: [(5317.08, -461.892, 174.919, 0, "Unbound Dryad"), (5271.69, -359.306, 172.573, 0, "Unbound Dryad"),
                     (5286.58, -536.454, 165.444, 0, "Unbound Dryad"), (5185.86, -536.16, 160.191, 0, "Unbound Dryad"),
                     (5194.54, -550.817, 158.191, 0, "Unbound Dryad"), (5316.98, -590.268, 165.481, 0, "Shandaral Druid Spirit"),
                     (5304.41, -567.677, 166.739, 0, "Shandaral Druid Spirit")],
            900202: [(5139.53, -382.407, 180.959, 0, "Dispirited Ent"), (5141.84, -501.27, 175.892, 0, "Dispirited Ent"),
                     (5202.59, -508.765, 160.694, 0, "Unbound Ent"), (5208.83, -623.843, 159.871, 0, "Unbound Ent"),
                     (5255.15, -618.642, 163.685, 0, "Shandaral Hunter Spirit"), (5276.23, -590.122, 165.202, 0, "Shandaral Warrior Spirit"),
                     (5321.08, -553.354, 166.739, 0, "Shandaral Warrior Spirit")],
            900203: [(5222.57, -648.011, 160.732, 0, "Shandaral Hunter Spirit"), (5280.3, -584.651, 165.458, 0, "Shandaral Warrior Spirit")],
            900204: [(5259.52, -374.786, 172.029, 0, "Unbound Ancient")],
        },
    },
    {
        "band": "86-90", "zone": "The Storm Peaks", "spot": "Ice Steppe, open snowfield south of the Storm Peaks teleport",
        "tele": ".go xyz 7500.0 -1260.0 913.6 571",
        "center": (7497.72, -1262.36, 913.603),
        "levels": (86, 90),
        "mobs": [
            (900210, "Nazarick Steppe Revenant", "Overlord Vanguard", 86, 87, 0, 2, 4, 0, 26177, 29844),
            (900211, "Nazarick Iron Footman", "Overlord Vanguard", 87, 88, 0, 1, 7, 0, 25952, 30136),
            (900212, "Nazarick Jormungar Brood", "Overlord Vanguard", 88, 90, 0, 1, 1, 42, 26262, 30422),
            (900213, "Frost-Eye of the Steppe", "Rare", 90, 90, 4, 1, 7, 0, 26065, 29978),
            (900214, "Cocytus, the Frozen Warlord", "Overlord Elite", 90, 90, 1, 1, 7, 0, 24531, 29351),
        ],
        "spawns": {
            900210: [(7501.84, -1251.94, 912.735, 0, "Ice Steppe Rhino"), (7497.72, -1262.36, 913.603, 0, "Ice Steppe Rhino"),
                     (7493.37, -1274.46, 914.55, 0, "Ice Steppe Rhino"), (7500.48, -1281.5, 916.008, 0, "Ice Steppe Rhino"),
                     (7498.02, -1249.23, 911.602, 0, "Ice Steppe Rhino"), (7507.18, -1251.42, 913.801, 0, "Ice Steppe Bull"),
                     (7443.39, -1212.04, 905.957, 0, "Ice Steppe Rhino")],
            900211: [(7461.93, -1231.52, 906.682, 0, "Ice Steppe Rhino"), (7459.41, -1221.86, 907.54, 0, "Ice Steppe Rhino"),
                     (7468.7, -1224.54, 907.272, 0, "Ice Steppe Rhino"), (7345.86, -1209.14, 910.672, 0, "Ice Steppe Rhino"),
                     (7376.0, -1355.97, 909.919, 0, "Ice Steppe Bull"), (7336.48, -1382.21, 910.198, 0, "Ice Steppe Rhino"),
                     (7401.88, -1459.71, 930.649, 0, "Ice Steppe Rhino")],
            900212: [(7351.42, -913.757, 910.865, 0, "Ice Steppe Rhino"), (7451.6, -847.706, 915.94, 0, "Ice Steppe Rhino"),
                     (7532.36, -859.236, 912.418, 0, "Ice Steppe Rhino"), (7408.7, -904.734, 907.923, 0, "Ice Steppe Bull"),
                     (7598.8, -901.286, 909.104, 0, "Ice Steppe Rhino"), (7586.42, -871.851, 912.354, 0, "Ice Steppe Rhino"),
                     (7612.21, -908.602, 909.373, 0, "Ice Steppe Bull")],
            900213: [(7380.06, -1474.66, 927.075, 0, "Ice Steppe Rhino"), (7387.32, -1469.7, 928.386, 0, "Ice Steppe Rhino")],
            900214: [(7415.38, -1216.04, 904.576, 0, "Stormpeak Wyrm")],
        },
    },
    {
        "band": "91-95", "zone": "Icecrown", "spot": "western Icecrown bone fields (Skeletal Archmage grounds), west of the Argent Vanguard",
        "tele": ".go xyz 6425.1 2245.4 477.5 571",
        "center": (6425.07, 2245.44, 477.49),
        "levels": (91, 95),
        "mobs": [
            (900220, "Nazarick Bone Legionnaire", "Overlord Vanguard", 91, 92, 0, 1, 6, 0, 414, 31812),
            (900221, "Nazarick Frostskull Magus", "Overlord Vanguard", 92, 93, 0, 2, 6, 0, 27538, 31813),
            (900222, "Nazarick Ravaged Ghoul", "Overlord Vanguard", 93, 95, 0, 1, 6, 0, 24993, 32502),
            (900223, "Bonelord of the Pale Court", "Rare", 95, 95, 4, 1, 6, 0, 27702, 31754),
            (900224, "Iguva, Death Knight of Nazarick", "Overlord Elite", 95, 95, 1, 1, 6, 0, 27984, 32467),
        ],
        "spawns": {
            900220: [(6488.8, 2247.07, 480.988, 0, "Skeletal Archmage"), (6374.35, 2190.31, 488.038, 0, "Skeletal Archmage"),
                     (6469.74, 2264.5, 475.368, 0, "Skeletal Archmage"), (6404.52, 2182.22, 489.602, 0, "Skeletal Archmage"),
                     (6383.27, 2091.39, 505.023, 0, "Skeletal Archmage"), (6425.07, 2245.44, 477.49, 0, "Skeletal Archmage"),
                     (6454.73, 2216.16, 482.528, 0, "Skeletal Archmage")],
            900221: [(6449.39, 2281.31, 472.344, 0, "Skeletal Archmage"), (6394.55, 2261.62, 479.886, 0, "Skeletal Archmage"),
                     (6477.6, 2318.42, 466.861, 0, "Skeletal Archmage"), (6416.73, 2408.94, 470.558, 0, "Glacial Bonelord"),
                     (6349.6, 2502.88, 488.544, 120991, "Glacial Bonelord"), (6419.21, 2318.54, 471.547, 0, "Cockroach (ground spot)"),
                     (6479.43, 2160.98, 501.391, 0, "Cockroach (ground spot)")],
            900222: [(6292.03, 2082.72, 500.973, 120915, "Necrotic Webspinner"), (6382.29, 2457.29, 479.258, 120993, "Glacial Bonelord"),
                     (6321.66, 2471.35, 493.634, 120994, "Glacial Bonelord"), (6233.89, 2429.29, 495.793, 120995, "Glacial Bonelord"),
                     (6242.46, 2471.94, 496.875, 125070, "Cultist Acolyte"), (6284.77, 2489.81, 496.29, 125071, "Cultist Acolyte"),
                     (6374.1, 2381.16, 472.416, 124965, "The Lich King Presence")],
            900223: [(6364.04, 2328.19, 473.12, 1977344, "Matthias Lehner"), (6238.16, 2376.92, 491.687, 123331, "Cockroach")],
            900224: [(6387.32, 2203.81, 486.526, 121297, "Thexal Deathchill")],
        },
    },
    {
        "band": "96-100", "zone": "Sholazar Basin", "spot": "Sapphire Hive fields in the north-west basin",
        "tele": ".go xyz 4897.6 4969.0 -85.2 571",
        "center": (4897.63, 4969.0, -85.2378),
        "levels": (96, 100),
        "mobs": [
            (900230, "Nazarick Sapphire Hive Wasp", "Overlord Vanguard", 96, 97, 0, 1, 1, 44, 25860, 28086),
            (900231, "Nazarick Hive Drone", "Overlord Vanguard", 97, 98, 0, 1, 1, 44, 29113, 28085),
            (900232, "Nazarick Emperor Cobra", "Overlord Vanguard", 98, 100, 0, 1, 1, 35, 25156, 28011),
            (900233, "Hive Queen of the Sapphire Depths", "Rare", 100, 100, 4, 1, 1, 44, 25860, 28086),
            (900234, "Ainz Ooal Gown's Deathguard", "Overlord Elite", 100, 100, 1, 1, 1, 6, 15145, 28002),
        ],
        "spawns": {
            900230: [(4874.2, 4929.75, -94.199, 0, "Sapphire Hive Drone"), (4876.22, 4938.47, -96.3505, 0, "Sapphire Hive Drone"),
                     (4878.84, 4937.41, -97.3505, 0, "Sapphire Hive Drone"), (4994.25, 4926.26, -103.721, 0, "Sapphire Hive Drone"),
                     (4992.31, 4926.73, -103.096, 0, "Sapphire Hive Drone"), (4993.07, 4923.89, -102.846, 0, "Sapphire Hive Drone"),
                     (4992.64, 4948.6, -105.953, 0, "Sapphire Hive Wasp")],
            900231: [(4957.13, 4829.06, -93.8149, 0, "Sapphire Hive Wasp"), (4897.63, 4969.0, -85.2378, 0, "Sapphire Hive Wasp"),
                     (4875.47, 4894.73, -86.5262, 0, "Sapphire Hive Wasp"), (4924.13, 5024.51, -100.854, 0, "Sapphire Hive Wasp"),
                     (4945.84, 4895.91, -95.8757, 0, "Sapphire Hive Wasp"), (4771.43, 4815.17, -65.5365, 0, "Sapphire Hive Wasp"),
                     (4794.29, 4919.98, -72.9926, 0, "Longneck Grazer")],
            900232: [(4868.62, 5069.2, -89.0465, 0, "Longneck Grazer"), (4791.11, 4993.03, -65.3844, 0, "Longneck Grazer"),
                     (4828.89, 4959.28, -79.4997, 0, "Longneck Grazer"), (4758.84, 4874.12, -68.4333, 0, "Longneck Grazer"),
                     (4987.56, 4869.29, -101.207, 0, "Hardknuckle Forager"), (4994.23, 4911.15, -102.971, 0, "Hardknuckle Forager"),
                     (4985.29, 4826.74, -101.802, 0, "Hardknuckle Forager")],
            900233: [(4776.65, 5103.14, -63.3322, 0, "Longneck Grazer"), (4766.3, 5046.18, -60.9187, 0, "Longneck Grazer")],
            900234: [(4770.87, 5252.42, -66.3963, 0, "Longneck Grazer")],
        },
    },
]

# rank -> (HealthModifier, DamageModifier, ExperienceModifier)
RANK_MODS = {0: (1.0, 1.0, 1.0), 4: (2.0, 1.2, 1.0), 1: (4.0, 1.5, 1.0)}
