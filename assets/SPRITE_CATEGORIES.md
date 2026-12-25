# Shared sprite taxonomy

Use one primary category per asset. Cross-category discovery uses tags. Category IDs are stable.

| ID | Folder | Scope |
|---|---|---|
| 01 | characters | Royalty, heroes, villagers, workers |
| 02 | military | Knights, archers, infantry, cavalry |
| 03 | medical | Healers, doctors, medical tools, bandages |
| 04 | enemies | Goblins, orcs, skeletons, undead |
| 05 | bosses | Dragons, lich kings, giant monsters |
| 06 | animals | Pets, wildlife, livestock, mounts |
| 07 | buildings | Castles, houses, shops, hospitals |
| 08 | structures | Walls, gates, bridges, towers |
| 09 | terrain | Grass, dirt, stone, water, snow, lava |
| 10 | vegetation | Trees, bushes, flowers, crops |
| 11 | environment | Rocks, caves, waterfalls, ruins |
| 12 | props | Barrels, crates, furniture, banners |
| 13 | weapons | Swords, bows, axes, staffs |
| 14 | armor | Helmets, shields, clothing, accessories |
| 15 | tools | Pickaxes, hammers, farming equipment |
| 16 | resources | Wood, stone, ores, crystals, gold |
| 17 | consumables | Food, potions, medicine |
| 18 | vehicles | Wagons, carts, boats, siege engines |
| 19 | effects | Fire, magic, smoke, impacts, healing |
| 20 | ui | Buttons, icons, inventory, health bars |
| 21 | collectibles | Treasure, keys, artifacts, quest items |
| 22 | backgrounds | Landscapes, interiors, battle arenas |

## Layout and metadata

`assets/<pack>/<category>/<asset_id>/` with source atlases retained separately under `source/`. Use lowercase snake_case stable IDs. Store static images and animation sheets under the asset's folder. Animation states: idle, walk, run, attack, defend, cast, heal, hurt, death, interact, where applicable. Variants, factions, directions, seasons and damage states are metadata, not primary categories. Required metadata: ID, category, tags, source, license, dimensions, pivot, animation frame regions and timing where applicable, validation status. Medical buildings belong in buildings; medical consumables belong in consumables; use medical tags for discovery. Boss classification is reserved for designated boss assets. Apply the mandatory asset-validation checklist before release. Existing binaries have not been migrated by this documentation change.
