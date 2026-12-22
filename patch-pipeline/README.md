# Family Guild custom patch pipeline

This folder turns simple text lists (YAML files in `custom/`) into:

1. **one client patch**, `build/Patch-A.MPQ`, which you drop into a **copy** of the WoW 3.3.5a client, and
2. **matching server SQL** in `sql/custom/`, which tells the AzerothCore server about the same custom content.

It can add custom **spells**, **items**, and the client rows for custom **races** and **classes**, plus any ready-made files you put in `custom/files/`.

> Never change your main WoW client. Always work on a copy.
> Never commit Blizzard files (`.dbc`, `.mpq`) or passwords. Git already ignores them.

## What is in here now

| Custom thing | ID | Notes |
|---|---|---|
| Flare | 90001 | first pipeline test spell (Fireball clone) |
| Fireball (Overlord) | 90002 | Phase 1 test spell: direct hit, then triggers 90003 |
| Fireball Explosion | 90003 | hidden helper: ~10 yd explosion + one burn |

Stock Fireball (133) is **not** changed.

## One-time setup

You need Python 3 with PyYAML, and the free tool **mpqcli** (v0.13.0).

1. PyYAML: `pip install pyyaml` (or `sudo apt install python3-yaml`).
2. mpqcli: download the build for your computer from the mpqcli releases page on GitHub
   (`mpqcli-linux-x86_64` on Linux, `mpqcli-windows-x86_64.exe` on Windows) and save it as
   `patch-pipeline/tools/mpqcli` (the `tools/` folder is ignored by git).

## Build the patch (one command)

From the `patch-pipeline` folder:

```bash
./build_patch.sh --client "/path/to/your/WoW copy"
```

`--client` can be the client folder or one of its MPQ files (for example `Data/enUS/patch-enUS-3.MPQ`).
The build finds the newest `Spell.dbc` by itself (patch-enUS-3, then patch-enUS-2, then patch-enUS, then locale-enUS).
If you already extracted `Spell.dbc`, you can use `--spell-dbc /path/to/Spell.dbc` instead.

When it finishes you should see something like:

```
Spell.dbc taken from patch-enUS-3.MPQ
wrote .../patch-pipeline/build/Patch-A.MPQ containing: DBFilesClient\Spell.dbc
added 3 spell(s); outputs in .../patch-pipeline/build
```

The build checks that every file it staged really ended up inside the MPQ, and stops with a clear message if not.

### Put it in the game

