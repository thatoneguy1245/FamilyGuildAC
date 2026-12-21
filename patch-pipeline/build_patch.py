#!/usr/bin/env python3
"""Family Guild custom patch pipeline (WoW 3.3.5a).

Reads the declarative files in custom/ (spells.yaml, items.yaml, races.yaml,
classes.yaml) plus any ready-made files in custom/files/, applies them to
copies of your own client's DBC files, packs everything into one client patch
(Patch-A.MPQ by default) and writes the matching server SQL.

Usage (one command):
  build_patch.py --client /path/to/WoW-copy          (a client folder)
  build_patch.py --client /path/to/patch-enUS-3.MPQ  (one client MPQ)
  build_patch.py --spell-dbc /path/to/Spell.dbc      (already extracted)

Client data is only read, never modified, and must never be committed.
"""
import argparse, os, shutil, struct, subprocess, sys, tempfile, yaml
from wdbc import DBC

HERE = os.path.dirname(os.path.abspath(__file__))
SPELL_FIELDS = 234                       # 3.3.5a (12340) Spell.dbc
F_DIESIDES, F_BASEPTS = 74, 80           # EffectDieSides[3], EffectBasePoints[3]
F_NAME, F_RANK, F_DESC, F_TIP = 136, 153, 170, 187  # enUS slot of each 17-field loc string
MIN_CUSTOM_ID = 90000
UNSIGNED_BIGINT_FIELDS = {12, 14}   # spell_dbc ShapeshiftMask, ShapeshiftExclude
# Effect arrays (3 slots each), field = base + effect index. Verified against
# AzerothCore data/sql/base/db_world/spell_dbc.sql column order.
EFFECT_FIELDS = {"effect": 71, "die_sides": 74, "base_points": 80, "target_a": 86,
                 "target_b": 89, "radius_index": 92, "aura": 95, "amplitude": 98,
                 "misc_value": 110, "trigger_spell": 116}
# Named scalar fields.
SPELL_FIELDS_NAMED = {"category": 1, "attributes": 4, "casting_time_index": 28,
                      "recovery_time": 29, "duration_index": 40, "mana_cost": 42,
                      "range_index": 46, "speed": 47, "visual": 131, "visual2": 132,
                      "icon": 133, "start_recovery_category": 205,
                      "start_recovery_time": 206, "family": 208, "school_mask": 225,
                      "missile": 227}
# custom/<name>.yaml -> server SQL file name written beside --sql-out
EXTRA_SPELL_SQL = {"dnd35_spells": "33_dnd35_spells.sql"}
FLOAT_FIELDS = {47, 77, 78, 79, 101, 102, 103, 119, 120, 121, 216, 217, 218, 229, 230, 231}

# Client DBCs that may hold the newest copy, highest priority first.
CLIENT_MPQ_ORDER = ["patch-enUS-3.MPQ", "patch-enUS-2.MPQ", "patch-enUS.MPQ", "locale-enUS.MPQ",
                    "patch-3.MPQ", "patch-2.MPQ", "patch.MPQ"]

# Other DBC types the pipeline can add rows to.
#   fields: expected field count for 3.3.5a
#   named:  yaml key -> field index (numbers)
#   text:   yaml key -> field index (plain string)
#   loc:    yaml key -> enUS slot of a 17-field localized string
DBC_KINDS = {
    "items":   {"file": "Item.dbc", "fields": 8, "min_id": 1,
                "named": {"class": 1, "subclass": 2, "sound_override_subclass": 3, "material": 4,
                          "display_id": 5, "inventory_type": 6, "sheathe_type": 7},
                "text": {}, "loc": {}},
    "races":   {"file": "ChrRaces.dbc", "fields": 69, "min_id": 1,
                "named": {"flags": 1, "faction_id": 2, "male_display_id": 4, "female_display_id": 5,
                          "team": 13},
                "text": {"client_prefix": 6, "client_file_string": 11}, "loc": {"name": 14}},
    "classes": {"file": "ChrClasses.dbc", "fields": 60, "min_id": 1,
                "named": {"display_power": 2, "flags": 56, "spell_class_set": 57},
                "text": {"filename": 55}, "loc": {"name": 4}},
}

SINGULAR = {"items": "item", "races": "race", "classes": "class"}

