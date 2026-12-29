# Modular Knight / Dusk Knight — character prototype v1

The approved **visual reference** is the original KayKit Adventurers Knight, not the previous MakeHuman experiments. This pilot preserves the original silhouette, toy-like face, proportions, bones, weights and equipment attachment sockets. The Dusk Knight is the proposed dark-fantasy variation: forged blue-black steel, antique brass, wine-red textile, leather and chestnut hair. Visual approval of the new variation is pending; don't replace existing game models or mass-produce characters before that review.

## Provenance
KayKit Adventurers Character Pack 1.0, CC0, already pinned at 672074b73ba276876a19e8816ecdc5241817ab47 in `assets/3d/external/kaykit/adventurers`. Knight, Rogue, Mage and Barbarian are the four source GLBs. All donor skeleton rest transforms are verified against the Knight before merging. No proprietary game assets are required. Original models remain untouched.

## Build
Blender 4.3.2; from the Sprite-studio repository root:

```sh
git submodule update --init assets/3d/external/kaykit/adventurers
export KAYKIT_ROOT="$PWD/assets/3d/external/kaykit/adventurers/addons/kaykit_character_pack_adventures/Characters/gltf"
export KNIGHT_OUT="$PWD/assets/3d/modular-knight/generated"
blender -b -t 8 --python assets/3d/modular-knight/build.py
```

Outputs: `ModularKnight.glb` (all interchangeable parts, single skeleton), `DuskKnight.glb` (standalone default visible outfit; shares the animation data), `ModularKnight.blend` (packed source with studio lighting and default outfit), `equipment.json`, and four actual Blender PNG renders. The all-parts GLB intentionally requires the supplied runtime equipment controller; use DuskKnight.glb in generic GLB viewers. Default and donor armor pieces are alternative **skinned replacement meshes**, not physically overlapping layers. They are independent per torso, left/right arm, left/right leg, face/hair, headgear, cape and each hand.

The six presets are original knight, Dusk Knight, leather ranger, battle mage, axe guard and greatsword knight. Head variants preserve the same face and include original blond hair, full chestnut hair and cropped chestnut hair for close-fitting hats. Weapon choices include original and upgraded swords, shields, axes, crossbows, dagger, wand, staff and spellbooks. Two-handed weapons occupy both hands. No promise of universal fit for third-party gear.

## Godot integration
Copy `ModularEquipment.gd` and the generated `equipment.json` alongside each other. Include the JSON in exported non-resource files. Attach the script to a Node3D with a ModularKnight.glb scene instance as a child. Call `set_preset("dusk_knight")` or e.g. `equip("main_hand","1H_Axe")`; optional slots can be cleared with an empty string. The controller applies visibility atomically and enforces hand occupancy, required body slots and cropped hair for mage and barbarian hats. The original Knight visual is always available as a preset. Select the appropriate animation for the weapon class in game code; the equipment controller does not implement combat.

## Validation
Godot 4.8 headless import and runtime tests in test.gd; run by placing the GLB, controller and manifest alongside test.gd in a Godot project. Tests assert all six presets, actual visible mesh counts, gear slot restrictions, helmet hair fitting, two-handed rule and playback of six original clips. All 76 source animation names are preserved. Headless testing is not mobile performance profiling. Review each gear/animation combination for clipping before production and add more original hairstyles, armor geometry and material tiers after visual approval.

Verified on 2026-12-28: 63 mesh parts, one skin (41 joints), 76 animation clips, all six loadouts pass Godot visibility checks, and all listed runtime tests pass. The mage and barbarian hair clipping seen in the first render was corrected and the updated renders inspected. The supplied Blender source is editable; the dark variation changes material definition and hair styling rather than resculpting the original armor silhouette.

## Armory V2

[Eight additional loadouts, 131 modular parts and 76 original animations](v2/README.md). V1 remains available unchanged; use the V2 GLB, manifest and controller together for the expanded library.

## Female characters and nature classes V3

[Eight additional female characters, druids, cleric, witch, and 210 modular parts](v3/README.md). V3 includes all prior presets. Run the verified unpack script to obtain the compressed GLB and use the V3 manifest/controller together.

## Feminine sculpt V4

[Redesigned geometry on all eleven female heads and tailored eight female outfits](v4/README.md), preserving the existing weapons, equipment and animations.
