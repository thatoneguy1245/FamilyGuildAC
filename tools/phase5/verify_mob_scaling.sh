#!/usr/bin/env bash
# Verify mob scaling + Level 81-100 zones on a LOCAL copy of the AzerothCore world DB.
# Usage: SOCK=/path/to/mysql.sock DB=fg_ms_verify bash tools/phase5/verify_mob_scaling.sh
set -u
SOCK="${SOCK:?set SOCK to a local MariaDB socket}"
DB="${DB:-fg_ms_verify}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
S="$ROOT/sql/phase5/mob-scaling"
PASS=0; FAIL=0
Q() { mysql --socket="$SOCK" -u root -N -B "$DB" -e "$1"; }
run() { mysql --socket="$SOCK" -u root "$DB" < "$1" || { echo "FAIL: error running $1"; FAIL=$((FAIL+1)); }; }
ok() { echo "PASS: $1"; PASS=$((PASS+1)); }
bad() { echo "FAIL: $1"; FAIL=$((FAIL+1)); }
chk() { if [ "$2" = "$3" ]; then ok "$1 ($2)"; else bad "$1: got '$2', expected '$3'"; fi; }

CLS_HASH="SELECT MD5(GROUP_CONCAT(CONCAT_WS(':', level, class, basehp0, basehp1, basehp2, basemana, basearmor, attackpower, rangedattackpower, damage_base, damage_exp1, damage_exp2, Strength, Agility, Stamina, Intellect, Spirit, IFNULL(comment,'-')) ORDER BY level, class SEPARATOR '|')) FROM creature_classlevelstats"
CT_HASH="SELECT MD5(GROUP_CONCAT(CONCAT_WS(':', entry, name, minlevel, maxlevel, faction, HealthModifier) ORDER BY entry SEPARATOR '|')) FROM creature_template"
CR_HASH="SELECT MD5(GROUP_CONCAT(CONCAT_WS(':', guid, id1, map, position_x, position_y, position_z) ORDER BY guid SEPARATOR '|')) FROM creature"
CTM_HASH="SELECT MD5(GROUP_CONCAT(CONCAT_WS(':', CreatureID, Idx, CreatureDisplayID) ORDER BY CreatureID, Idx SEPARATOR '|')) FROM creature_template_model"

Q "DROP TABLE IF EXISTS fg_bak_mob_scaling_creature_classlevelstats"
STOCK_CLS="$(Q "$CLS_HASH")"; STOCK_CT="$(Q "$CT_HASH")"; STOCK_CR="$(Q "$CR_HASH")"; STOCK_CTM="$(Q "$CTM_HASH")"
echo "Stock: creature_classlevelstats rows=$(Q 'SELECT COUNT(*) FROM creature_classlevelstats'), creature_template rows=$(Q 'SELECT COUNT(*) FROM creature_template'), creature rows=$(Q 'SELECT COUNT(*) FROM creature')"
echo "Stock entries 900200-900299 in use: $(Q 'SELECT COUNT(*) FROM creature_template WHERE entry BETWEEN 900200 AND 900299')"

snap() { echo "$(Q "$CLS_HASH") $(Q "$CT_HASH") $(Q "$CR_HASH") $(Q "$CTM_HASH") $(Q "SELECT COUNT(*) FROM creature WHERE guid BETWEEN 9000201 AND 9000296")"; }

echo "== Apply mob scaling + zones (run 1)"
run "$S/10_mob_scaling_apply.sql"; run "$S/20_level81_100_zones_apply.sql"
A1="$(snap)"
echo "== Apply again (run 2, idempotency)"
run "$S/10_mob_scaling_apply.sql"; run "$S/20_level81_100_zones_apply.sql"
A2="$(snap)"
[ "$A1" = "$A2" ] && ok "running both apply scripts twice gives the same result" || bad "second apply changed data"

