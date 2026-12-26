# Citizen library

Chibi medieval citizens built from code to follow `references/citizen_atlas.png`, on one shared skeleton,
with a Godot 4.5 runtime and 2D sprites rendered from the same models.

Look at `previews/compare_reference.png` first. See `VALIDATION.md` for what was checked and what falls short.

## What is here
| Path | Contents |
|---|---|
| `exports/glb/citizens_kit.glb` | Skeleton plus every module (heads, faces, hair, beards, hats, clothes, capes, accessories) |
| `exports/glb/professions/` | 36 ready citizens: 28 professions and 8 atlas citizens |
| `exports/glb/animations.glb` | All 185 clips on the shared skeleton |
| `exports/glb/items/` | 39 tools and weapons |
| `exports/godot/*.json` | Clips, expressions, citizen definitions |
| `lod/` | LOD1 and LOD2 GLB files, LOD3 8-direction billboards |
| `rigs/humanoid/citizen_animated.blend` | Peasant with every action |
| `rigs/control_rigs/citizen_control_rig.blend` | IK targets, poles and FK/IK switches |
| `animations/<category>/clips.json` | Clip list per category |
| `manifest.json` | Skeleton, characters, modules, triangle counts |
| `../2D/` | Sample sprite atlases and their JSON metadata |

## Godot
Open `3D/project.godot` in Godot 4.5 and run: pick a citizen, clip, expression and faction; W A S D walks,
Shift runs. To use it in a game, copy `exports/`, `lod/`, `textures/`, `manifest.json` and
`godot/addons/citizens` to the same paths under `res://`.

```gdscript
var c := Citizen.new()
c.profession = "blacksmith"
add_child(c)
c.move_to(Vector3(4, 0, 2))              # NavigationAgent3D when a navigation map exists, else straight
c.play_action("wave", "upper")           # legs keep walking
c.play_action("forge_hammer")            # whole body; stop_action() ends loops
c.set_expression("surprised")
c.look_at_point(player.global_position)
c.wear("Hat_crown"); c.equip("right", "sword")
c.set_body("child", "slim", true); c.set_faction("merchant")
c.lod_camera = camera                    # enables update throttling and the far billboard
```

`Citizen` has movement with acceleration, a synced directional blend space, one-shot and looping layers,
root motion for dodges and turns, blinking, head tracking, optional foot IK (`use_foot_ik`) and
`action_finished` / `arrived` signals. `CitizenData.random_definition(seed)` is deterministic.

## Rebuild
    pip install bpy numpy pillow
    GODOT=/path/to/godot 3D/tools/build_all.sh
    python -m unittest discover -s 3D/tests

`tools/models.py` shapes, `tools/characters.py` who wears what, `tools/rig.py` skeleton, `tools/anim.py`
clips, `tools/build.py` export, `tools/sprites.py` atlases (`--help` lists directions, frames, sizes, views),
`tools/render.py` previews. These are plain scripts, so Claude Code and Codex can both run them.
