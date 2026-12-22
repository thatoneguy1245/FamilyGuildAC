#!/usr/bin/env python3
"""Generate scripts/lua/familyguild/fg_1_stock_class_spells.lua (normal WoW class spells by learn level).

Inputs (NOT committed; Blizzard client data / AzerothCore base SQL):
  --spell-dbc           Spell.dbc from the live Family Guild client patch
  --skill-line-ability  SkillLineAbility.dbc (3.3.5a)
  --trainer-spell       AzerothCore data/sql/base/db_world/trainer_spell.sql
  --learn-spells-src    mod-learn-spells src/mod_learnspells.cpp (for its ignore list)

A spell is included when mod-learn-spells would teach it on level-up, i.e. it is a class spell in
SkillLineAbility (RaceMask 0, class mask matches the spell family) with AcquireMethod 0, it is not in
the module's ignore list, and it is not a talent/passive (BaseLevel 0 and not sold by a trainer).
Trainer-sold class spells missing from that set are added with their trainer ReqLevel.
Class mounts / summons that mod-learn-spells adds from its own "additional spells" list are added too.
"""
import argparse, collections, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "patch-pipeline"))
from wdbc import DBC

FAMCLASS = {4: 1, 10: 2, 9: 3, 8: 4, 6: 5, 15: 6, 11: 7, 3: 8, 5: 9, 7: 11}

# mod-learn-spells "additional spells" that the SkillLineAbility rule misses.
EXTRA = {  # spell: (class, level, team)  team 0=any 1=Alliance 2=Horde
    13819: (2, 20, 1), 34769: (2, 20, 2), 23214: (2, 40, 1), 34767: (2, 40, 2),
    5784: (9, 20, 0), 23161: (9, 40, 0),
    7328: (2, 12, 0), 10322: (2, 24, 0), 10324: (2, 36, 0), 20772: (2, 48, 0),
    20773: (2, 60, 0), 48949: (2, 72, 0), 48950: (2, 79, 0),
    1122: (9, 50, 0), 18540: (9, 60, 0),
}

# Earned special spells (NOT auto-learned; learned from Archivist Pell / trainer / quest / tome).
EARNED_BASES = {
    "Summon Imp", "Summon Voidwalker", "Summon Succubus", "Summon Felhunter", "Summon Felguard",
    "Inferno", "Ritual of Doom", "Ritual of Summoning", "Eye of Kilrogg", "Felsteed", "Dreadsteed",
    "Bear Form", "Dire Bear Form", "Cat Form", "Aquatic Form", "Travel Form", "Flight Form",
    "Swift Flight Form", "Moonkin Form",
    "Warhorse", "Summon Warhorse", "Charger", "Summon Charger", "Acherus Deathcharger",
    "Raise Dead", "Army of the Dead",
    "Resurrection", "Redemption", "Ancestral Spirit", "Rebirth", "Revive", "Raise Ally",
}
EARNED_PREFIXES = ("Teleport: ", "Portal: ")  # Mage teleports and portals


def main():
    ap = argparse.ArgumentParser()
    for k in ("spell-dbc", "skill-line-ability", "trainer-spell", "learn-spells-src", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()

    sp = DBC.load(a.spell_dbc)
    S = {r[0]: r for r in sp.records}

    def names(sid):
        r = S[sid]
        n = sp.get_string(r[136])
        rk = sp.get_string(r[153]) if r[153] else ""
        return n, (n + " (" + rk + ")" if rk and not rk.lower().startswith("summon") and rk != "Shapeshift" else n)

    sla = DBC.load(a.skill_line_ability)
    cls, acq = collections.defaultdict(set), {}
    for r in sla.records:
        sid = r[2]
        if r[3] == 0 and r[4] and sid in S:
            f = S[sid][208]
            if f in FAMCLASS and (r[4] & (1 << (FAMCLASS[f] - 1))):
                cls[sid].add(FAMCLASS[f])
                acq.setdefault(sid, set()).add(r[9])
    tr = {}
    pat = r"\((\d+),(\d+),(\d+),(\d+),(\d+),(\d+),(\d+),(\d+),(\d+),(-?\d+)\)"
    for m in re.finditer(pat, open(a.trainer_spell).read()):
        sid, lvl = int(m.group(2)), int(m.group(9))
        tr[sid] = min(tr.get(sid, 999), lvl)
    src = open(a.learn_spells_src).read()
    i = src.index("m_ignoreSpells =")
    ignore = set(int(x) for x in re.findall(r"\b\d+\b", src[i:src.index("};", i)]))

    rows = {}
    for sid, cs in cls.items():
        s = S[sid]
        if sid in ignore or s[41] == 2:
            continue
        if 0 not in acq[sid] and sid not in tr:
            continue
        if s[38] == 0 and sid not in tr:
            continue
        rows[sid] = dict(id=sid, lvl=s[38] or tr.get(sid) or 1, cls=min(cs), team=0)
    for sid, lvl in tr.items():
        if sid in rows or sid not in S or sid in ignore:
            continue
        f = S[sid][208]
        if f in FAMCLASS:
            rows[sid] = dict(id=sid, lvl=lvl or S[sid][38] or 1, cls=FAMCLASS[f], team=0)
    for sid, (c, lvl, team) in EXTRA.items():
        if sid in S:
            rows[sid] = dict(id=sid, lvl=lvl, cls=c, team=team)

    out = []
    for sid, d in rows.items():
        base, full = names(sid)
        d["base"], d["name"] = base, full
        ex7 = S[sid][11]
        if d["team"] == 0:
            if ex7 & 0x200:
                d["team"] = 1  # SPELL_ATTR7_ALLIANCE_SPECIFIC_SPELL
            elif ex7 & 0x100:
                d["team"] = 2  # SPELL_ATTR7_HORDE_SPECIFIC_SPELL
        d["earned"] = base in EARNED_BASES or base.startswith(EARNED_PREFIXES)
        out.append(d)
    out.sort(key=lambda d: (d["cls"], d["lvl"], d["id"]))

    lines = [
        "-- Family Guild: normal WoW 3.3.5a class spells, by the level the game teaches them.",
        "-- GENERATED by tools/gen_stock_class_spells.py - do not edit by hand.",
        "-- Used by fg_magic_tiers.lua to place every normal class spell on the 7-level Magic Tier ladder",
        "-- and to hold back the EARNED special spells (summons, mounts, forms, ports, resurrections).",
        "-- Entry: { spellId, learn level, class id, earned (1/0), team (0 any, 1 Alliance, 2 Horde), name }",
        "FG_STOCK_CLASS_SPELLS = {",
    ]
    cur = None
    for d in out:
        if d["cls"] != cur:
            cur = d["cls"]
            lines.append("  -- " + {1: "Warrior", 2: "Paladin", 3: "Hunter", 4: "Rogue", 5: "Priest", 6: "Death Knight", 7: "Shaman", 8: "Mage", 9: "Warlock", 11: "Druid"}[cur])
        nm = d["name"].replace("\\", "").replace('"', "'")
        lines.append('  {%d, %d, %d, %d, %d, "%s"},' % (d["id"], d["lvl"], d["cls"], 1 if d["earned"] else 0, d["team"], nm))
    lines.append("}")
    lines.append("")
    open(a.out, "w").write("\n".join(lines))
    earned = [d for d in out if d["earned"]]
    print("wrote", a.out, "spells:", len(out), "earned:", len(earned))
    print(sorted(set(d["base"] for d in earned)))


if __name__ == "__main__":
    main()