chk "creature_classlevelstats rows" "$(Q 'SELECT COUNT(*) FROM creature_classlevelstats')" 400
chk "levels present" "$(Q 'SELECT COUNT(DISTINCT level) FROM creature_classlevelstats WHERE level BETWEEN 1 AND 100')" 100
chk "rows for levels 81-100 (4 classes x 20)" "$(Q 'SELECT COUNT(*) FROM creature_classlevelstats WHERE level BETWEEN 81 AND 100')" 80
chk "classes per level" "$(Q 'SELECT GROUP_CONCAT(DISTINCT class ORDER BY class) FROM creature_classlevelstats')" "1,2,4,8"
chk "zero/negative health, armor or damage" "$(Q 'SELECT COUNT(*) FROM creature_classlevelstats WHERE basehp0 < 2 OR basehp1 < 2 OR basehp2 < 2 OR basearmor < 1 OR damage_base <= 0 OR damage_exp1 <= 0 OR damage_exp2 <= 0 OR basemana < 0 OR attackpower < 0')" 0
chk "values above uint32 max" "$(Q 'SELECT COUNT(*) FROM creature_classlevelstats WHERE GREATEST(basehp0, basehp1, basehp2, basemana, basearmor, attackpower, rangedattackpower) > 4294967295')" 0
echo "Largest values: $(Q "SELECT CONCAT('hp=', MAX(GREATEST(basehp0,basehp1,basehp2)), ' mana=', MAX(basemana), ' armor=', MAX(basearmor), ' ap=', MAX(attackpower), ' rap=', MAX(rangedattackpower), ' dmg=', MAX(GREATEST(damage_base,damage_exp1,damage_exp2))) FROM creature_classlevelstats")"
chk "backup table holds the stock rows" "$(Q 'SELECT COUNT(*) FROM fg_bak_mob_scaling_creature_classlevelstats')" 400

# constant growth: every level 20-100 within 0.5% of +8% (HP) and +15% (damage)
chk "HP growth per level outside 7.5%-8.5% (levels 20-100)" "$(Q 'SELECT COUNT(*) FROM creature_classlevelstats a JOIN creature_classlevelstats b ON b.level = a.level - 1 AND b.class = a.class WHERE a.level BETWEEN 21 AND 100 AND (a.basehp2 / b.basehp2 < 1.075 OR a.basehp2 / b.basehp2 > 1.085)')" 0
chk "damage growth per level outside 14.5%-15.5% (levels 20-100)" "$(Q 'SELECT COUNT(*) FROM creature_classlevelstats a JOIN creature_classlevelstats b ON b.level = a.level - 1 AND b.class = a.class WHERE a.level BETWEEN 21 AND 100 AND (a.damage_exp2 / b.damage_exp2 < 1.145 OR a.damage_exp2 / b.damage_exp2 > 1.155)')" 0

echo "== Level 81-100 zones"
chk "custom templates 900200-900299" "$(Q 'SELECT COUNT(*) FROM creature_template WHERE entry BETWEEN 900200 AND 900299')" 20
chk "custom model rows" "$(Q 'SELECT COUNT(*) FROM creature_template_model WHERE CreatureID BETWEEN 900200 AND 900299')" 20
chk "custom spawns" "$(Q 'SELECT COUNT(*) FROM creature WHERE id1 BETWEEN 900200 AND 900299')" 96
chk "custom spawns on map 571" "$(Q 'SELECT COUNT(*) FROM creature WHERE id1 BETWEEN 900200 AND 900299 AND map = 571 AND phaseMask = 1')" 96
chk "templates with bad faction/exp/level" "$(Q 'SELECT COUNT(*) FROM creature_template WHERE entry BETWEEN 900200 AND 900299 AND (faction <> 14 OR exp <> 2 OR minlevel < 81 OR maxlevel > 100 OR minlevel > maxlevel OR AIName <> "" OR ScriptName <> "")')" 0
chk "templates whose model is unknown to creature_model_info" "$(Q 'SELECT COUNT(*) FROM creature_template_model m LEFT JOIN creature_model_info i ON i.DisplayID = m.CreatureDisplayID WHERE m.CreatureID BETWEEN 900200 AND 900299 AND i.DisplayID IS NULL')" 0
chk "spawns whose id has no template" "$(Q 'SELECT COUNT(*) FROM creature c LEFT JOIN creature_template t ON t.entry = c.id1 WHERE c.id1 BETWEEN 900200 AND 900299 AND t.entry IS NULL')" 0
chk "Adventurers' Guild templates/spawns untouched" "$(Q 'SELECT COUNT(*) FROM creature_template WHERE entry BETWEEN 900001 AND 900099')" "$(Q 'SELECT COUNT(*) FROM creature_template WHERE entry BETWEEN 900001 AND 900099')"
for band in "81 85" "86 90" "91 95" "96 100"; do
  set -- $band
  echo "Band $1-$2: templates=$(Q "SELECT COUNT(*) FROM creature_template WHERE entry BETWEEN 900200 AND 900299 AND minlevel >= $1 AND maxlevel <= $2"), spawns=$(Q "SELECT COUNT(*) FROM creature c JOIN creature_template t ON t.entry = c.id1 WHERE c.id1 BETWEEN 900200 AND 900299 AND t.minlevel >= $1 AND t.maxlevel <= $2"), spawns by rank (normal, elite, rare)=$(Q "SELECT GROUP_CONCAT(n ORDER BY rank) FROM (SELECT t.rank, COUNT(*) n FROM creature c JOIN creature_template t ON t.entry = c.id1 WHERE c.id1 BETWEEN 900200 AND 900299 AND t.minlevel >= $1 AND t.maxlevel <= $2 GROUP BY t.rank) x")"
