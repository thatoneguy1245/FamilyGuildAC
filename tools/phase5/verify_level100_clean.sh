#!/usr/bin/env bash
# Verifies the clean-exponential level-100 SQL (Option A, Option B, rollback) on a LOCAL MariaDB only.
# Never run against Tower. Uses its own database so other local checks are not disturbed.
# Usage: SOCK=/path/to/mysql.sock AC_SQL=/path/to/azerothcore/data/sql bash tools/phase5/verify_level100_clean.sh
set -u
SOCK=${SOCK:-/workspace/fg-work/p5-db/sock}
AC_SQL=${AC_SQL:-/workspace/acw/data/sql}
DB=fg_lvl100_audit_verify
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
L="$ROOT/sql/phase5/level100"
M() { mariadb -S "$SOCK" -uroot "$@"; }
Q() { mariadb -S "$SOCK" -uroot -N -B "$DB" -e "$1"; }
fail=0
ok()  { echo "PASS: $*"; }
bad() { echo "FAIL: $*"; fail=1; }
run() { if M "$DB" < "$1" 2>/tmp/lvl100verify.err; then ok "ran $(basename "$1")"; else bad "$(basename "$1"): $(cat /tmp/lvl100verify.err)"; fi; }

echo "== fresh local world DB $DB from $AC_SQL"
M -e "DROP DATABASE IF EXISTS $DB; CREATE DATABASE $DB;"
for f in "$AC_SQL"/base/db_world/*.sql; do M "$DB" < "$f" 2>/dev/null; done
for f in $(ls "$AC_SQL"/updates/db_world/*.sql | sort); do M "$DB" < "$f" 2>/dev/null; done
echo "stock rows: xp=$(Q 'SELECT COUNT(*) FROM player_xp_for_level') class_stats=$(Q 'SELECT COUNT(*) FROM player_class_stats')"
STOCK_XP=$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")
STOCK_CS=$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")
STOCK_CS_ROWS=$(Q 'SELECT COUNT(*) FROM player_class_stats')

dups() {
  [ "$(Q 'SELECT COUNT(*) FROM (SELECT Level FROM player_xp_for_level GROUP BY Level HAVING COUNT(*)>1) d')" = 0 ] && ok "$1: no duplicate xp keys" || bad "$1: duplicate xp keys"
  [ "$(Q 'SELECT COUNT(*) FROM (SELECT Class,Level FROM player_class_stats GROUP BY Class,Level HAVING COUNT(*)>1) d')" = 0 ] && ok "$1: no duplicate class_stats keys" || bad "$1: duplicate class_stats keys"
}
mono() {
  [ "$(Q 'SELECT COUNT(*) FROM player_xp_for_level a JOIN player_xp_for_level b ON b.Level=a.Level+1 WHERE b.Experience<=a.Experience')" = 0 ] && ok "$1: xp strictly rising every level" || bad "$1: xp not strictly rising"
  for col in BaseHP BaseMana Strength Agility Stamina Intellect Spirit; do
    n=$(Q "SELECT COUNT(*) FROM player_class_stats a JOIN player_class_stats b ON b.Class=a.Class AND b.Level=a.Level+1 WHERE b.$col<a.$col")
    d=$(Q "SELECT COUNT(*) FROM player_class_stats a JOIN player_class_stats b ON b.Class=a.Class AND b.Level=a.Level+1 WHERE b.$col<a.$col AND a.Level>=6")
    if [ "$1" = "Option A" ]; then
      # stock 1-80 kept: stock Mage/Warlock mana dips at levels 2-6 are stock behaviour
      [ "$d" = 0 ] && ok "$1: $col never drops between levels 6-100" || bad "$1: $col drops $d times"
    else
      [ "$n" = 0 ] && ok "$1: $col never drops between any levels" || bad "$1: $col drops $n times"
    fi
  done
}
counts() {
  [ "$(Q 'SELECT COUNT(*) FROM player_xp_for_level WHERE Level BETWEEN 1 AND 99')" = 99 ] && [ "$(Q 'SELECT COUNT(*) FROM player_xp_for_level')" = 99 ] && ok "$1: xp rows = 99 (levels 1-99)" || bad "$1: xp row count $(Q 'SELECT COUNT(*) FROM player_xp_for_level')"
  [ "$(Q 'SELECT COUNT(*) FROM player_class_stats WHERE Level BETWEEN 81 AND 100')" = 200 ] && ok "$1: class_stats rows 81-100 = 200 (10 classes x 20)" || bad "$1: class_stats 81-100 count"
  [ "$(Q 'SELECT COUNT(*) FROM player_class_stats WHERE Level > 100')" = 0 ] && ok "$1: no rows above level 100" || bad "$1: rows above 100"
}
rollback_check() {
  run "$L/90_level100_rollback.sql"
  [ "$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")" = "$STOCK_XP" ] && ok "$1 -> rollback restored stock xp" || bad "$1 rollback xp differs"
  [ "$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")" = "$STOCK_CS" ] && ok "$1 -> rollback restored stock class_stats" || bad "$1 rollback class_stats differs"
}

echo "== Option A"
run "$L/10_level100_option_a_81_100.sql"
A1="$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")"
run "$L/10_level100_option_a_81_100.sql"
A2="$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")"
[ "$A1" = "$A2" ] && ok "Option A: running twice gives the same result" || bad "Option A: second run changed data"
counts "Option A"; dups "Option A"; mono "Option A"
[ "$(Q 'SELECT COUNT(*) FROM player_class_stats')" = "$((STOCK_CS_ROWS + 200))" ] && ok "Option A: class_stats = stock rows + 200" || bad "Option A: class_stats row count"
[ "$(Q 'SELECT COUNT(*) FROM player_xp_for_level p JOIN fg_bak_level100_player_xp_for_level s USING (Level) WHERE p.Level<=79 AND p.Experience<>s.Experience')" = 0 ] && ok "Option A: xp 1-79 unchanged from stock" || bad "Option A: xp 1-79 changed"
[ "$(Q 'SELECT COUNT(*) FROM player_class_stats p JOIN fg_bak_level100_player_class_stats s USING (Class,Level) WHERE p.Level<=80 AND (p.BaseHP<>s.BaseHP OR p.BaseMana<>s.BaseMana OR p.Strength<>s.Strength OR p.Agility<>s.Agility OR p.Stamina<>s.Stamina OR p.Intellect<>s.Intellect OR p.Spirit<>s.Spirit)')" = 0 ] && ok "Option A: class_stats 1-80 unchanged from stock" || bad "Option A: class_stats 1-80 changed"
rollback_check "Option A"

echo "== New curve (Option B, default 10_level100_apply.sql): one steep curve for levels 1-100"
run "$L/10_level100_apply.sql"
B1="$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")"
run "$L/10_level100_apply.sql"
B2="$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")"
[ "$B1" = "$B2" ] && ok "Option B: running twice gives the same result" || bad "Option B: second run changed data"
counts "Option B"; dups "Option B"; mono "Option B"
[ "$(Q 'SELECT COUNT(*) FROM player_class_stats')" = "$((STOCK_CS_ROWS + 200))" ] && ok "Option B: class_stats = stock rows + 200 (same levels per class as stock, plus 81-100)" || bad "Option B: class_stats row count $(Q 'SELECT COUNT(*) FROM player_class_stats')"
[ "$(Q 'SELECT COUNT(*) FROM player_class_stats p JOIN fg_bak_level100_player_class_stats s USING (Class,Level) WHERE p.Level=1 AND (p.BaseHP<>s.BaseHP OR p.BaseMana<>s.BaseMana OR p.Strength<>s.Strength OR p.Agility<>s.Agility OR p.Stamina<>s.Stamina OR p.Intellect<>s.Intellect OR p.Spirit<>s.Spirit)')" = 0 ] && ok "New curve: level-1 stats exactly stock" || bad "New curve: level 1 stats changed"
# limits: stats must fit uint16 (server reads them with Get<uint16>(); bigger values become 0), HP/mana/XP uint32
[ "$(Q 'SELECT GREATEST(MAX(Strength),MAX(Agility),MAX(Stamina),MAX(Intellect),MAX(Spirit)) FROM player_class_stats')" -le 65535 ] && ok "New curve: every primary stat <= 65,535 (uint16 server read limit); max $(Q 'SELECT GREATEST(MAX(Strength),MAX(Agility),MAX(Stamina),MAX(Intellect),MAX(Spirit)) FROM player_class_stats')" || bad "New curve: a primary stat exceeds 65,535"
[ "$(Q 'SELECT GREATEST(MAX(BaseHP),MAX(BaseMana)) FROM player_class_stats')" -le 4294967295 ] && ok "New curve: base health/mana fit uint32; max $(Q 'SELECT GREATEST(MAX(BaseHP),MAX(BaseMana)) FROM player_class_stats')" || bad "health/mana overflow"
[ "$(Q 'SELECT MAX(Experience) FROM player_xp_for_level')" -le 4294967295 ] && ok "New curve: XP fits uint32; max $(Q 'SELECT MAX(Experience) FROM player_xp_for_level')" || bad "xp overflow"
[ "$(Q 'SELECT COUNT(*) FROM player_class_stats WHERE BaseHP=0 OR (BaseMana=0 AND Class NOT IN (1,4,6)) OR Strength=0 OR Agility=0 OR Stamina=0 OR Intellect=0 OR Spirit=0')" = 0 ] && ok "New curve: no zero health/mana/stats (except mana for Warrior, Rogue, Death Knight)" || bad "New curve: zero values"
# constant growth: compare each value with the exact formula, allowing whole-number rounding
for spec in "BaseHP 1.15" "BaseMana 1.12" "Strength 1.08" "Agility 1.08" "Stamina 1.08" "Intellect 1.08" "Spirit 1.08"; do
  set -- $spec
  n=$(Q "SELECT COUNT(*) FROM player_class_stats t JOIN player_class_stats a ON a.Class = IF(t.Class=6,1,t.Class) AND a.Level=1 WHERE t.$1 > 0 AND ABS(t.$1 - a.$1 * POW($2, t.Level-1)) > 0.5 + 0.000001 * t.$1")
  [ "$n" = 0 ] && ok "New curve: $1 follows x$2 per level exactly (within rounding) for every class and level" || bad "New curve: $1 off the x$2 curve in $n rows"
done
n=$(Q "SELECT COUNT(*) FROM player_xp_for_level WHERE ABS(Experience - 400 * POW(1.09, Level-1)) > 0.5 + 0.000001*Experience")
[ "$n" = 0 ] && ok "New curve: XP follows x1.09 per level exactly (within rounding), levels 1-99" || bad "XP off curve in $n rows"
# 5- and 10-level gaps
Q "SELECT CONCAT('gap check warrior: L80/L75 HP x', ROUND(a.BaseHP/b.BaseHP,2), ' Str x', ROUND(a.Strength/b.Strength,2), '; L80/L70 HP x', ROUND(a.BaseHP/c.BaseHP,2), ' Str x', ROUND(a.Strength/c.Strength,2)) FROM player_class_stats a JOIN player_class_stats b ON b.Class=1 AND b.Level=75 JOIN player_class_stats c ON c.Class=1 AND c.Level=70 WHERE a.Class=1 AND a.Level=80"
[ "$(Q 'SELECT Experience FROM player_xp_for_level WHERE Level=1')" = 400 ] && ok "Option B: level-1 XP = 400 (stock)" || bad "Option B: level 1 xp"
rollback_check "Option B"

echo "== switching: old PR #11 proposal -> Option A -> new curve -> Option A -> rollback"
if [ -f /tmp/lvl100_old_apply.sql ]; then
  run /tmp/lvl100_old_apply.sql
else
  echo "(old proposal SQL not supplied; skipping old-proposal step)"
fi
run "$L/10_level100_option_a_81_100.sql"
counts "Old -> Option A"; dups "Old -> Option A"
[ "$(Q 'SELECT COUNT(*) FROM player_class_stats')" = "$((STOCK_CS_ROWS + 200))" ] && ok "Old -> Option A: no leftover rows" || bad "Old -> Option A row count"
run "$L/10_level100_apply.sql"
B3="$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")"
[ "$B3" = "$B1" ] && ok "Option A -> Option B gives the same Option B result" || bad "Option A -> Option B differs"
run "$L/10_level100_option_a_81_100.sql"
A3="$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")"
[ "$A3" = "$A1" ] && ok "Option B -> Option A gives the same Option A result" || bad "Option B -> Option A differs"
counts "Option B -> Option A"; dups "Option B -> Option A"
rollback_check "Switching"

echo "== upgrade in place: old PR #11 curve (as on Tower) -> new curve via 10_level100_apply.sql"
run /tmp/lvl100_old_apply.sql
run "$L/10_level100_apply.sql"
U="$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM player_xp_for_level")$(Q "SELECT MD5(GROUP_CONCAT(Class,':',Level,':',BaseHP,':',BaseMana,':',Strength,':',Agility,':',Stamina,':',Intellect,':',Spirit ORDER BY Class,Level)) FROM player_class_stats")"
[ "$U" = "$B1" ] && ok "Old PR #11 curve -> new curve gives exactly the new curve" || bad "upgrade from old PR #11 curve differs"
counts "Upgrade"; dups "Upgrade"; mono "Option B"
[ "$(Q 'SELECT COUNT(*) FROM player_class_stats')" = "$((STOCK_CS_ROWS + 200))" ] && ok "Upgrade: no leftover rows" || bad "Upgrade: leftover rows"
[ "$(Q "SELECT MD5(GROUP_CONCAT(Level,':',Experience ORDER BY Level)) FROM fg_bak_level100_player_xp_for_level")" = "$STOCK_XP" ] && ok "Upgrade: backup still holds stock XP" || bad "backup xp not stock"
rollback_check "Upgrade"

M -e "DROP DATABASE IF EXISTS $DB;"
[ $fail = 0 ] && echo "ALL CHECKS PASSED" || echo "SOME CHECKS FAILED"
exit $fail
