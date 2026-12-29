# Modular Knight — armory expansion V2

Eight additional loadouts for the four original classes, on the existing KayKit-based modular rig. V1 files and the six original presets remain unchanged. V2 includes all 63 V1 parts plus 68 additions, for 131 independently selectable mesh parts and 14 complete loadouts (not 131 unique armor sets). It retains the 41-joint skeleton and 76 original animations.

| Class | Loadout | Equipment |
|---|---|---|
| Knight | Sunwarden | silver/gold armor, flanged mace, tower shield |
| Knight | Graveguard | dark metal armor, horned helm, two-handed greatblade |
| Ranger / rogue | Thornwatch | forest leathers, hunting crossbow |
| Ranger / rogue | Nightveil | hooded head, curved blade and parrying dagger |
| Mage | Frostweaver | frost robes, crystal staff |
| Mage | Emberbinder | ember robes, spellhat, ember wand and grimoire |
| Barbarian | Ironfang | fur/metal armor, warhammer and hide shield |
| Barbarian | Bloodoath | red armor, horned pelt helm, greataxe |

All sets include torso, arms, legs and cape; helmets/hoods where appropriate. New shoulder guards, badges, knee plates, horn details, blades, mace, hammer, gemstone weapons and materials are generated as actual meshes. Donor armor and equipment are not independently sculpted from scratch; they reuse and adapt the same CC0 KayKit pack. Original skin weights are retained; added details are weighted to appropriate bones. The generated objects are not a physics simulation of each fabric or armor piece.

## Reproduce
1. Build V1 using its pinned KayKit Adventurers pack and `../build.py`, or use its previously generated `ModularKnight.blend` and adjacent `equipment.json`.
2. Set `KNIGHT_V1` to that output directory, `KAYKIT_ROOT` to the KayKit Adventurers glTF directory (includes Rogue_Hooded.glb), and `KNIGHT_OUT` to the intended V2 output directory. Run `blender -b -t 10 --python expand.py`.
3. Use `ModularKnightV2.glb`, `equipment.json`, and `ModularEquipment.gd` together in Godot. The controller hides unrelated parts; opening the raw modular GLB by itself will show overlapping meshes. The Blender source is saved in a preview pose with Sunwarden visible. Use `set_preset("nightveil")` or `equip("main_hand", "Sunwarden_Flanged_Mace")`. Slot validation, helmet/hood compatibility and two-handed exclusivity are enforced. Original V1 presets are available.
4. To test, copy `project.godot`, `test.gd`, controller, manifest and GLB into a temporary project; `godot --headless --editor --path PATH --import`, then `godot --headless --path PATH -s test.gd`.

## Quality / limitations
Review atlas depicts the actual model renders. All 14 presets were checked for visible part counts, helmet/hood rules and two-handed handling in Godot 4.8. Arbitrary cross-class armor combinations, all animation poses, exact two-handed custom weapon grips and mobile performance are not yet visually certified. Gameplay balance, hitboxes and magical effects aren't part of this asset-only update. CC0 upstream KayKit Adventurers 1.0 at 672074b73ba276876a19e8816ecdc5241817ab47; retain source provenance in the manifest and original license.
