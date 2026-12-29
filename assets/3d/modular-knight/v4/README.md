# Modular Knight V4 — feminine sculpt revision

Actual revised editable meshes for Dawnshield, Briarshot, Starweaver, Wildheart, Grovekeeper, Moonbloom, Dawnsage and Hexweaver. All 11 female head variants use new rounded face geometry, smaller integrated nose, almond-shaped eyes, iris, lashes, eyebrows, sculpted lips, ear geometry and vertex-tinted skin. Eight female outfits were tailored around the waist and hips with tapered limbs, retaining the original bone centers. Male geometry and equipment inventory are unchanged from V3.

- 22 presets, 210 equipment mesh nodes, 41 joints, 76 original animation clips.
- Female presets have approximately 10,100–10,600 triangles, versus 4,500–5,800 for existing male presets. This is a higher-detail prototype, not a measured mobile performance target.
- Uses the V3 slot controller, helmet hair-fit logic and two-handed rules.
- Build from the V3 packed Blender scene and equipment.json: set KNIGHT_V3 to the V3 output directory, KNIGHT_OUT to a clean output directory, then run `blender -b -t 10 --python refine.py`. Actual renders are output; PILOT_ONLY=1 renders only two examples without exporting.
- Run `python unpack.py` to recover the full GLB and verify SHA-256; copy GLB, equipment.json, ModularEquipment.gd together into Godot. Use the existing V3 controller. Blender scene begins in Grovekeeper idle pose.
- `python validate.py OUT_DIR` checks geometry, joint count, animations, slot catalog and female color/skin attributes. Godot test scene follows V3 regression suite. Base source remains the pinned CC0 KayKit rig described in V1–V3; no additional external asset dependencies.

Limitations: head geometry is head-weighted; no facial expression rig or hair physics introduced. Existing animation clips, arbitrary equipment mixes and mobile runtime performance require visual/game-device testing; the present headless test does not establish all-pose visual fit. Existing male face/body assets remain unmodified.
