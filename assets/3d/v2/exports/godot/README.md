# Tiny Kingdom reusable Godot citizen runtime

This addon is independent of the original 2D art and runs with actual skinned GLBs from Sprite Studio. It does not replace a model merely to change clothes. Production games should import GLBs as PackedScenes, then instantiate the same `citizen.tscn` controller for each citizen.

## Open the workshop or generate role scenes

From this directory, using Godot 4 installed as `godot`:

```sh
# Isolated preview with actual role GLBs and all currently exported category libraries.
# Adjust paths to the final generated asset locations.
python prepare_preview.py \
  --destination /tmp/tiny-citizen-preview \
  --models ../glb \
  --shared-dir ../../animations/glb \
  --motion-manifest ../../animations/motion_manifest.json \
  --lod-dir ../../lod
godot --editor --path /tmp/tiny-citizen-preview --import
godot --path /tmp/tiny-citizen-preview
```

Repeat `--shared path.glb` instead of `--shared-dir` to choose specific category files. The preparation utility copies existing real assets into the **external** preview folder, including normalised LOD3 sprite metadata and PNG pages when available. It generates a real `.tres` definition and `.tscn` per role. No duplicate GLB copies are committed to the repository. In the workshop, select a citizen, play full-body/upper-body/face animations, orbit or zoom, walk while gesturing, change tint, swap a named module from a donor and use the shared stocky-body morph. LOD preview controls evaluation rate and any supplied lower-resolution assets.

For a quick workshop without a generated project, run `godot --path . -- --models /path/to/glb --library /path/to/category1.glb --library /path/to/category2.glb`. This imports GLBs from files at runtime for desktop preview only.

For an existing Tiny Kingdom project:

```sh
python generate_definitions.py --project /path/to/game/GodotProject \
  --models /path/to/role-glbs --shared-dir /path/to/category-glbs \
  --motion-manifest /path/to/motion_manifest.json --copy-models --install-addon
```

Generated `res://citizens/scenes/*.tscn` references `res://citizens/definitions/*.tres`. The generator calculates a bounded character collision size from the model and never silently overwrites conflicting assets or scripts. Include the motion and billboard JSON metadata and source PNGs in Android export filters if Godot does not import them by default.

## AI/runtime API

```gdscript
var citizen: TinyCitizen = preload("res://citizens/scenes/farmer.tscn").instantiate()
add_child(citizen)
citizen.move_to(Vector3(5, 0, 8))
await citizen.arrived
citizen.change_profession(&"farmer", &"harvest")
citizen.work()
citizen.animation_event.connect(func(clip, event_name, phase):
    if clip == &"harvest" and event_name == &"hit":
        # Commit the simulation's crop operation in your game, not in the renderer.
        pass
)
citizen.cancel_action()
citizen.set_move(Vector2(0, 1))
citizen.play_action(&"talk", true)   # upper-body masked overlay while walking
citizen.play_expression(&"face_happy")
citizen.set_look_target(Vector3(1, 1.4, 1))
citizen.turn_to_direction(Vector3(1, 0, 0))
```

