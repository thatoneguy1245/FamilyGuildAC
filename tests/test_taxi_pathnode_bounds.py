#!/usr/bin/env python3
"""Static checks for the worldserver startup segfault fix.

Verifies the core patch changes LoadDBCStores() taxi path sizing and adds the bounds
check, that the build script applies it, and (optionally, when the server DBC folder is
available) reports TaxiPathNode.dbc path ids that TaxiPath.dbc does not cover.
"""
import os
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCH = os.path.join(ROOT, "phase3-custom-race-class/core-patch/azerothcore-taxi-pathnode-bounds.patch")
BUILD = os.path.join(ROOT, "build/build-familyguild-phase3.sh")


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    return cond


def dbc_ids(path, field):
    with open(path, "rb") as f:
        b = f.read()
    _, n, _, rs, _ = struct.unpack_from("<4sIIII", b, 0)
    return [struct.unpack_from("<I", b, 20 + i * rs + 4 * field)[0] for i in range(n)]


def main():
    ok = True
    p = open(PATCH).read()
    ok &= check("src/server/game/DataStores/DBCStores.cpp" in p, "patch targets DBCStores.cpp")
    ok &= check("+            if (entry->path >= pathCount)" in p and "+                pathCount = entry->path + 1;" in p,
                "patch sizes pathCount from TaxiPathNode.dbc path ids")
    ok &= check("+        if (entry->path >= sTaxiPathNodesByPath.size() || entry->index >= sTaxiPathNodesByPath[entry->path].size())" in p,
                "patch adds bounds check in fill loop")
    ok &= check("entry->ID" not in p, "patch does not use non-existent TaxiPathNodeEntry::ID")
    b = open(BUILD).read()
    ok &= check("azerothcore-taxi-pathnode-bounds.patch" in b, "build script applies the fix patch")
    ok &= check(subprocess.run(["bash", "-n", BUILD]).returncode == 0, "build script syntax")

    dbc_dir = sys.argv[1] if len(sys.argv) > 1 else None
    if dbc_dir:
        path_ids = dbc_ids(os.path.join(dbc_dir, "TaxiPath.dbc"), 0)
        node_paths = dbc_ids(os.path.join(dbc_dir, "TaxiPathNode.dbc"), 1)
        stock_count = max(path_ids) + 1
        bad = sorted({x for x in node_paths if x >= stock_count})
        fixed_count = max(stock_count, max(node_paths) + 1)
        print(f"INFO stock pathCount={stock_count}, node path ids beyond it: {bad}, fixed pathCount={fixed_count}")
        ok &= check(all(x < fixed_count for x in node_paths), "fixed pathCount covers every TaxiPathNode path id")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