def to_field(i, v):
    if i in FLOAT_FIELDS:
        return struct.unpack("<I", struct.pack("<f", float(v)))[0]
    return int(v) & 0xFFFFFFFF

def fval(i, v):  # SQL literal for a raw field
    if i in FLOAT_FIELDS:
        return repr(round(struct.unpack("<f", struct.pack("<I", v))[0], 6))
    return f2s(v)

def f2s(v):  # render a uint32 for SQL as signed int (spell_dbc uses INT columns)
    return str(struct.unpack("<i", struct.pack("<I", v))[0])

def q(s):  # SQL string literal
    return "'" + str(s).replace("\\", "\\\\").replace("'", "''") + "'"

def load_spec(path, key):
    if not path or not os.path.exists(path):
        return []
    data = yaml.safe_load(open(path, encoding="utf-8")) or {}
    entries = data.get(key) or []
    if not isinstance(entries, list):
        raise SystemExit(f"{path}: '{key}:' must be a list")
    return entries

def apply(dbc, spec):
    if dbc.fields != SPELL_FIELDS:
        raise SystemExit(f"Spell.dbc has {dbc.fields} fields, expected {SPELL_FIELDS} (3.3.5a)")
    new = []
    ids = [int(s["id"]) for s in spec["spells"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate spell id in spec")
    for s in spec["spells"]:
        sid = int(s["id"])
        if sid < MIN_CUSTOM_ID:
            raise SystemExit(f"spell id {sid} below custom range {MIN_CUSTOM_ID}")
        if dbc.find(sid):
            raise SystemExit(f"spell id {sid} already exists in Spell.dbc")
        src = dbc.find(int(s["clone_from"]))
        if src is None:
            raise SystemExit(f"clone_from {s['clone_from']} not found")
        r = list(src); r[0] = sid
        for field, key in ((F_NAME, "name"), (F_RANK, "rank"), (F_DESC, "description"), (F_TIP, "tooltip")):
            if key in s:
                r[field] = dbc.add_string(s[key] or "")
        for key, field in SPELL_FIELDS_NAMED.items():
            if key in s:
                r[field] = to_field(field, s[key])
        for field, v in (s.get("raw_fields") or {}).items():
            r[int(field)] = to_field(int(field), v)
        for e in s.get("effects", []):
            i = int(e["index"])
            if not 0 <= i <= 2:
                raise SystemExit(f"spell {sid}: effect index {i} out of range 0..2")
            src_i = e.get("copy_from_index")
            if src_i is not None:  # copy a whole effect column from another slot of the source
                for base in range(71, 122, 3):
                    r[base + i] = src[base + int(src_i)]
                r[229 + i] = src[229 + int(src_i)]
            if e.get("clear"):
                for base in range(71, 122, 3):
                    r[base + i] = 0
                r[229 + i] = 0
            for key, base in EFFECT_FIELDS.items():
                if key in e:
                    r[base + i] = to_field(base + i, e[key])
        dbc.records.append(r); new.append((r, s))
    known = {r[0] for r in dbc.records}
    for r, s in new:
        for i in range(3):
            if r[71 + i] == 64 and r[116 + i] not in known:  # SPELL_EFFECT_TRIGGER_SPELL
                raise SystemExit(f"spell {r[0]} effect {i} triggers missing spell {r[116 + i]}")
    dbc.records.sort(key=lambda r: r[0])
    return new

def sql_for(new):
    out = ["-- Generated by patch-pipeline/build_patch.py. Do not edit by hand.",
           "-- Positional insert: spell_dbc columns mirror Spell.dbc field order (234 cols)."]
    for r, s in new:
        vals = []
        for i, v in enumerate(r):
            if i in (F_NAME, F_RANK, F_DESC, F_TIP):
                key = {F_NAME: "name", F_RANK: "rank", F_DESC: "description", F_TIP: "tooltip"}[i]
                txt = (s.get(key) or "") if key in s else ""
                vals.append(q(txt))
            elif F_NAME < i < F_TIP + 17 and (i - F_NAME) % 17 != 16:
                vals.append("''")  # other locale strings
            elif i in UNSIGNED_BIGINT_FIELDS and v > 0x7FFFFFFF:
                vals.append(str(v))  # ShapeshiftMask/-Exclude are BIGINT UNSIGNED: -2147483648 is rejected
            else:
                vals.append(fval(i, v))
        out.append(f"DELETE FROM `spell_dbc` WHERE `ID` = {r[0]};")
        out.append(f"INSERT INTO `spell_dbc` VALUES ({', '.join(vals)});")
        b = s.get("bonus")
        if b:
            out.append(f"DELETE FROM `spell_bonus_data` WHERE `entry` = {r[0]};")
            out.append("INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) "
                       f"VALUES ({r[0]}, {float(b.get('direct', 0))}, {float(b.get('dot', 0))}, {float(b.get('ap', 0))}, "
                       f"{float(b.get('ap_dot', 0))}, {q('Custom - ' + str(s.get('name', '')))});")
    return "\n".join(out) + "\n"

def apply_kind(kind, dbc, entries):
    """Clone rows in Item.dbc / ChrRaces.dbc / ChrClasses.dbc from yaml entries."""
    k = DBC_KINDS[kind]
    if dbc.fields != k["fields"]:
        raise SystemExit(f"{k['file']} has {dbc.fields} fields, expected {k['fields']} (3.3.5a)")
    ids = [int(e["id"]) for e in entries]
    if len(ids) != len(set(ids)):
        raise SystemExit(f"{kind}: duplicate id in spec")
    new = []
    for e in entries:
        eid = int(e["id"])
        label = f"{kind} id {eid}"
        if eid < k["min_id"]:
            raise SystemExit(f"{label}: id must be positive")
        if dbc.find(eid):
            raise SystemExit(f"{label} already exists in {k['file']}")
        if "clone_from" not in e:
            raise SystemExit(f"{label}: needs clone_from")
        src = dbc.find(int(e["clone_from"]))
        if src is None:
            raise SystemExit(f"{label}: clone_from {e['clone_from']} not found in {k['file']}")
        allowed = {"id", "clone_from", "raw_fields", "server", *k["named"], *k["text"], *k["loc"]}
        unknown = set(e) - allowed
        if unknown:
            raise SystemExit(f"{label}: unknown key(s) {sorted(unknown)}; allowed: {sorted(allowed - {'server'})}")
        r = list(src); r[0] = eid
        for key, f in k["named"].items():
            if key in e:
                r[f] = int(e[key]) & 0xFFFFFFFF
        for key, f in k["text"].items():
            if key in e:
                r[f] = dbc.add_string(str(e[key] or ""))
        for key, f in k["loc"].items():
            if key in e:
                r[f] = dbc.add_string(str(e[key] or ""))
                r[f + 16] = r[f + 16] | 0xFF if r[f + 16] else 0xFFFFFFFF  # mark enUS present
        for f, v in (e.get("raw_fields") or {}).items():
            f = int(f)
            if not 0 < f < dbc.fields:
                raise SystemExit(f"{label}: raw field {f} out of range 1..{dbc.fields - 1}")
            r[f] = int(v) & 0xFFFFFFFF
        dbc.records.append(r); new.append((r, e))
    dbc.records.sort(key=lambda r: r[0])
    return new

def item_sql(new):
    """Server side of custom items: copy the clone source row in item_template."""
    out = ["-- Generated by patch-pipeline/build_patch.py. Do not edit by hand.",
           "-- Custom items: server stats copied from the clone source (override with 'server:' in items.yaml)."]
    allowed_cols = {"name", "Quality", "ItemLevel", "RequiredLevel", "BuyPrice", "SellPrice",
                    "AllowableClass", "AllowableRace", "bonding", "description", "maxcount", "stackable"}
    for r, e in new:
        srv = e.get("server") or {}
        bad = set(srv) - allowed_cols
        if bad:
            raise SystemExit(f"items id {r[0]}: server key(s) {sorted(bad)} not allowed; allowed: {sorted(allowed_cols)}")
        sets = "".join(f", `{c}` = {q(v) if isinstance(v, str) else int(v)}" for c, v in srv.items())
        out += [f"DROP TEMPORARY TABLE IF EXISTS `fg_item_{r[0]}`;",
                f"CREATE TEMPORARY TABLE `fg_item_{r[0]}` SELECT * FROM `item_template` WHERE `entry` = {int(e['clone_from'])};",
                f"UPDATE `fg_item_{r[0]}` SET `entry` = {r[0]}{sets};",
                f"DELETE FROM `item_template` WHERE `entry` = {r[0]};",
                f"INSERT INTO `item_template` SELECT * FROM `fg_item_{r[0]}`;",
                f"DROP TEMPORARY TABLE `fg_item_{r[0]}`;"]
    return "\n".join(out) + "\n"

# ---------- finding client data ----------

def client_archives(client):
    """Return candidate MPQ archives for a client folder or a single MPQ, best first."""
    if os.path.isfile(client):
        return [client]
    if not os.path.isdir(client):
        raise SystemExit(f"--client {client}: no such file or folder")
    found = []
    for sub in ("Data/enUS", "Data", "enUS", ""):
        d = os.path.join(client, sub)
        if not os.path.isdir(d):
            continue
        names = {n.lower(): n for n in os.listdir(d)}
        for want in CLIENT_MPQ_ORDER:
            if want.lower() in names:
                p = os.path.join(d, names[want.lower()])
                if p not in found:
                    found.append(p)
    if not found:
        raise SystemExit(f"--client {client}: no WoW MPQ archives found (looked in Data/enUS and Data)")
    return found

def extract_dbc(mpqcli, archives, name, dest):
    """Extract DBFilesClient\\name from the first archive that has it."""
    for arc in archives:
        p = subprocess.run([mpqcli, "extract", "-o", dest, arc, "DBFilesClient\\" + name],
                           capture_output=True, text=True)
        out = os.path.join(dest, "DBFilesClient", name)
        if p.returncode == 0 and os.path.exists(out):
            return out, arc
    raise SystemExit(f"{name} not found in: {', '.join(archives)}")

def find_mpqcli(explicit):
    for c in (explicit, shutil.which("mpqcli"), os.path.join(HERE, "tools", "mpqcli")):
        if c and os.path.exists(c):
            return c
    raise SystemExit("mpqcli not found. Put it in patch-pipeline/tools/mpqcli (see README) or pass --mpqcli.")

# ---------- staging helpers ----------

def copy_extra_files(extra_dir, stage):
    copied = []
    if not extra_dir or not os.path.isdir(extra_dir):
        return copied
    for root, _dirs, files in os.walk(extra_dir):
        for fn in files:
            if fn in (".gitkeep", "README.md"):
                continue
            src = os.path.join(root, fn)
            rel = os.path.relpath(src, extra_dir)
            dst = os.path.join(stage, rel)
            if os.path.exists(dst):
                raise SystemExit(f"custom/files/{rel} would overwrite a file the pipeline generated")
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst); copied.append(rel)
    return copied

def staged_files(stage):
    res = []
    for root, _dirs, files in os.walk(stage):
        for fn in files:
            res.append(os.path.relpath(os.path.join(root, fn), stage).replace(os.sep, "\\"))
    return sorted(res)

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--client", help="WoW 3.3.5a client folder (a COPY, never your main client) or one client MPQ")
    ap.add_argument("--spell-dbc", help="already extracted Spell.dbc (instead of --client)")
    for kind in DBC_KINDS:
        ap.add_argument(f"--{SINGULAR[kind]}-dbc", help=f"already extracted {DBC_KINDS[kind]['file']} (instead of --client)")
    ap.add_argument("--spec", default=os.path.join(HERE, "custom", "spells.yaml"))
    for kind in DBC_KINDS:
        ap.add_argument(f"--{kind}-spec", default=os.path.join(HERE, "custom", f"{kind}.yaml"))
    ap.add_argument("--extra-dir", default=os.path.join(HERE, "custom", "files"),
                    help="folder copied as-is into the patch (e.g. Interface files, hand-edited DBCs)")
    ap.add_argument("--out", default=os.path.join(HERE, "build"))
    ap.add_argument("--patch-name", default="Patch-A.MPQ", help="output archive name (default Patch-A.MPQ)")
    ap.add_argument("--sql-out", default=os.path.join(HERE, "..", "sql", "custom", "30_custom_spells.sql"))
    ap.add_argument("--items-sql-out", default=os.path.join(HERE, "..", "sql", "custom", "31_custom_items.sql"))
    ap.add_argument("--mpqcli", default=None)
    ap.add_argument("--no-mpq", action="store_true")
    a = ap.parse_args(argv)

    if not a.client and not a.spell_dbc:
        ap.error("give --client <WoW copy folder or MPQ> or --spell-dbc <Spell.dbc>")
    mpqcli = None
    archives = []
    tmp = tempfile.mkdtemp(prefix="fg-extract-")
    try:
        if a.client:
            mpqcli = find_mpqcli(a.mpqcli)
            archives = client_archives(a.client)
        if not a.spell_dbc:
            a.spell_dbc, arc = extract_dbc(mpqcli, archives, "Spell.dbc", tmp)
            print(f"Spell.dbc taken from {os.path.basename(arc)}")

        stage = os.path.join(a.out, "stage")
        if os.path.isdir(stage):
            shutil.rmtree(stage)
        os.makedirs(os.path.join(stage, "DBFilesClient"), exist_ok=True)

        spells = load_spec(a.spec, "spells")
        dbc = DBC.load(a.spell_dbc)
        new = apply(dbc, {"spells": spells})
        # Optional extra spell packs: every other custom/*_spells.yaml (e.g. dnd35_spells.yaml)
        # is merged into the same Spell.dbc, and each pack's server SQL is written next to
        # --sql-out as NN_<pack>.sql (see EXTRA_SPELL_SQL). Separate packs stay in separate
        # files so parallel branches don't conflict. IDs must be unique across all packs.
        extra_packs = []
        if os.path.abspath(a.spec) == os.path.abspath(os.path.join(HERE, "custom", "spells.yaml")):
            import glob
            for path in sorted(glob.glob(os.path.join(HERE, "custom", "*_spells.yaml"))):
                pack = load_spec(path, "spells")
                if pack:
                    extra_packs.append((path, apply(dbc, {"spells": pack})))
        dbc.save(os.path.join(stage, "DBFilesClient", "Spell.dbc"))
        os.makedirs(os.path.dirname(os.path.abspath(a.sql_out)), exist_ok=True)
        open(a.sql_out, "w").write(sql_for(new))
        summary = [f"{len(new)} spell(s)"]
        for path, rows in extra_packs:
            name = os.path.splitext(os.path.basename(path))[0]
            out = os.path.join(os.path.dirname(os.path.abspath(a.sql_out)),
                               EXTRA_SPELL_SQL.get(name, f"39_{name}.sql"))
            open(out, "w").write(sql_for(rows))
            summary.append(f"{len(rows)} spell(s) from {os.path.basename(path)} -> {os.path.relpath(out)}")

        for kind, k in DBC_KINDS.items():
            entries = load_spec(getattr(a, f"{kind}_spec"), kind)
            sql_path = a.items_sql_out if kind == "items" else None
            if not entries:
                if sql_path and os.path.exists(sql_path):
                    os.remove(sql_path)  # stale output from an earlier build
                continue
            src = getattr(a, f"{SINGULAR[kind]}_dbc")
            if not src:
                if not archives:
                    raise SystemExit(f"{kind}.yaml has entries, so the build needs --client or --{SINGULAR[kind]}-dbc")
                src, _ = extract_dbc(mpqcli, archives, k["file"], tmp)
            d = DBC.load(src)
            added = apply_kind(kind, d, entries)
            d.save(os.path.join(stage, "DBFilesClient", k["file"]))
            if sql_path:
                open(sql_path, "w").write(item_sql(added))
            summary.append(f"{len(added)} " + ("class(es)" if kind == "classes" else f"{SINGULAR[kind]}(s)"))

        extra = copy_extra_files(a.extra_dir, stage)
        if extra:
            summary.append(f"{len(extra)} extra file(s)")

        if not a.no_mpq:
            mpqcli = mpqcli or find_mpqcli(a.mpqcli)
            mpq = os.path.join(a.out, a.patch_name)
            if os.path.exists(mpq): os.remove(mpq)
            subprocess.run([mpqcli, "create", "-g", "wow-wotlk", mpq, stage], check=True)
            listed = subprocess.run([mpqcli, "list", mpq], capture_output=True, text=True, check=True).stdout
            listed = {l.strip().replace("/", "\\").lower() for l in listed.splitlines()}
            missing = [f for f in staged_files(stage) if f.lower() not in listed]
            if missing:
                raise SystemExit(f"MPQ check failed, missing: {missing}")
            print(f"wrote {mpq} containing: {', '.join(staged_files(stage))}")
        print("added " + ", ".join(summary) + f"; outputs in {a.out}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    sys.exit(main())
