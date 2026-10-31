# Custom patch pipeline (Phase 1: Flare 90001, Overlord Fireball 90002 + explosion 90003)

Builds the client patch and matching server SQL from `custom/spells.yaml`.

1. Install mpqcli v0.13.0 (MIT) into `patch-pipeline/tools/mpqcli` (git-ignored).
2. Extract Spell.dbc from your own 3.3.5a client (never commit it):
   `mpqcli extract -o ~/fg-extract "Data/enUS/patch-enUS-3.MPQ" "DBFilesClient\Spell.dbc"`
   (if missing there, try patch-enUS-2.MPQ, then locale-enUS.MPQ; highest patch wins).
3. `./build_patch.sh --spell-dbc ~/fg-extract/DBFilesClient/Spell.dbc`
   -> `build/Patch-A.MPQ` (copy to client `Data/`) and `sql/custom/30_custom_spells.sql` (spell_dbc + spell_bonus_data).
4. Tests (synthetic DBC, no Blizzard data): `python3 -m unittest discover -s tests`

The generated SQL is only committed after it is built from a real Spell.dbc and reviewed.
Field offsets assume Spell.dbc 3.3.5a (234 fields); verify the spell_dbc column order before applying.

## spells.yaml keys
Per spell: `id`, `clone_from`, `name`, `rank`, `description`, `tooltip`, scalar fields
(`visual`, `icon`, `casting_time_index`, `speed`, `mana_cost`, `duration_index`, `range_index`,
`family`, `school_mask`, ...; see `SPELL_FIELDS_NAMED`), `raw_fields: {index: value}`, and
`bonus: {direct, dot, ap, ap_dot}` for spell_bonus_data.
Per effect (`index` 0-2): `effect`, `base_points`, `die_sides`, `target_a`, `target_b`,
`radius_index`, `aura`, `amplitude`, `misc_value`, `trigger_spell`, plus `copy_from_index`
(copy a whole effect slot from the source spell) and `clear: true`.
Float columns (speed, multipliers) are written as floats in SQL. A TRIGGER_SPELL (64) to a spell
that is neither in Spell.dbc nor the spec fails the build.

## Overlord Fireball design
Spell.dbc has 3 effect slots. 90002 = direct hit (eff0), stock burn on the target (eff1),
TRIGGER_SPELL 90003 on impact (eff2). Hidden 90003 = AoE fire damage + AoE burn, targets
53 TARGET_DEST_TARGET_ENEMY / 16 TARGET_UNIT_DEST_AREA_ENEMY (AzerothCore SharedDefines.h),
radius index 13. Visual 4921 (from NPC Fireball 18392). The main target is also inside the
explosion, so it takes explosion damage and a second burn (different spell id, both tick).
