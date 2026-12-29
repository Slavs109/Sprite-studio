# Modular Knight V3 — female characters and nature classes

Expansion of the verified V2 rig; 22 complete presets, 210 selectable mesh parts, 76 original animation clips. Adds eight female loadouts, 11 face/hair variants (including helmet-fitting cropped styles), three new class families (druid, cleric, witch), and 79 new parts. V1/V2 presets remain available. This is a character asset expansion, not a combat-system or APK release.

| Class | Female preset | Gear |
|---|---|---|
| Knight | Dawnshield | Open crown, gold/silver armor, longsword, kite shield |
| Ranger | Briarshot | Dark ponytail, forest leathers, tracking crossbow |
| Mage | Starweaver | Silver hair under spellhat, star wand and astral tome |
| Barbarian | Wildheart | Braids, horn crown, battle axe and round shield |
| Druid | Grovekeeper | Copper braids, pointed ears, branch antlers, leaf robe and root staff |
| Druid | Moonbloom | Silver hair, pointed ears, lunar antler crown, crescent staff |
| Cleric | Dawnsage | Sun circlet, warm ceremonial robe, healing scepter and prayerbook |
| Witch | Hexweaver | Raven hair under violet hat, hex wand and hexbook |

Female-presenting faces are variations of the original stylized head and rig: softly narrowed jaw, finer brows, larger eyes, several new swept/curved hairstyles, integrated head weights. Druid ears are optional head variants. Armor coverage and proportions remain compatible with the same modular bodies. No character sex changes to the shared skeleton are required. New headgear, staffs, leaf ornaments and details are authored mesh geometry; original KayKit clothes are adapted/recolored with their original weights.

## Build and use

- Reproduce V2 using its documented V1 Blender/KayKit inputs, or obtain the V2 package. Set `KNIGHT_V2` to the V2 output directory with `ModularKnightV2.blend` and `equipment.json`; set `KNIGHT_OUT` to the new output directory. Run `blender -b -t 10 --python build.py` (tested Blender 4.3.2).
- Copy `ModularKnightV3.glb`, `ModularEquipment.gd`, and `equipment.json` into the Godot project together. Set controller initial_preset to e.g. `grovekeeper`, call `set_preset("dawnshield")` or equip a compatible part by slot. Closed helmets trim long hair to a compatible cropped variant; open crowns preserve long hairstyles. Hood rules and two-handed weapon rules remain in force. The GLB contains all meshes; without the controller it displays overlapping options.
- Run `python validate.py OUT_DIR` to check model structure. Copy the GLB, manifest, controller and `project.godot`, `test.gd` to a temporary project; run `godot --headless --editor --path PATH --import`, then `godot --headless --path PATH -s test.gd`.
- The Blender source begins with Grovekeeper visible and the studio camera. Preview PNGs are actual renders.

Provenance: original CC0 KayKit Adventurers 1.0 pinned to 672074b73ba276876a19e8816ecdc5241817ab47, as in V1/V2. V3 original geometry is made on top of that existing rig. No new external source dependencies.

## Validation and limitations

All presets and animation playback are checked headlessly in Godot 4.8. Eight new actual renders are reviewed; arbitrary cross-class combinations, hair movement simulation, every animation pose, exact two-handed grips and mobile performance are not visually certified. Long hair is head-weighted, not cloth-simulated. Druid healing, shapeshifting, summons, cleric magic and witch effects are gameplay work, not implemented by these models.

## Repository distribution

The repository includes a losslessly compressed `ModularKnightV3.glb.gz` (direct raw upload failed at this size). Run `python unpack.py` in this directory to extract the original GLB with SHA-256 verification. The downloadable armory ZIP includes the normal uncompressed GLB and the editable packed Blender file. No model geometry is lost by gzip.