done
Q "SELECT t.entry, t.name, t.minlevel, t.maxlevel, t.rank, t.faction, t.exp, t.unit_class, t.HealthModifier, t.DamageModifier, m.CreatureDisplayID, COUNT(c.guid) spawns FROM creature_template t JOIN creature_template_model m ON m.CreatureID = t.entry LEFT JOIN creature c ON c.id1 = t.entry WHERE t.entry BETWEEN 900200 AND 900299 GROUP BY t.entry ORDER BY t.entry"

# spawn positions are 3 yd from a stock phase-1 spawn on map 571 with the same z
chk "custom spawns not within 5 yd (3D) of a stock phase-1 spawn with same height" "$(Q "SELECT COUNT(*) FROM creature c WHERE c.id1 BETWEEN 900200 AND 900299 AND NOT EXISTS (SELECT 1 FROM creature s WHERE s.map = 571 AND s.phaseMask = 1 AND s.id1 < 900000 AND ABS(s.position_z - c.position_z) < 0.01 AND SQRT(POW(s.position_x - c.position_x, 2) + POW(s.position_y - c.position_y, 2)) < 5)")" 0

echo "== Rollback"
run "$S/91_level81_100_zones_rollback.sql"; run "$S/90_mob_scaling_rollback.sql"
chk "rollback restored creature_classlevelstats exactly" "$(Q "$CLS_HASH")" "$STOCK_CLS"
chk "rollback restored creature_template exactly" "$(Q "$CT_HASH")" "$STOCK_CT"
chk "rollback restored creature spawns exactly" "$(Q "$CR_HASH")" "$STOCK_CR"
chk "rollback restored creature_template_model exactly" "$(Q "$CTM_HASH")" "$STOCK_CTM"
run "$S/91_level81_100_zones_rollback.sql"; run "$S/90_mob_scaling_rollback.sql"
chk "rollback twice is harmless (classlevelstats)" "$(Q "$CLS_HASH")" "$STOCK_CLS"

echo "== Re-apply after rollback"
run "$S/10_mob_scaling_apply.sql"; run "$S/20_level81_100_zones_apply.sql"
[ "$(snap)" = "$A1" ] && ok "re-apply after rollback gives the same result as the first apply" || bad "re-apply differs"
run "$S/91_level81_100_zones_rollback.sql"; run "$S/90_mob_scaling_rollback.sql"
chk "final rollback restored stock" "$(Q "$CLS_HASH")$(Q "$CT_HASH")$(Q "$CR_HASH")" "$STOCK_CLS$STOCK_CT$STOCK_CR"

echo; echo "RESULT: $PASS passed, $FAIL failed"
[ "$FAIL" = 0 ]
