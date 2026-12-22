# Overlord / Adventurers' Guild Features

**Status:** Ready on PR branch (not yet applied to Tower).

This feature pack brings the Overlord / D&D 3.5e-inspired **Adventurers' Guild** to Azeroth while keeping David's **Private Family Guild Hall** completely separate from the public city branches.

---

## 1. Four Base Adventurer Archetypes

Each character tracks a Base Archetype aligned with one native 3.3.5a resource bar (for future classless / Overlord progression) and integrated with the 7-level Magic Tiers ladder:

| Archetype | Native 3.3.5a Resource | Default Classes (all 15 Family Guild classes) |
|---|---|---|
| **Mystic** | Mana | Mage, Priest, Warlock, Druid, Shaman, Paladin, Hunter, Runecaster (10), Bard (12), Necromancer (14) |
| **Vanguard** | Rage | Warrior (1), Barbarian (15) |
| **Skirmisher** | Energy | Rogue (4), Monk (13) |
| **Runeblade** | Runes & Runic Power | Death Knight (6) |

- Stored in `acore_characters.fg_character_archetype` (auto-defaults on first login).
- Commands: `#archetype`, `#archetype list`, `#archetype set <mystic|vanguard|skirmisher|runeblade>`, `#archetype reset`.
- Players can also switch anytime via any **Adventurers' Guild Receptionist** (`901101`) or **Master Kaelen** (`901205`) in the Private Family Guild Hall.

---

## 2. Public Adventurers' Guild City Branches

Every major capital hosts a public 4-NPC Adventurers' Guild branch inside an existing hall/building:

- **`901101` Adventurers' Guild Receptionist** `<Adventurers' Guild>` — Plate inspection/replacement, Archetype selection, city directory, and repeatable Guild Bounties (`901310`–`901313`).
- **`901102` Adventurers' Guild Rank Examiner** `<Plate Promotions>` — Full 8-rank Plate promotions (Copper → Adamantite).
- **`901103` Adventurers' Guild Quartermaster** `<Adventurers' Guild Supplies>` — Mirrors Bryn Ledger's (`900012`) plate gear + repair & supplies.
- **`901104` Adventurers' Guild Tier Archivist** `<Arcane & Martial Lore>` — Castable Magic Tier check & Earned spell training.

### Verified Open Azeroth Alpha 5-Safe Capital Locations (Maps 0 / 1 / 530 / 571)

