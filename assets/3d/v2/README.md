# Tiny Kingdom Citizen Library v2 (isolated production revision)

The owner rejected the earlier 3D atlas's primitive, segmented styling. The existing 2D library and previous tested 3D pack remain unchanged. This new branch develops a shared sculpted chibi pipeline, with a more faithful reference silhouette and actual Blender/Godot assets.

![Actual sculpted peasant art iteration](previews/peasant_art_review.png)

- [Art bible](documentation/ART_BIBLE.md), [acceptance tracker](documentation/ACCEPTANCE.md), [provenance](documentation/PROVENANCE.md).
- [Editable skinned base with animator control rig](citizens/base_models/peasant_authoring.blend), [refined GLB](exports/glb/peasant_sculpt.glb).
- [25-role reusable wardrobe library](citizens/professions/README.md), [advanced 95-joint rig](rigs/humanoid/README.md), [221 motion definitions and 262 reusable Blender actions](animations/README.md).
- [LOD and actual CPU benchmark evidence](lod/benchmark_population.json). Standard and distant LOD preserve skins/morphs; full-detail 500 animated NPCs exceeded a 60FPS CPU budget in headless shared Linux host tests, no Android FPS claim.
- [Godot preview and runtime](exports/godot/), [configurable 3D sprite generation](tools/sprite_pipeline/README.md).

This is an asset project, not a Tiny Kingdom APK. Final reference quality, clothing/tool clipping under all animation combinations and physical device performance remain conditional on review and validation.

## Full catalogue checkpoint

[32 role/body GLBs](exports/glb/) · [265 actual shared runtime clips in seven category GLBs](animations/glb/) · [Complete model and clip manifest](citizens/asset_manifest.json) · [Three-angle review](previews/role_review/review_summary.json) · [Actual PBR models](previews/actual_pbr_material_study.png).

The same canonical 95-joint runtime skeleton supports all model variants. Use the shared Godot runtime and isolated preview prep script, not a separate model per wardrobe change.

### Standard/distant catalogue

All 32 model revisions include verified LOD1/2 at approximately 7.5k/2.2k triangles. [Exact LOD manifest and source hashes](lod/final_lod_manifest.json) · [Actual standard LOD contact sheet](lod/standard_catalogue_review.png). See the [runtime tests](exports/godot/tests/runtime_verification.json) and [CPU population benchmark evidence](tests/evidence/peasant_headless_billboard_mix.json); this is not an Android render benchmark.

**LOD3 coverage:** all 32 role/profile models have real 3D-rendered billboards, including a fully animated eight-direction peasant walk and 31 four-direction static role billboards. [Distant character overview](lod/static_billboard_overview.png). The configurable renderer creates animated replacements from any chosen role and clip; never substitute flat reference art.
