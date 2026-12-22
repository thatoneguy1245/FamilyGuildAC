#!/usr/bin/env bash
# Verifies the Phase 5 SQL on a LOCAL MariaDB only (never Tower).
# Usage: SOCK=/path/to/mysql.sock AC_SQL=/path/to/azerothcore/data/sql bash tools/phase5/verify_phase5.sh
set -u
SOCK=${SOCK:-/workspace/fg-work/p5-db/sock}
AC_SQL=${AC_SQL:-/workspace/acw/data/sql}
DB=fg_phase5_verify
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
M() { mariadb -S "$SOCK" -uroot "$@"; }
Q() { mariadb -S "$SOCK" -uroot -N -B "$DB" -e "$1"; }
fail=0
ok()  { echo "PASS: $*"; }
bad() { echo "FAIL: $*"; fail=1; }
run() { if M "$DB" < "$1" 2>/tmp/p5verify.err; then ok "ran $(basename "$1")"; else bad "$(basename "$1"): $(cat /tmp/p5verify.err)"; fi; }

echo "== fresh local world DB $DB from $AC_SQL"
M -e "DROP DATABASE IF EXISTS $DB; CREATE DATABASE $DB;"
for f in "$AC_SQL"/base/db_world/*.sql; do M "$DB" < "$f" 2>/dev/null; done
for f in $(ls "$AC_SQL"/updates/db_world/*.sql | sort); do M "$DB" < "$f" 2>/dev/null; done
echo "stock rows: xp=$(Q 'SELECT COUNT(*) FROM player_xp_for_level') class_stats=$(Q 'SELECT COUNT(*) FROM player_class_stats')"
STOCK_XP=$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")
STOCK_CS=$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")

for f in 05_quest_900004 10_adventurers_guild_npcs_iron_quest 20_plate_gear; do run "$ROOT/sql/custom/$f.sql"; done

echo "== level 100 (clean exponential; full checks in tools/phase5/verify_level100_clean.sh)"
run "$ROOT/sql/phase5/level100/10_level100_option_a_81_100.sql"
run "$ROOT/sql/phase5/level100/10_level100_option_a_81_100.sql"   # twice: must stay the same
[ "$(Q 'SELECT COUNT(*) FROM player_xp_for_level')" = 99 ] && ok "xp rows = 99 (levels 1-99)" || bad "xp row count"
[ "$(Q 'SELECT COUNT(*) FROM player_class_stats WHERE Level BETWEEN 81 AND 100')" = 200 ] && ok "class_stats rows 81-100 = 200 (10 classes x 20)" || bad "class_stats 81-100 count"
[ "$(Q 'SELECT COUNT(*) FROM (SELECT Level FROM player_xp_for_level GROUP BY Level HAVING COUNT(*)>1) d')" = 0 ] && ok "no duplicate xp keys" || bad "duplicate xp keys"
[ "$(Q 'SELECT COUNT(*) FROM (SELECT Class,Level FROM player_class_stats GROUP BY Class,Level HAVING COUNT(*)>1) d')" = 0 ] && ok "no duplicate class_stats keys" || bad "duplicate class_stats keys"
[ "$(Q 'SELECT COUNT(*) FROM player_xp_for_level a JOIN player_xp_for_level b ON b.Level=a.Level+1 WHERE b.Experience<=a.Experience')" = 0 ] && ok "xp strictly rising 1-99" || bad "xp not strictly rising"
[ "$(Q 'SELECT COUNT(*) FROM player_xp_for_level p JOIN fg_bak_level100_player_xp_for_level s USING (Level) WHERE p.Level<=79 AND p.Experience<>s.Experience')" = 0 ] && ok "Option A: xp 1-79 unchanged from stock" || bad "xp 1-79 changed"
[ "$(Q 'SELECT COUNT(*) FROM player_class_stats p JOIN fg_bak_level100_player_class_stats s USING (Class,Level) WHERE p.Level<=80 AND (p.BaseHP<>s.BaseHP OR p.BaseMana<>s.BaseMana OR p.Strength<>s.Strength OR p.Agility<>s.Agility OR p.Stamina<>s.Stamina OR p.Intellect<>s.Intellect OR p.Spirit<>s.Spirit)')" = 0 ] && ok "Option A: class_stats 1-80 unchanged from stock" || bad "class_stats 1-80 changed"
for col in BaseHP BaseMana Strength Agility Stamina Intellect Spirit; do
  n=$(Q "SELECT COUNT(*) FROM player_class_stats a JOIN player_class_stats b ON b.Class=a.Class AND b.Level=a.Level+1 WHERE b.$col<a.$col AND a.Level>=6")
  [ "$n" = 0 ] && ok "$col never drops between levels 6-100 (stock Mage/Warlock mana dips at levels 2-6 are left as they are)" || bad "$col drops $n times"
done
# constant growth: every Option A XP step from 80 to 99 is +4.0% (within 0.05 points)
j=$(Q "SELECT COUNT(*) FROM player_xp_for_level a JOIN player_xp_for_level b ON b.Level=a.Level+1 WHERE a.Level>=79 AND ABS(b.Experience/a.Experience - 1.04) > 0.0005")
[ "$j" = 0 ] && ok "Option A: xp grows by +4.0% every level from 80 to 99" || bad "xp growth off +4.0% at $j steps"
run "$ROOT/sql/phase5/level100/12_level100_option_b_full_1_100.sql"
[ "$(Q 'SELECT COUNT(*) FROM player_xp_for_level a JOIN player_xp_for_level b ON b.Level=a.Level+1 WHERE b.Experience<=a.Experience')" = 0 ] && ok "Option B: xp strictly rising" || bad "Option B xp not rising"
j=$(Q "SELECT COUNT(*) FROM player_xp_for_level a JOIN player_xp_for_level b ON b.Level=a.Level+1 WHERE ABS(b.Experience/a.Experience - 1.09) > 0.002")
[ "$j" = 0 ] && ok "Option B: xp grows by +9.0% every level from 1 to 99" || bad "Option B xp growth off +9.0% at $j steps"
run "$ROOT/sql/phase5/level100/90_level100_rollback.sql"
[ "$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")" = "$STOCK_XP" ] && ok "rollback restored stock xp" || bad "rollback xp differs"
[ "$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")" = "$STOCK_CS" ] && ok "rollback restored stock class_stats" || bad "rollback class_stats differs"

echo "== magic tiers"
run "$ROOT/sql/phase5/magic-tiers/10_magic_tiers.sql"
run "$ROOT/sql/phase5/magic-tiers/10_magic_tiers.sql"
[ "$(Q 'SELECT COUNT(*) FROM fg_magic_tier')" = 11 ] && ok "11 tier rows" || bad "tier rows"
[ "$(Q 'SELECT COUNT(*) FROM creature WHERE guid=9000014')" = 1 ] && ok "Archivist spawned once" || bad "Archivist spawn"
[ "$(Q 'SELECT COUNT(*) FROM fg_magic_tier_spell WHERE SpellID IN (90002,90003) AND Tier=3')" = 2 ] && ok "Fireball 90002/90003 listed as Tier 3" || bad "fireball tier"
run "$ROOT/sql/phase5/magic-tiers/90_magic_tiers_undo.sql"
[ "$(Q 'SELECT COUNT(*) FROM creature_template WHERE entry=900014')" = 0 ] && ok "magic tiers undo clean" || bad "magic tiers undo"

echo "== adventurers guild content"
run "$ROOT/sql/phase5/adventurers-guild/10_adventurers_guild_quests_silver_gold.sql"
run "$ROOT/sql/phase5/adventurers-guild/20_adventurers_guild_gear_silver_to_adamantite.sql"
run "$ROOT/sql/phase5/adventurers-guild/10_adventurers_guild_quests_silver_gold.sql"
run "$ROOT/sql/phase5/adventurers-guild/20_adventurers_guild_gear_silver_to_adamantite.sql"
[ "$(Q 'SELECT COUNT(*) FROM quest_template WHERE ID IN (900005,900102,900103,900104,900105)')" = 5 ] && ok "5 new quests" || bad "quest count"
[ "$(Q 'SELECT COUNT(*) FROM creature WHERE guid BETWEEN 9000051 AND 9000074')" = 24 ] && ok "24 critter spawns" || bad "critter spawns"
[ "$(Q 'SELECT COUNT(*) FROM item_template WHERE entry BETWEEN 900201 AND 900354')" = 112 ] && ok "112 Adventurers' Guild items (26 old + 86 new)" || bad "item count $(Q 'SELECT COUNT(*) FROM item_template WHERE entry BETWEEN 900201 AND 900354')"
[ "$(Q 'SELECT COUNT(*) FROM npc_vendor WHERE entry=900012')" = 112 ] && ok "Bryn Ledger sells 112 items" || bad "vendor count $(Q 'SELECT COUNT(*) FROM npc_vendor WHERE entry=900012')"
[ "$(Q 'SELECT COUNT(*) FROM item_template WHERE entry BETWEEN 900201 AND 900354 AND displayid=0')" = 0 ] && ok "every item has a model" || bad "item without model"
[ "$(Q 'SELECT COUNT(*) FROM quest_template q JOIN quest_template_addon a ON a.ID=q.ID JOIN quest_template p ON p.ID=a.PrevQuestID WHERE q.ID IN (900005,900102,900103,900104,900105)')" = 5 ] && ok "every new quest's previous quest exists" || bad "quest chain broken"
run "$ROOT/sql/phase5/adventurers-guild/90_adventurers_guild_content_undo.sql"
[ "$(Q 'SELECT COUNT(*) FROM item_template WHERE entry BETWEEN 900201 AND 900354')" = 26 ] && ok "undo left the 26 Copper/Iron items" || bad "undo items"
[ "$(Q 'SELECT COUNT(*) FROM quest_template WHERE ID IN (900004,900101)')" = 2 ] && ok "undo left quests 900004 and 900101" || bad "undo quests"

echo "== lua syntax"
for f in "$ROOT"/scripts/lua/familyguild/*.lua; do lua5.1 -e "assert(loadfile('$f'))" && ok "lua syntax $(basename "$f")" || bad "lua syntax $(basename "$f")"; done

[ $fail = 0 ] && echo "ALL CHECKS PASSED" || echo "SOME CHECKS FAILED"
exit $fail
