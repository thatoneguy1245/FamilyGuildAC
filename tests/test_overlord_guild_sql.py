#!/usr/bin/env python3
"""Static & structural validation for Overlord / Adventurers' Guild SQL files."""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql" / "overlord-guild"

EXPECTED_FILES = [
    "10_characters_overlord_guild.sql",
    "20_world_adventurers_guild_items_npcs.sql",
    "30_world_adventurer_ranks_and_bounties.sql",
    "40_world_private_guild_hall.sql",
    "90_rollback_world_overlord_guild.sql",
    "91_rollback_characters_overlord_guild.sql",
]

errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


# 1. All expected SQL files exist and have balanced quotes/parens/PREPARE-DEALLOCATE
for fname in EXPECTED_FILES:
    path = SQL_DIR / fname
    check(path.exists(), f"Missing SQL file: {fname}")
    if not path.exists():
        continue
    text = path.read_text(encoding="utf-8")
    check("SET NAMES utf8mb4;" in text, f"{fname}: missing SET NAMES utf8mb4;")
    code_lines = [l for l in text.splitlines() if not l.lstrip().startswith("--")]
    code = "\n".join(code_lines)
    check(len(re.findall(r"(?<!DEALLOCATE )PREPARE\s+\w+\s+FROM", code)) == code.count("DEALLOCATE PREPARE "),
          f"{fname}: unbalanced PREPARE / DEALLOCATE PREPARE")
    check(code.count("CREATE TEMPORARY TABLE") == code.count("DROP TEMPORARY TABLE"),
          f"{fname}: unbalanced CREATE / DROP TEMPORARY TABLE")
    check(not re.search(r"192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+", text),
          f"{fname}: contains private LAN IP")

# 2. Verify zero ID collisions with existing repo SQL outside sql/overlord-guild
new_entries = {901001, 901002, 901101, 901102, 901103, 901104,
               901201, 901202, 901203, 901204, 901205,
               901301, 901302, 901303, 901304, 901310, 901311, 901312, 901313}
for sql_file in (ROOT / "sql").rglob("*.sql"):
    if SQL_DIR in sql_file.parents:
        continue
    txt = sql_file.read_text(encoding="utf-8", errors="ignore")
    for eid in new_entries:
        check(str(eid) not in txt, f"ID collision: {eid} also appears in {sql_file.relative_to(ROOT)}")

# 3. Verify all 8 major city branches exist on Open Azeroth-safe maps (0, 1, 530, 571)
world_branches = (SQL_DIR / "20_world_adventurers_guild_items_npcs.sql").read_text(encoding="utf-8")
for city in ["Stormwind City", "Ironforge", "Darnassus", "Orgrimmar",
             "Thunder Bluff", "Undercity", "Shattrath City", "Dalaran"]:
    check(city in world_branches, f"Missing major city branch: {city}")

spawns = re.findall(r"\((90101\d{2}),\s*(90110[1-4]),\s*(\d+),", world_branches)
check(len(spawns) == 32, f"Expected 32 city branch NPC spawns (8 cities x 4 NPCs), found {len(spawns)}")
for guid, entry, map_id in spawns:
    check(int(map_id) in {0, 1, 530, 571}, f"Branch spawn {guid} uses unexpected map {map_id}")

# 4. Verify Private Family Guild Hall is strictly separate from public city branches
hall_sql = (SQL_DIR / "40_world_private_guild_hall.sql").read_text(encoding="utf-8")
hall_spawns = re.findall(r"\((901020[1-5]),\s*(90120[1-5]),\s*(\d+),", hall_sql)
check(len(hall_spawns) == 5, f"Expected 5 Private Guild Hall NPC spawns, found {len(hall_spawns)}")
check("9010251" in hall_sql and "9010252" in hall_sql, "Private Guild Hall missing Vault/Mailbox gameobjects")

# 5. Verify rollback SQL cleans up all new tables, items, NPCs, quests, spawns, and gameobjects
rb_world = (SQL_DIR / "90_rollback_world_overlord_guild.sql").read_text(encoding="utf-8")
for token in ["9010101", "9010210", "9010251", "9010252", "901101", "901201",
              "901301", "901313", "901001", "901002"]:
    check(token in rb_world, f"World rollback missing cleanup for {token}")

rb_chars = (SQL_DIR / "91_rollback_characters_overlord_guild.sql").read_text(encoding="utf-8")
for tbl in ["fg_character_archetype", "fg_adventurer_progress", "fg_guildhall_return"]:
    check(tbl in rb_chars, f"Characters rollback missing DROP TABLE for {tbl}")

if errors:
    for e in errors:
        print("FAIL:", e, file=sys.stderr)
    sys.exit(1)

print(f"test_overlord_guild_sql: OK ({len(EXPECTED_FILES)} SQL files, {len(spawns)} branch spawns, {len(hall_spawns)} sanctum spawns verified)")