1. Copy `patch-pipeline/build/Patch-A.MPQ` into the **Family Guild client copy's** `Data` folder.
2. Apply the generated SQL on the server (only with David's OK for the live server):
   - `sql/custom/30_custom_spells.sql` (custom spells, table `spell_dbc` + `spell_bonus_data`)
   - `sql/custom/31_custom_items.sql` (only created when `items.yaml` has items)
3. Restart the worldserver, start the client, and test.

### Run the tests

```bash
python3 -m unittest discover -s tests
```

The tests use made-up DBC files, so they need no Blizzard data.

## How custom content is described

Every custom thing **copies an existing one** (`clone_from`) and then changes only what you list.
That way you don't have to fill in hundreds of fields.

Custom IDs: use **90000 and up** for spells and items, so they never clash with Blizzard's.

---

## Adding a new custom spell

1. Open `custom/spells.yaml`.
2. Copy an existing entry (for example Flare) and paste it at the bottom.
3. Change:
   - `id`: a new number, 90000 or higher, not used yet.
   - `clone_from`: the stock spell to copy (133 = Fireball rank 1, 116 = Frostbolt...).
   - `name`, `rank`, `description`, `tooltip`: the text players see.
   - `effects`: what it does. `index` is 0, 1 or 2 (a spell has 3 effect slots).
     `base_points` + 1 is the minimum damage/healing, `die_sides` adds the random part.
4. Optional extras: `visual`, `icon`, `casting_time_index`, `speed`, `mana_cost`,
   `duration_index`, `range_index`, `school_mask`, `raw_fields: {field_number: value}`,
   and `bonus: {direct, dot, ap, ap_dot}` for spell power scaling.
   Effect options: `effect`, `base_points`, `die_sides`, `target_a`, `target_b`,
   `radius_index`, `aura`, `amplitude`, `misc_value`, `trigger_spell`,
   `copy_from_index` (copy a whole effect slot from the copied spell), `clear: true` (empty the slot).
5. Run the one-command build, copy the patch, apply the SQL, and test in game with `.learn <id>`.

The build refuses to continue if an ID is already used, below 90000, listed twice, or if a
trigger effect points at a spell that doesn't exist.

## Adding a new custom item

An item has two halves:

- **Client half** (`Item.dbc`): item type and the model/icon (`display_id`). Goes in the patch.
- **Server half** (`item_template`): name, stats, price. Goes in SQL.

1. Open `custom/items.yaml`.
2. Add an entry under `items:` (and remove the empty `[]`):

   ```yaml
   items:
     - id: 900301
       clone_from: 25          # Worn Shortsword: stats and look are copied from it
       display_id: 1542        # optional: change the look
       server: {name: "Adventurer's Practice Blade", Quality: 2}
   ```

3. Run the one-command build. It adds `Item.dbc` to the patch and writes `sql/custom/31_custom_items.sql`,
   which copies the clone source's `item_template` row to the new ID and applies your `server:` changes.
4. Copy the patch, apply the SQL (with David's OK on the live server), restart, and try `.additem 900301`.

Other item keys: `class`, `subclass`, `sound_override_subclass`, `material`, `inventory_type`,
`sheathe_type`, `raw_fields`. Allowed `server:` keys: `name`, `Quality`, `ItemLevel`,
`RequiredLevel`, `BuyPrice`, `SellPrice`, `AllowableClass`, `AllowableRace`, `bonding`,
`description`, `maxcount`, `stackable`.

## Adding a custom race

1. Open `custom/races.yaml` and add an entry, for example:

   ```yaml
   races:
     - id: 22                  # race IDs 1-21 already exist in 3.3.5a
       clone_from: 1           # Human
       name: "Adventurer"
   ```

2. Run the one-command build. The patch now also contains `ChrRaces.dbc` with the new row.

**Important:** this only adds the race's name/row to the client data. A race you can actually
pick and play also needs more client files (which race/class combinations exist, starting gear,
skills, the character-creation screen) and server setup (starting location, stats, factions).
That is Phase 3 work. Extra client files can be dropped into `custom/files/` so they are packed
into the same patch.

Other race keys: `client_prefix`, `client_file_string`, `flags`, `faction_id`,
`male_display_id`, `female_display_id`, `team` (0 = Alliance, 1 = Horde), `raw_fields`.

## Adding a custom class

1. Open `custom/classes.yaml` and add an entry, for example:

   ```yaml
   classes:
     - id: 12                  # class IDs 1-9 and 11 already exist in 3.3.5a
       clone_from: 8           # Mage
       name: "Runecaller"
       filename: "RUNECALLER"
   ```

2. Run the one-command build. The patch now also contains `ChrClasses.dbc` with the new row.

**Important:** same as races, this only adds the class row. A playable class also needs its
spells, skill lines, talents, starting gear and server setup. That is Phase 3 work.

Other class keys: `display_power`, `flags`, `spell_class_set`, `raw_fields`.

## Adding ready-made files

Put any file into `custom/files/` with the folder path it should have inside the patch, for example
`custom/files/Interface/GlueXML/CharacterCreate.xml`. It is copied into the patch as-is.
If a file there would overwrite one the pipeline builds itself, the build stops.

## Files

| File | Purpose |
|---|---|
| `build_patch.sh` | one-command wrapper around `build_patch.py` |
| `build_patch.py` | the build itself |
| `wdbc.py` | small reader/writer for WoW DBC files |
| `custom/spells.yaml` | custom spells |
| `custom/items.yaml` | custom items (optional) |
| `custom/races.yaml` | custom race rows (optional) |
| `custom/classes.yaml` | custom class rows (optional) |
| `custom/files/` | ready-made files copied into the patch |
| `tests/test_pipeline.py` | automatic tests |
| `build/` | output (ignored by git) |

## Overlord Fireball design

Spell.dbc has 3 effect slots. 90002 = direct hit (eff0), empty (eff1),
TRIGGER_SPELL 90003 on impact (eff2). Hidden 90003 = AoE fire damage + AoE burn, targets
53 TARGET_DEST_TARGET_ENEMY / 16 TARGET_UNIT_DEST_AREA_ENEMY (AzerothCore SharedDefines.h),
radius index 13. Visual 4921 (from NPC Fireball 18392). The main target is inside the
explosion, so it takes explosion damage and exactly one burn (from 90003).
