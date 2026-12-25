# Medieval paper-craft asset pack

Original generated medieval atlas and nine-frame knight attack preview. Binary source files must be imported from the accompanying asset ZIP; this manifest does not imply they are present yet.

Import PNG sprites as alpha textures, use bottom-center pivots for characters and buildings, and keep the GIF as a visual reference rather than an in-engine animation. Validate sprite boundaries and alpha edges before release. Reuse across Tiny Kingdom and other compatible games.


## Mandatory asset-validation checklist

Complete before marking any asset game-ready or merging its integration. Record evidence, tester, engine version, and commit SHA; unchecked items are blockers unless explicitly waived with rationale.

- [ ] Source provenance, reuse rights and license recorded; originals retained.
- [ ] Every expected asset exists, has a unique stable ID and consistent filename; manifest paths resolve with exact case.
- [ ] PNG files decode, use RGBA where transparency is required, and have no baked checkerboard, stray pixels, halos, clipping or neighboring sprite bleed.
- [ ] Sprite bounds, padding, scale, orientation, palette, lighting and outline match the approved art style; inspect at native and in-game sizes.
- [ ] Atlas regions are non-overlapping and within texture bounds; padding/extrusion prevents filtering bleed.
- [ ] Character pivots and foot anchors remain consistent across frames; buildings and props align to the game grid.
- [ ] Animation frame order, dimensions, timing, loop behavior, transitions and attack/hit events are verified; no jitter or unintended jumps.
- [ ] Engine import settings, texture filtering, compression, resource references and collision/hitbox alignment are verified in the target game.
- [ ] Representative assets render correctly in a playable scene at target resolutions; verify layering, camera scaling and effects.
- [ ] Automated asset checks and game build pass; record performance/memory observations on target hardware where applicable.
- [ ] Binary assets, metadata, source references and validation evidence are committed; verify repository paths and commit link.

### Validation record

Status: **Pending — binary import and engine validation not yet verified.**

For each release record: asset pack version, game/engine version, tested commit, reviewer, date, automated check output, screenshots or animation capture, and unresolved defects/waivers. Do not mark checks complete without evidence.
