# Worldserver startup segfault at "Initialize Data Stores"

## Symptom

Since the Open Azeroth server DBCs were installed (Dec 21, 2026, 3:45 PM PT), `acore-docker-ac-worldserver-1`
on Tower sometimes dies during startup right after printing `Initialize Data Stores...`. Docker
(`restart: unless-stopped`) starts it again, and after **3 crashes** the 4th start gets through
`Initialized 112 Data Stores` and reaches `WORLD: World Initialized`.

Seen twice on Dec 21, 2026:

| Restart (PT) | Crashes | Then |
|---|---|---|
| 4:43 PM | 3 (4:43:35, 4:43:38, 4:43:41 PM) | 4th start OK, world initialized 4:45 PM |
| 5:13 PM | 3 (5:13:05, 5:13:07, 5:13:10 PM) | 4th start OK, world initialized 5:14 PM |

Starts at 12:39 PM and 2:46 PM PT the same day, before the Open Azeroth DBCs went in, came up on the first try.

Kernel log (`dmesg -T`), all six crashes identical apart from ASLR addresses:

```
worldserver[...]: segfault at 0 ip ... error 6 in worldserver[19cb75d,...]
```

`segfault at 0` + `error 6` = write through a null pointer. The faulting file offset `0x19cb75d`
resolves (binary not stripped, `addr2line`) to `LoadDBCStores()`.

## Root cause

The crashing instruction is:

```
mov %rdi,(%r8,%r9,8)      # sTaxiPathNodesByPath[entry->path][entry->index] = entry;  with r8 == 0
```

i.e. the inner vector for that taxi path had a null `begin()`, which only happens when that
path's node list was never sized (length 0).

In `src/server/game/DataStores/DBCStores.cpp`, `LoadDBCStores()` sizes the taxi path tables from
**TaxiPath.dbc only**:

```cpp
uint32 pathCount = sTaxiPathStore.GetNumRows();   // = highest TaxiPath.dbc id + 1
...
pathLength[entry->path] = entry->index + 1;       // no bounds check
...
sTaxiPathNodesByPath[entry->path][entry->index] = entry;   // no bounds check
```

Stock data satisfies "every TaxiPathNode path id < pathCount". The Open Azeroth server data does not:

| File | Live on Tower | Notes |
|---|---|---|
| `TaxiPath.dbc` | stock (Jul 19) | 915 rows, ids 6..1978, so `GetNumRows()` = **1979** |
| `TaxiPathNode.dbc` | Open Azeroth (Dec 21 3:45 PM PT) | 22,811 rows (stock 22,586). Adds 68 nodes for path 503 and **166 nodes for path ids 2000, 2001, 2002, 2003**, none of which are in TaxiPath.dbc |

For path ids 2000-2003, `pathLength[entry->path]` writes 21-24 entries past the end of the
`pathLength` heap buffer (AddressSanitizer on a model of this code: "heap-buffer-overflow ... 84 bytes
after 7916-byte region", 7916 = 1979 * 4). The later fill loop then reads `sTaxiPathNodesByPath[2000..2003]`
past the end of that vector and writes through whatever pointer happens to sit there.

That is why it looks intermittent: it is heap corruption, and whether the stray pointer is null
(crash at address 0), points at unmapped memory, or points somewhere writable depends on what the
allocator left next to those buffers on that particular start. On Tower the corrupted neighbour was
usually null, but not always, so a later attempt got through. On a local reproduction with the same
binary, same DBCs and a fresh database, it crashed **10 out of 10** starts, so the "3 crashes then
success" count is luck, not a fixed retry count. A start that survives can still have written into
unrelated heap memory.

## Evidence

Reproduction on the box (not Tower) with the exact live `worldserver` binary
(sha256 `d44a1a3f...e04ca`), the live server `dbc/` folder and a fresh local MySQL 8 with base schemas:

| TaxiPathNode.dbc used | Result |
|---|---|
| Live (Open Azeroth) | segfault in `LoadDBCStores` at the same instruction, 10/10 runs (gdb: `r8=0`, `r9=0`) |
| Stock | `Initialized 112 Data Stores`, 3/3 runs |
| Live with the 166 rows for paths 2000-2003 removed | `Initialized 112 Data Stores`, 3/3 runs |
| Model of the indexing built with AddressSanitizer, live DBCs | heap-buffer-overflow at `pathLength[entry->path]` |
| Same model with the fix below | ok, pathCount=2004, all 22,811 nodes placed |

## Fix

`phase3-custom-race-class/core-patch/azerothcore-taxi-pathnode-bounds.patch`:

1. Before sizing, raise `pathCount` to `max(path id in TaxiPathNode.dbc) + 1` when that is larger
   than `sTaxiPathStore.GetNumRows()`. Paths that exist only in TaxiPathNode.dbc get their own
   correctly sized node lists instead of writing out of bounds.
2. Defensive bounds check in the fill loop: skip (and log) any node whose path/index is outside the
   tables, so this class of bad DBC can never write out of bounds again.

`build/build-familyguild-phase3.sh` now applies this patch (step "3b", also with `--no-phase3`,
and skips it if already applied). It does not touch any file changed by the Phase 3 race/class patch.

No DBC or database change is needed. Keeping the Open Azeroth TaxiPathNode.dbc is fine.

## Deploy (only after David approves)

1. Merge this PR into `master`.
2. On Tower, in the Family Guild project folder, pull `master` and rebuild the worldserver image with
   `bash build/build-familyguild-phase3.sh` (optionally `--dry-run` first to confirm both patches apply).
3. Back up the databases, then recreate only `ac-worldserver` with the rebuilt `:familyguild-phase3` image.
4. Check `dmesg -T | grep worldserver` shows no new segfaults and the log shows
   `Initialized 112 Data Stores` and `WORLD: World Initialized` on the **first** start.
