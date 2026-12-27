# Frontier approved-reference environment — development candidate
Style: semi-realistic-3d-chibi-fantasy. Authority: [owner-approved exact environment PNG](https://github.com/Slavs109/Sprite-studio/blob/89ae7cc3d7c2f0bf50c2c85a849b8351b5e1c111/assets/3d/frontier-visual-reference/Frontier-environment-reference.png). This is original 3D geometry informed by the image; no reference image is projected onto surfaces. No visual approval or production-ready claim.

Actual editable Blender source and four distinct self-contained GLB modules:
- Farmhouse: 32964 indexed triangles, real stone door voussoirs, hewn half-timber, gable/dormer, tiled roofs, lean-to, chimney, shutters/lantern, firewood, barrel, flower boxes, ivy, fence, cobbled path.
- Landscape: 24558 triangles, undulating terrain, incised stream, ripples, boulders, modeled distant ridge volumes.
- Woodland: 68455 triangles, curved rooted oak branch meshes and actual alpha-clipped leaf scan sprites attached to twig clusters; scanned fern, moss rocks and grass optimized to LOD-like reduced meshes, not yet distance-switched module LOD.
- Hushed-Ruins: 5706 triangles, actual arch voids, masonry voussoirs, buttresses, steps and fragments.
- Total raw source 131683 indexed triangles (excluding prior citizen 14156 tris); local Godot import passed 138 parsed mesh surfaces/11 textured PBR materials. Module geometry counts are not render pass counts or standalone single-asset LOD compliance. Farmhouse and Woodland are large authored compound modules; mobile-ready per-asset LODs still required. Physical phone performance, memory, shader/occlusion and texture compression benchmarks unverified.
Original authoring + third-party license-cleared samples: official [ambientCG CC0](https://ambientcg.com/license) WoodSiding008, Wood001, Rocks025, Plaster002, RoofingTiles015C, Ground024, Bark001; official [Poly Haven CC0](https://polyhaven.com/license) fern_02, rock_moss_set_01, grass_medium_01 and tree_small_02 leaf atlas. Specific source URLs, archive SHA256/MD5 in sources/source-manifest.json. These were downloaded/verified from source and adapted (PBR maps <=768 pixels, reduced scanned meshes, 512-pixel scan textures, leaf alpha spray atlas). Original raw model files are not redistributed; packed Blender and GLBs contain the derivative meshes/maps. No paid services.
Reproduce source: run fetch_sources.py in a clean copy (create assets/textures and sources folders), leaf_atlas.py (once, from fresh leaf scan), Blender 4.3.2 --background --python author_environment.py; then export_modules.py. Combined GLB output is a local audit file, not the import path of this modular engine scene; keep it outside Godot project if rebuilding.
Godot scene uses four actual modules, shared PBR materials, prior peasant close LOD as a temporary scale reference (not approved new humanoid), one persistent Sky and ProceduralSkyMaterial (prior shutdown regression fix), day, forest, Hush, and warm dusk. Open project and press keys 1–5, or use the exact CI capture. No changes to main or prior preview project.
Prior art review remains REVISE until independent comparison to exact PNG approves. The reference demands far more rich hand-crafted detail than procedural shapes: roof tile/arched structure, bark, forest undergrowth, river optics, distant depth, and natural lighting require actual captured review. 

## Native standalone distance LOD pilot (studio resource rollout)

The new `distance_lod.gd` is a reusable visual-only two-tier Godot component, drawing on the studio's reviewed geometry/LOD and numerically directed motion principles, with the native engine fallback (no new dependency or AI-generated asset). It uses camera world distance and separate enter-close/enter-standard thresholds, avoiding boundary flicker and leaving source mesh transforms untouched. Exactly one of two loaded visual tiers is visible. It does not change gameplay collision, navigation, or save data; those must remain separate from the visual wrapper. Both tier scenes are retained in memory, so this is a visible geometry/draw and shadow-work optimization, **not** a measured memory savings claim or a full world-integration claim. The four existing original standalone GLBs are unchanged. The compound look scene is deliberately preserved as the visual baseline: replacing a compound module with an individual building or tree would drop unrelated geometry.

Usage in an actual Godot scene: instantiate the script under your stable visual anchor, call `configure(close_scene, standard_scene, enter_close_m, enter_standard_m)` with the pivot-matched models (for example 12 m and 18 m), and retain a separate collider/navmesh for both distances. The component follows the active viewport camera. Use project/device-specific distances after matched-angle visual testing.

Run deterministic fixtures and real imported asset regression tests with the existing pinned Godot toolchain:

```bash
G="$RUNNER_TEMP/godot-engine/godot"
D=assets/3d/frontier-environment-refined
"$G" --headless --path "$D" --editor --import --quit
"$G" --headless --path "$D" -s lod_switch_test.gd
# Optional fixture-only run for development without GLBs:
"$G" --headless --path "$D" -s lod_switch_test.gd -- --fixtures-only
# Render four matched-angle/scale captures; desktop renderer or CI/Xvfb required:
"$G" --path "$D" --rendering-method gl_compatibility -s lod_switch_preview.gd
```

Local headless Godot 4.8 exercised the exact four Git-hash-verified assets at source `ebf993f01fa54914790199428c882740a9a65906`: Farmhouse 10,895 → 3,360 visible triangle count (69.2% reduction), Oak 2,344 → 1,178 (49.7%). All threshold, invalid-input, pivot, one-visible-tier, live-camera, budget and restore assertions passed. These are geometry counts, not actual mobile timing or frame render pass counts. CI uses the repository-pinned Godot 4.5.1 and produces the comparable camera screenshots and logs. Production world placement, transition visibility at the intended gameplay scale, device frame time, memory, independent art approval and exact Android build remain separate gates; this is a standalone testable development pilot, not visual approval of the existing candidate.
