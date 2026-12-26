# Universal humanoid rig v2

Editable control rig: [citizen_advanced_control_rig.blend](citizen_advanced_control_rig.blend).
Neutral bind positions, hierarchy, sockets, controls and LOD maps: [citizen_advanced_rig.json](citizen_advanced_rig.json).
Generated/developed in Blender 4.3.2; new native Blender/python tooling, no third-party rig add-ons or model licenses. It reuses the original Sprite Studio citizen skeleton hierarchy from *rig-preview/addons/sprite_rigs/data/skeletons.json* plus the existing tool/offhand/nock joints.

- **95 runtime joints**, 82 weight-capable deformation bones and 13 explicit attachment/socket joints. 8 authoring IK targets and poles bring the editable rig to 103 bones. Extra articulations include arm/leg twist, finger base/tip, thumb tip, lip, cheek, eyelid, hair side/tip and cape edge. Socket bones deliberately have Blender's deform flag so an unweighted socket survives GLB export with deformation-bones-only enabled; they should not receive nearest-joint skin assignments.
- Native Blender IK constraints for two-segment hands and feet with four independently driven FK/IK sliders at **root** (custom properties ik_arm_l, ik_arm_r, ik_leg_l, ik_leg_r). Targets are blue/green wire widgets and poles diamonds. Start at 0 for authored FK animation; use the helper to match and switch (0 FK, 1 IK). IK uses non-stretch chains and joint limits. Authoring controls are not runtime Godot IK; actual environmental floor and tool contact must set target transforms in the game.
- Eight distributed twist joints use longitudinal rotation of the next canonical joint. Face, hair, capes and clothing joints may be weighted by artists; authored pose curves and skin influence are necessary for visible secondary motion.
- Skinning helper supports per-vertex explicit weights, manual overrides, optional nearest-segment weighting restricted to anatomically appropriate candidate bones, four-influence normalization, and armature volume preserving. Corrective shape-key helper takes actual mesh-specific artist deltas with optional driver; it does not invent correctives for unknown topology.
- LOD1 creates 53 runtime joints and LOD2 33, preserving remaining global bind transforms, and can remap duplicate skins to retained ancestors. LOD3 must use actual rendered billboard/impostor assets; no skeleton. Remapping skin does not decimate geometry; mesh optimization is separate.

## Usage

```python
import sys
sys.path.insert(0, "/path/to/assets/3d/v2/rigs/humanoid")
import advanced_rig
rig = advanced_rig.build_rig("Citizen", collection, controls=False)
# Optional width, height, and actual artist bind positions:
# proportions={"width":1.0, "height":1.0, "layout":{"head":(head,tail), ...}}
# Existing mesh modifier binding / actions retained; safe and idempotent:
advanced_rig.attach_controls(rig)
advanced_rig.set_ik(rig, "arm_l", 1.0, match=True)
advanced_rig.place_ik_target(rig, "arm_l", equipment_grip_world_position)
advanced_rig.set_ik(rig, "arm_l", 0.0, match=True)
# Existing 2D source FK channel names also have the unchanged canonical hierarchy.
```

To bake a Blender authoring action with real constraints, create an independent runtime rig with the same bind positions (`controls=False`), select the desired source action, call `bake_runtime_action(authoring, runtime, "clip_name", range(start, end+1))`, and export only runtime armature + bound meshes. For the ordinary v1 authored FK channel retarget, build the runtime rig directly. Use native Blender GLB export with `export_def_bones=True`, animation sampling, and an explicit selected runtime scene. Do not include unbaked authoring controls or merely export constraints expecting Godot to reconstruct them.

### Automated rig-only gate

```sh
bash assets/3d/v2/tests/check_advanced_rig.sh
```

Blender proof and imported Godot verification in [technical_validation.json](technical_validation.json). Native constraints reached all four targets within 0.012 mm on a test fixture; switch and bake residuals are recorded. The actual six-vertex skin moved under FK and its authored correctives responded to the angle driver; adding controls to an already bound animated rig changed no evaluated vertex positions. GLB has 95 skin joints and unique target channels, no authoring controls. Godot imported and moved the forearm on playback. Optional Draco is unavailable in the supplied Blender build, so validation used a standard uncompressed GLB.

These are **rig technical tests**, not claims that every character mesh meets the reference, that all clothing fits every build, or that a physical Android device has met frame-rate targets. The artistic meshes and gameplay layering need their own regression/visual review. No third-party assets bundled by this module.

### Final sculpt validation

For the final peasant sculpt/export, the separate [skin binding report](sculpt_binding_validation.json) and [auxiliary articulation and morph report](final_sculpt_rig_validation.json) were generated from actual exported GLB and editable BLEND bytes. The latter records their SHA-256 identities and actual evaluated movement for seven auxiliary joints, four facial morphs, and three body morphs across five affected modules; reopens the skinned 103-joint authoring model and tests all four IK targets again after the custom bind-position changes. Boots intentionally retain their dimensions under torso morphs. This evidence establishes the technical rig behavior of that sculpt without making a visual or global clipping claim. Reproduce:

```sh
blender -b --factory-startup --python-exit-code 1 --python assets/3d/v2/tests/check_sculpt_binding.py -- MODEL.glb REPORT.json
blender -b --factory-startup --python-exit-code 1 --python assets/3d/v2/tests/check_final_sculpt_rig.py -- MODEL.glb AUTHORING.blend REPORT.json
```
