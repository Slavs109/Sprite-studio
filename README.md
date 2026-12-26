# Sprite Studio
Local-first sprite production toolkit. Initial desktop MVP: import a sprite sheet, split frames, preview and export PNG frames and JSON. Optional local ComfyUI workflow submission. Python 3.11+, Pillow, Tkinter.

Install: `python -m pip install -r requirements.txt`
Run: `python studio.py`
Tests: `python -m unittest discover -v`

For AI generation, install ComfyUI separately, load a compatible model and export an API-format workflow. Submit that workflow using the desktop interface. Model weights and character assets are not bundled. Retrieve generated images from ComfyUI and import them into Studio. Only use assets you have permission to distribute.

Android companion, automatic identity locking, pose generation and signed releases are future milestones, not implemented in this MVP.

## Rig library
The people and animals of `assets/medieval-paper-craft` as separate transparent layers on skeletons, for Godot 4.5: 16 figures, 10 animals (dog, cat, cow, sheep, horse, rabbit, two birds, dragon, wolf) with 36 breeds, three ages and both sexes, 200 human layers and garments that fit any body, 30 hand tools, 38 human and 14 animal activities. Pictures: [docs/evidence](docs/evidence).

- `rig-preview/`: the demo. Open it in Godot 4.5.1 and press Play. Choose who, what they wear, hold and do; drag the feet or hands to see the IK, and switch on uneven ground, wind, bones and the crowd.
- `rig-preview/addons/sprite_rigs/`: the runtime. `node.gd` is a Node2D for a scene; `figure.gd` draws without nodes, for crowds. `bash tools/rigs/to_game.sh PATH/godot` copies it into a game.
- `tools/rigs/`: cuts the layers. `pip install -r tools/rigs/requirements.txt`, then `python tools/rigs/build.py`. The original pictures are only read.
- `bash tools/check.sh` runs the Godot checks, `python -m unittest test_rigs` those of the data.

## 3D citizen library

[45 modular skinned chibi models](assets/3d/README.md) with original editable Blender sources, 20 profession outfits, royalty and age/body presets, faction colors, expressions and 38 shared citizen clips (plus three aliases) per character. Browse the [rendered atlas](assets/3d/references/citizen_atlas_preview.png). The original 2D library is unchanged.

## Citizen library

`3D/` holds animated chibi citizens with a Godot runtime, `2D/` sprites rendered from them. Start at [3D/documentation](3D/documentation/README.md).
