# Medieval paper-craft asset pack

70 separate drawings cut out of one generated atlas, 25 of them animated, with Godot resources and metadata. Version 1.0.0.

| Folder | What is in it |
| --- | --- |
| `<category>/<name>/` | Everything about one drawing, in the categories of [SPRITE_CATEGORIES.md](../SPRITE_CATEGORIES.md): `<name>.png` (transparent), `<name>.tres` (Godot `AtlasTexture`) and, for the 25 figures, `<name>_sheet.png` and `<name>_frames.tres` (Godot `SpriteFrames`) |
| `atlas/` | All still drawings on one 2048 x 1000 page, 4 empty pixels apart |
| `manifest.json` | Stable ID, category, tags, license, size, pivot, hitbox, footprint, atlas region, clips, timing, hit frame, head and hand points, checksum |
| `GAME_ASSETS.csv` | Origin of every file in the studio's format |
| `source/` | The original pack, untouched |
| `review/` | Pictures from the checks below |

16 characters, 10 animals (hen and chicks also on their own), 8 buildings, 10 props and plants, 14 pieces of equipment, 12 effects. Animation sheets have the rows idle (6 frames), walk (8) and action (8), in cells of 320 x 256 with the feet at 160, 240. Godot paths are relative: copy the whole pack anywhere into a project.

Everybody looks to the right. Pivots of figures and buildings are at the feet, those of equipment and effects in the middle. Use linear filtering without mipmaps.

## How it was made, and what that means

- `tools/medieval_paper_craft/build.py` rebuilds every file from `source/`; the same input gives the same bytes. Install its `requirements-art.txt` first.
- The original atlas is opaque: its checkerboard is painted. It was removed from the outside in, the gaps inside drawings were listed by hand, and edge pixels were un-mixed from the white behind them. The 42 draft crops in `source/sprites` had cut-off edges, scraps of their neighbors and white left in the gaps, so all were cut again from the atlas.
- **Only the knight's attack is painted frame by frame**, lifted out of `source/previews/knight_attack.gif`. Of its nine frames, one is left out (no sword, and a second shield), the second shield was removed from another, and in two the blade that melted into a flash was replaced. The GIF was 256-color and is the softest art in the pack.
- All other clips bend and turn the one drawing there is: steps are small, faces do not change, and the archer has no real draw of the bow. Behind the orc's axe and the skeleton's sword the body is filled in with flat shapes.

Measured against [ANIMATION_LIBRARY.md](ANIMATION_LIBRARY.md), idle, walk and one action per figure are here. Run, hurt, defeat, interact and the second and third special moves are not. The six sheets in [expansion](expansion/README.md) were not part of this work.

## Mandatory asset-validation checklist

Complete before marking any asset game-ready or merging its integration. Record evidence, tester, engine version, and commit SHA; unchecked items are blockers unless explicitly waived with rationale.

- [ ] Source provenance, reuse rights and license recorded; originals retained. *Originals and origin are recorded. Open: the owner should name the image generator, so its terms can be noted.*
- [x] Every expected asset exists, has a unique stable ID and consistent filename; manifest paths resolve with exact case.
- [x] PNG files decode, use RGBA where transparency is required, and have no baked checkerboard, stray pixels, halos, clipping or neighboring sprite bleed.
- [ ] Sprite bounds, padding, scale, orientation, palette, lighting and outline match the approved art style; inspect at native and in-game sizes. *Inspected at both sizes. Open: the owner has not approved the style.*
- [x] Atlas regions are non-overlapping and within texture bounds; padding/extrusion prevents filtering bleed.
- [x] Character pivots and foot anchors remain consistent across frames; buildings and props align to the game grid.
- [x] Animation frame order, dimensions, timing, loop behavior, transitions and attack/hit events are verified; no jitter or unintended jumps.
- [x] Engine import settings, texture filtering, compression, resource references and collision/hitbox alignment are verified in the target game.
- [x] Representative assets render correctly in a playable scene at target resolutions; verify layering, camera scaling and effects.
- [ ] Automated asset checks and game build pass; record performance/memory observations on target hardware where applicable. *Checks, game build and Android 15 emulator run pass. Open: speed on a real phone.*
- [x] Binary assets, metadata, source references and validation evidence are committed; verify repository paths and commit link.

### Validation record

Status: **Verified on Linux and on an Android 15 emulator; not on a phone, and not yet approved by the owner.**

| | |
| --- | --- |
| Pack | 1.0.0 |
| Date, reviewer | 2026-12-25, Claude (one agent; pictures were looked at, no second reviewer) |
| Engine | Godot 4.5.1 stable, Compatibility renderer, software rendering |
| Game | Tiny Kingdom, branch `godot-rebuild`, the commit that adds `godot/papercraft.gd` |
| Pack tests | `python -m unittest test_paper_craft`: 11 tests pass. They use Pillow only and share no code with the builder: solid pixels are compared with the original atlas, and every dark pixel of the atlas has to belong to exactly one drawing. Putting a draft crop back makes six of them fail |
| Engine tests | `G=/path/to/godot bash tools/medieval_paper_craft/godot_check.sh`: 70 drawings and 75 clips load at two folder depths, 0 failed (`review/godot-gallery.jpg`) |
| Game tests | Full suite passes, with 10,326 new checks in `godot/tests/paper.gd` (`review/tiny-kingdom.jpg`) |
| Android | [Run 51789821999](https://github.com/Slavs109/tiny-kingdom/actions/runs/51789821999), commit 8c9ab52: the style is switched on by touch, a town and a fight are played in it, and it is kept after a restart (`review/tiny-kingdom-android.jpg`) |
| Memory | In the game about 14 MB of graphics memory for the shared page and up to 4 MB per figure on screen, calculated from texture sizes and not measured on a phone |