- One `CharacterBody3D` and `NavigationAgent3D` per actor. Navigation routes through a baked NavigationRegion3D, with direct steering when no region is configured. Accelerated/decelerated movement, smoothed facing/turn-in-place and gravity.
- Real `AnimationPlayer` source, `AnimationTree` state machine with alternating crossfaded full-body states, BlendSpace1D speed and BlendSpace2D directional locomotion (including diagonals when authored), stride-rate TimeScale and independently masked upper-body/facial OneShots. Procedural head look, blink and subtle lean are applied after animation.
- `TinyCitizenDefinition.animation_source_scenes` accepts a list of compatible motion sources. Their named skeletal animation tracks are copied once and remapped to the current rig path; imported animation libraries are reused by PackedScene instances. Local occupational clips take priority over shared duplicates. `animation_source_glbs` is a desktop preview alternative (file import, not recommended per actor on Android). A single source is supported for compatibility.
- `play_root_motion_action(&"walk")` explicitly selects `walk_root` if present. The root track is extracted; horizontal trajectory and yaw are consumed by CharacterBody3D. Without an authored `_root` variant, use in-place motion + `set_move`. Do not label in-place locomotion a baked world trajectory.
- Event markers read the normalized motion manifest: single hit/events and emit start/end. Game code subscribes to `animation_event`; no damage, inventory or world changes are imposed by the addon.
- `equip(&"right_hand", item_scene)` uses BoneAttachment3D. Other sockets: left_hand, head, back, chest, waist, hip_l/r, shoulder_l/r. The equipment's local coordinates determine alignment; optional per-slot Transform3D offsets are available. If right-hand equipment includes a Node3D named `GripLeft` or `grip_left`, the offhand uses two-bone IK to follow it, or call `set_two_hand_grip(target, weight)` directly. Use weights 0–1 to blend FK/IK.
- Runtime foot solver raycasts floor/terrain, uses contact anchors during apparent stance, adjusts foot angle to the ground normal and has reach/angle clamps. This is a basic procedural placement system, not proof of clip-by-clip no-slip or no-clipping animation.
- `set_tint(&"vest", color)`, `set_module_visible(slot, bool)`, `replace_module(slot, donor_scene)` and `remove_module(slot)` retain the authoritative skeleton and action state. Donor rest hierarchy must match exactly; any valid named skinned module can be installed (including previously absent slots). Blendshape values are synchronized across all compatible body and garment meshes and retained when installing a new module. Use `TinyCitizenAppearance` Resource for per-citizen profession, module donors, gear, morph, tint and visibility overrides. For very different age proportions, use the appropriate base model and rig; do not transfer incompatible clothing blindly.

## LOD and performance

`TinyCitizenDefinition.lod1_scene` / `lod2_scene` remap compatible lower-triangle MeshInstance3D skins to the live skeleton. LOD3 uses the actual atlas JSON (page/frame rectangles, authored pivot, timing, direction), switching to the nearest available camera direction; alternatively set a static `billboard_texture`. The master geometry is hidden when a lower LOD is rendered. If no authored lower mesh exists, the master remains visible and animation update throttling still operates. Distances and hysteresis are configurable. Every actor updates at LOD0; LOD1/2/3 target 30/15/6 Hz with stable per-actor staggering and distant IK disabled.

Changing clothes, colors, visibility or body morph invalidates pre-baked lower meshes and sprite atlases, so the new appearance cannot silently show incorrect old clothing. Supply regenerated compatible LODs or keep throttled master geometry. The runtime does not attempt runtime remeshing or to generate new sprites on Android.

## Reproducible headless tests

```sh
tests/run_runtime_test.sh /path/to/peasant_sculpt.glb /path/to/farmer_sculpt.glb 9
godot --headless --path . --script tests/catalog_test.gd -- /path/to/role-glbs - /path/to/motion_manifest.json
godot --headless --path . --script tests/shared_motion_test.gd -- ../glb/peasant_sculpt.glb 265 ../../animations/glb/*.glb
godot --headless --path . --script tests/all_clips_test.gd -- ../glb/peasant_sculpt.glb 265 ../../animations/glb/*.glb
godot --headless --path . --script tests/navigation_test.gd
godot --headless --path . --script tests/lod_test.gd -- /path/to/peasant_lod0.glb /path/to/peasant_lod1.glb /path/to/peasant_lod2.glb /path/to/peasant_lod3.json
python tests/run_crowd_benchmarks.py /path/to/peasant_sculpt.glb --frames 60 --output /tmp/runtime-benchmark.json
```

Local verification was Godot **4.8 headless**, not an Android installation. The addon uses Godot 4.3-era features where available; named blend points use a runtime signature check for later versions. Godot 4.3 execution is not verified here. Final exact v2 exports: 52/52 detailed peasant/farmer checks, 32 role/variant imports with all seven shared libraries (minimum 265 available clips each) and observed occupational motion, 265/265 imported clips changed actual skeleton or shape poses during direct Godot AnimationPlayer sampling, 46/46 final LOD+appearance checks using the exact peasant LOD meshes and billboard pages, a route with a real NavigationRegion3D around an obstacle, and generated 32-role workshop project import/startup without errors. An exported walk_root variant produced 0.126416 m forward movement in the sample. See tests/runtime_verification.json for evidence and source hashes. No physical-device performance, UI visual review, universal clothing collision, or guaranteed perfect two-handed/terrain contact is claimed. See `tests/runtime_cpu_benchmark.json` for the measured host CPU-only crowd report. It uses a 95-joint, 11-clip pre-refinement role candidate with the same runtime; it excludes rendering, physics/nav and full animated billboard draw costs and is not a final-device benchmark.
