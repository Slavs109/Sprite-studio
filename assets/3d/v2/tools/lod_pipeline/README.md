# Character LOD and validation pipeline

Blender-driven asset reduction, not placeholder geometry. Keep the original
source in Blender and review each asset. Prefer editable .blend topology over
an already seam-split GLB: collapse decimation of imported GLB produced
undesirable faceting on cheeks, shoulders and clothing during visual review.

## Reproduce

From the v2 directory (tested Blender 4.3.2, Godot 4.8):

    blender -b --factory-startup --python-exit-code 1 --python tools/lod_pipeline/build_lods.py -- citizens/base_models/peasant_sculpt.blend --output /tmp/peasant_lods --lod1-triangles 7500 --lod2-triangles 2200 --min-clips 10
    python3 tests/validate_glb.py /tmp/peasant_lods/*lod[012].glb --min-joints 65 --max-joints 100 --min-clips 10 --report /tmp/qa.json
    python3 tests/test_validate_glb.py
    blender -b --factory-startup --python-exit-code 1 --python tools/lod_pipeline/render_comparison.py -- /tmp/lod_comparison.png /tmp/peasant_lods/*lod[012].glb
    blender -b --factory-startup --python-exit-code 1 --python tools/lod_pipeline/render_comparison.py -- /tmp/lod_morph.png /tmp/peasant_lods/*lod[012].glb --morph Body_Stocky=0.7 --morph Smile=0.8

LOD0 preserves original mesh topology; LOD1/2 each begin independently from
original, not progressively collapsed meshes. Triangle budgets are hard max
values, but choose standard budget after visual review. Small modular pieces
and face/hair get weighted allocation. Imported materials, UVs and skin groups
are retained, invalid mesh records repaired after decimation, and weights
normalized to the strongest four meaningful deform influences. Unweighted
vertices fail instead of receiving arbitrary bone assignments.

Shape key displacements transfer using original-basis surface triangles,
barycentric interpolation and original named keys, relative relationships,
limits and masks. Transfer distance is recorded per mesh. Complex shape-key
drivers/NLA graphs require topology-authored LOD or explicitly authorized
removal. Normal outputs preserve morph names, animation clip names and
timing. Every output is structurally validated for finite mesh/morph data,
normalized weights, valid joints, normals, UVs, embedded texture/material data
and animation channels/key timestamps. Geometry-only option is for a separate
shared animation library, not an animation-completeness pass. Automatic UV
generation is opt-in legacy vertex-color only, not a substitute for textured
asset UV authoring.

## Real LOD3 billboard

Use the sibling Blender 3D-to-2D atlas renderer with transparent PNGs,
clip timing, directions, per-frame rectangles, pivots and source SHA.

    blender -b --factory-startup --python-exit-code 1 --python tools/lod_pipeline/build_lods.py -- citizens/base_models/peasant_sculpt.blend --output /tmp/peasant_lods --billboard-only --billboard-metadata /tmp/actual_walk_atlas/atlas.json
    bash tests/test_billboard.sh /tmp/peasant_lods/peasant_sculpt_lod3.json

Adapter verifies real PNG hashes, transparency/visible coverage, frame bounds
and timing, then copies pages and normalizes page/frame mappings. Canonical
runtime helper: exports/godot/addons/tiny_citizen/citizen_billboard.gd
(Sprite3D). Actual atlas region animation, direction groups and authored feet
pivots. World pixel size derived from source camera scale. Share texture
resources, hide skinned meshes at LOD3 and stagger animation updates.
Only rendered clips are available as billboards, i.e. a walk atlas does not
contain arbitrary occupational/combat motions.

## Population workloads, not rendered FPS

    bash tests/test_lod_morphs.sh /tmp/peasant_lods/*lod[012].glb
    bash tests/benchmark_population.sh /tmp/peasant_lods/peasant_sculpt_lod0.glb /tmp/peasant_benchmark.json /tmp/peasant_lods/peasant_sculpt_lod1.glb /tmp/peasant_lods/peasant_sculpt_lod2.glb --counts=25,100,250,500 --frames=80 --warmup=16
    bash tests/benchmark_population.sh /tmp/peasant_lods/peasant_sculpt_lod0.glb /tmp/peasant_mixed_benchmark.json /tmp/peasant_lods/peasant_sculpt_lod1.glb /tmp/peasant_lods/peasant_sculpt_lod2.glb --mode=billboard_mix --billboard=/tmp/peasant_lods/peasant_sculpt_lod3.json

Actual imported Godot scenes are instantiated, seeded across available real
clips, manually advanced, forced to calculate skeleton poses, and sampled.
Full baseline compares per-step animation with 1/2/4-step staggered updates
(roughly 25% close, 25% medium, 50% distant). Optional 1/2/4/8-step mix includes
25% real shared-atlas Sprite3D billboards. Measurements exclude rendering,
physics, AI, navigation and gameplay. Reports median/P95/P99 and min/max
animation update costs, instantiation wall time, update counts, engine memory,
POSIX whole-process peak RSS and checksums. Do not infer Android/GPU/thermal
or rendered frame rates from headless timing.

### Current measured evidence (corrected base, not entire catalogue)

- 21,818 close-up / 7,494 standard / 2,194 distant triangles, 95 skin joints,
  10 preview actions and all 22 named morphs per tier.
- Godot imported all three tiers and updated all 22 shape weights at runtime.
  Comparative rest and Body_Stocky=.7 + Smile=.8 renders reviewed: standard
  retains rounded silhouette, distant loses fine contour details.
- 25/100/250/500 actual CPU animation populations; full 500 cost exceeded
  60Hz CPU budget. Staggered animation reduces cost, but GPU/AI need additional
  headroom. No physical-device or universal speed target is claimed.
- Actual transparent 8-direction walk atlas with 64 frames and 2 pages is
  LOD3, tested in Godot Sprite3D for frame/direction advancement.
- Actual rendered Godot benchmark unavailable here: no active DISPLAY or
  WAYLAND_DISPLAY, no /dev/dri, and xvfb-run/Xvfb absent. Xorg dummy driver
  was present, but two private/authenticated local-display attempts failed
  'Cannot establish any listening sockets' at local/unix transport. Godot
  headless uses dummy rendering, so no rendered GPU/frame data invented.

## License and remaining visual gates

Check root GAME_ASSETS.csv for every input and derivative before packaging.
The validator's --provenance-manifest FILE --repo-root DIRECTORY checks
manifest coverage, source, author and license documentation, not legal
clearance. Review third-party sources independently; no external meshes were
added by this reducer. Keep art review, multi-angle motion, clipping, foot
slide, LOD transitions, Android memory/rendering/thermal and device tests
separate from GLB structural checks. Optional Draco is absent in execution
build; validated uncompressed GLBs are produced. Blender bakes unsupported
constraints and disparate channel sample timings into runtime keyframes.
Runtime import/morph/pose tests establish usability, not live IK equivalence
or fidelity of every animated pose.

## Catalogue batch (professions and presets)

Use the actual existing authored GLB as the baseline for each real source
.blend; do not generate and store a second LOD0. This bounded batch starts
one Blender process per role, at most two concurrently by default, and
writes an atomic progress manifest plus isolated logs.

    python3 tools/lod_pipeline/build_role_lods.py citizens/base_models --reference-glbs exports/glb --output /tmp/all_role_lods --workers 2 --threads 2 --lod1-triangles 7500 --lod2-triangles 2200 --resume

Resume skips only when source and reference SHA256s, budgets, tier output
names and both actual exported checksums agree. Failing roles do not discard
successful ones. Use --include REGEX to build selected roles. Every reduced
GLB has matching named joint/socket hierarchy, exact bound transforms within
1e-4, clip names/times, and morph targets versus the authored reference.
By default skip-lod0 uses Blender for mesh/skin/morph decimation and copies
the reference's actual animation accessor binary data rather than repeat
constraint baking: map each animated node by unique name, copy buffer views/
sparse accessor data, and verify every decoded source/output accessor value
is identical. This preserves author motion while reducing generation cost;
pass --no-copy-reference-animations to explicitly re-bake.

Rendered billboards remain role/clip-specific and generated separately from
real source GLBs; don't attach another role's or an earlier artwork version's
atlas. The batch records no visual approval; per-role visual and deformation
review remains a separate gate.

### Final revision selection and entire catalogue runtime QA

The assembler can select an overriding refined-role batch and a separately
validated core peasant while keeping non-overridden roles from the original
batch. It requires the matching source .blend and source reference GLB for
every selected role. It revalidates exported SHAs, named morphs, clip duration,
joint parents and transform/inverse-bind values against the chosen original.
It emits exactly LOD1/2 plus role-specific validated billboard pages, never a
duplicated LOD0.

    python3 tools/lod_pipeline/assemble_role_lods.py --base-batch /tmp/base_lods --base-sources /tmp/base/citizens/base_models --base-refs /tmp/base/exports/glb --refined-batch /tmp/refined_lods --refined-sources /tmp/refined/citizens/base_models --refined-refs /tmp/refined/exports/glb --core-lods /tmp/core_lods --core-source /tmp/core/citizens/base_models/peasant_sculpt.blend --core-reference /tmp/core/exports/glb/peasant_sculpt.glb --output /tmp/merged_lods
    bash tests/verify_role_lod_catalogue.sh /tmp/merged_lods/final_lod_manifest.json
    blender -b --factory-startup --python-exit-code 1 --python tools/lod_pipeline/render_role_lod_catalog.py -- /tmp/merged_lods /tmp/catalogue.png --tier 1 --resolution 1840

Current merged output measured 32 selected art revisions (25 professions,
7 presets), 64 total GLBs: standard 7,480–7,498 triangles, distant 2,168–2,194.
The final source referenced one corrected core peasant and eight refined
profession revisions; no obsolete version is silently substituted.
All 95 joint names, hierarchy, socket names, local transforms and inverse
bind matrices matched source in each tier (zero measured maximum error).
50 reduced exports retained the reference's animation accessor data exactly;
the earlier 14 used Blender's normal animation baking. Actual Godot
GLTFDocument runtime loading and four-time skeleton pose sampling passed all
64 selected assets and 540 preview animation instances, plus all 1,822 runtime
morph controls. Complete structural/runtime evidence is in tests/evidence.
This is not a blanket all-angle deformation and art-quality pass, nor proof
that every 150+ shared-library action is embedded in these per-role LODs.