| Capital | Map | Dedicated Building / Area | Spawn GUIDs |
|---|---:|---|---|
| **Stormwind City** | 0 | Visitor's Center (Trade District) | `9010101`–`9010104` |
| **Ironforge** | 0 | Hall of Explorers | `9010105`–`9010108` |
| **Darnassus** | 1 | Tradesmen's Terrace Hall | `9010109`–`9010112` |
| **Orgrimmar** | 1 | Hall of the Brave (Valley of Strength) | `9010113`–`9010116` |
| **Thunder Bluff** | 1 | Lower Rise Central Hall | `9010117`–`9010120` |
| **Undercity** | 0 | Trade Quarter Inner Ring | `9010121`–`9010124` |
| **Shattrath City** | 530 | Terrace of Light | `9010125`–`9010128` |
| **Dalaran** | 571 | Legerdemain Lounge (Adventurers' Guild HQ) | `9010129`–`9010132` |

> **Open Azeroth Alpha 5 Note (Silvermoon City & The Exodar):** Open Azeroth moves Quel'Thalas onto Map 0 and Azuremyst onto Map 1, which changes their world coordinates from stock Map 530. To avoid spawning NPCs in empty void, Silvermoon and Exodar are intentionally left out of the default spawn SQL until their live Map 0/1 interior coordinates are captured in-game with `.gps`.

---

## 3. Adventurer Plate Item, 8-Rank Ladder & AIO Badge Hook

- **Item `901001` — Adventurer Plate** (Soulbound, `BagFamily = 256` so it fits in the **Keyring** or any regular bag).
- Right-clicking the Plate (or typing `#plate`) displays:
  - Current **Adventurer Rank** (1–8) & **Bounties Completed**
  - Current **Base Archetype** & Resource Bar
  - Current **Castable Magic Tier** (from `FG_Tiers`) & next tier level
- **8-Rank Ladder:**

| # | Rank | Min Level | Promotion Quest | Alt. Bounty Requirement |
|---:|---|---:|---:|---:|
| 1 | Copper | 1 | — | 0 |
| 2 | Iron | 10 | `900101` | 1 |
| 3 | Silver | 20 | `900102` | 2 |
| 4 | Gold | 30 | `900104` | 3 |
| 5 | Platinum | 45 | `901301` | 5 |
| 6 | Mithril | 60 | `901302` | 7 |
| 7 | Orichalcum | 75 | `901303` | 10 |
| 8 | Adamantite | 90 | `901304` | 12 |

- **Repeatable Bounties (`901310`–`901313`):** Copper (4 Linen Cloth), Iron (6 Wool Cloth), Silver (8 Silk Cloth), and Gold (8 Runecloth) contracts available from any city branch Receptionist (`901101`).
- **AIO Client UI Hook:**
  - Server Lua exposes `FG_GetPlayerPlateInfo(player)` and `FG_PushPlateBadge(player)`.
  - When AIO is installed, the server pushes `AIO.Handle(player, "FG_PlateBadge", "Update", info)` on login, level-up, rank promotion, archetype change, and Plate inspection, and answers client `FG_PlateBadge.Request` calls.

---

## 4. Separate Private Family Guild Hall ("The Family Sanctum")

Strictly separate from the public city branches! Located on the private GM Island Sanctum (`Map 1, 16222.1, 16252.1, 12.59`, configurable in `scripts/lua/familyguild/fg_guild_hall.lua`).

- **Access:** Right-click **`901002` Family Guild Hall Signet** (auto-granted on login, keyring-compatible) or type `#guildhall`.
- **Return to Previous Location:** Right-click the Signet again while inside, type `#guildhall return`, or speak with **Steward Aldous**. Previous coordinates are persisted in `acore_characters.fg_guildhall_return`.
- **Private Sanctuary Staff & Furnishings:**
  - `901201` **Steward Aldous** `<Family Guild Steward>` — Return portal, full heal/mana rest, capital portals, Signet/Plate replacement.
  - `901202` **Vaultkeeper Maren** `<Family Guild Banker>` — Personal bank access.
  - `901203` **Purveyor Orin** `<Family Guild Provisions>` — Repair & household provisions vendor.
  - `901204` **Seamstress Lyra** `<Wardrobe & Transmog Attendant>` — Transmog placeholder ready for `mod-transmog`.
  - `901205` **Master Kaelen** `<Sanctuary Arms & Arcane Trainer>` — Private Archetype & Magic Tier trainer.
  - GameObjects: **Guild Vault** (`187295`, guid `9010251`) and **Mailbox** (`142094`, guid `9010252`).

---

## 5. Apply, Rollback & Verification

### Apply Order (when deploying to Tower)
1. **Characters DB (`acore_characters`):**
   - `sql/overlord-guild/10_characters_overlord_guild.sql`
2. **World DB (`acore_world`):**
   - `sql/overlord-guild/20_world_adventurers_guild_items_npcs.sql`
   - `sql/overlord-guild/30_world_adventurer_ranks_and_bounties.sql`
   - `sql/overlord-guild/40_world_private_guild_hall.sql`
3. **Lua Scripts:** Copy `scripts/lua/familyguild/fg_archetypes.lua`, `fg_adventurers_guild.lua`, `fg_guild_hall.lua`, and updated `fg_plates.lua` into the server's `lua_scripts/` directory and restart `ac-worldserver`.

### Rollback Order
1. `sql/overlord-guild/90_rollback_world_overlord_guild.sql` on `acore_world`
2. `sql/overlord-guild/91_rollback_characters_overlord_guild.sql` on `acore_characters`

### Local Validation
```bash
luac -p scripts/lua/familyguild/*.lua
lua tests/overlord_guild_sim.lua
lua tests/magic_tiers_7level_sim.lua
python3 tests/test_overlord_guild_sql.py
```
