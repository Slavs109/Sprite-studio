# 3D Asset Library

Original 3D citizens for Tiny Kingdom, modeled using the supplied chibi citizen atlas as art direction. This library is independent from the existing 2D rig library.

![Actual Blender citizen render](references/citizen_atlas_preview.png)

[Farmer turnaround](references/farmer_turnaround.png) · [Retargeted motion sheet](references/citizen_motion_sheet.png)

[Joint hierarchy and bind transforms](rigs/citizen_rig.json) · [Animation index and gameplay event metadata](animations/clip_index.json) · [Modular wardrobe index](clothing-gear/wardrobe_index.json)

## Contents

- [GLB exports](exports-glb): 45 models (20 professions, peasant, king, queen, six age/gender/build variants, six faction variants, ten expression variants).
- [Citizen manifest](citizens/manifest.json) and [SHA-256 checksums](citizens/SHA256SUMS): model IDs, parameters, triangle counts, bytes, modules, joints, clips and origin.
- [Editable Blender base](source-blender/citizen_base.blend) and [source generator](source-blender/build_citizens.py). Run the generator to rebuild the full catalogue or customize role, body, gender, hair, skin tone, face and palette.
- Modular meshes named `body`, `face`, `hair`, `outfit`, `headwear` and `gear` (when present), all weighted to the original 40-joint Sprite Studio citizen hierarchy plus three 3D tool/offhand/nock attachment joints (43 total). Same-build modules can be exchanged after binding to the matching skeleton, while different builds use generated matching joint offsets. Hair, clothing, accessories and tools remain independent objects in Blender and GLB. The source builds new combinations; no runtime wardrobe system is included here.
- All **38 existing human animation clips** are retargeted from canonical Sprite Studio `clips.json`, plus `work` (role-specific), `interact` (talk) and `emote` (cheer) aliases: 41 clips per model. Uses the original skeleton names/parenting, original source key curves, durations, leg targets, jaw/blink/gaze motion, named hair/cape/coat attachments and tool posture. The manifest preserves original hit/emit/gear/loop metadata for gameplay. The 2D source target/terrain runtime is not identical to baked 3D motion: world-level tool collision, exact two-hand IK, dynamic gear switching and cloth physics need integration.
- Three shared vertex-color materials (matte, metal, gloss), without external texture files or model dependencies. Models range from 4,768 to 7,276 triangles; all 45 exports total about 94 MB, including duplicate standalone animation data so each file imports independently. For a game release, share animation libraries across matching body rigs and import only needed variants. Flat vertex palette colors permit easy recoloring in Blender. Static expression variants instead of facial animation.

## Rebuild and validate

From the repository root, Blender 4.3.2:

```sh
blender -b -t 4 --python-exit-code 1 --python assets/3d/source-blender/build_citizens.py -- --output assets/3d
python assets/3d/source-blender/validate_citizens.py
bash assets/3d/source-blender/check_godot.sh
```

Optional `--only peasant,farmer` is for local isolated experiments: use a separate output directory with a citizens folder rather than replacing the shared manifest with a partial one.

The existing 2D rigs are unchanged. [Retargeter source](source-blender/retarget_citizen_rig.py) reads the canonical files rather than maintaining a second animation table. Models of the same body proportions share the actual baked local-joint animation buffers by remapping channel node indices.

The validation script checks every GLB binary, geometry/index counts, finite positions, 43 joint names and canonical parent hierarchy, full vertex skin weights, vertex colors, distinct file hashes and 41 moving animation clips and their source timing/alias mappings. The Godot check imports all files into an isolated project and seeks each animation; actual rendering, physics, collision, foot planting, real-device performance, and integration into Tiny Kingdom are not verified by this asset library.

## Other asset categories

The empty animals, buildings, crops, props, rigs, materials and textures directories remain available for future asset families. Clothing/gear and animation modules are embedded in the citizen GLBs rather than duplicated as separate files.

## Licensing

Original procedural models and generator; CC0-1.0 for the generated models. Provided concept artwork was used only as visual direction; no reference pixels, third-party meshes, textures or license-restricted models are bundled.

## Hollowmere game-ready asset pack

[Browse the imported Hollowmere assets](hollowmere/README.md): 54 GLB/glTF models including animated characters and animals, village props, terrain materials, studio pilot LODs and the Knight combat animation library. Existing 3D citizen assets remain unchanged.

## Free external asset packs

[External asset library](external/README.md): seven verified CC0 model packs with 582 indexed GLB/glTF model files, including KayKit's pinned official repositories and 56 directly vendored Quaternius models. See the catalog for duplicate references and license receipts.

## Optional MakeHuman / MPFB2 humanoid authoring

Use the [shared humanoid production route](https://github.com/Slavs109/android-build-tools/blob/main/docs/studio-humanoid-pipeline.md) and [desktop pilot runner](https://github.com/Slavs109/android-build-tools/blob/main/scripts/humanoid-pilot.py) for new approved human base meshes, outfits and morphs after reuse of this existing library. Keep this citizen rig, animation index and wardrobe compatibility; verify imported weights and map/bake motions onto the canonical hierarchy. Stage one character and capture comparable renders and motion evidence before seeking owner approval for wider adoption. MPFB 2.0.18 / Blender >= 4.2 is a desktop evaluation route, not an APK dependency. Follow-up pilot installed the pinned MPFB2 extension and generated a single clothed ranger. See [reproducible source and import evidence](mpfb-ranger-pilot/README.md); Godot headless import and three pilot motion clips pass. It retains a 53-joint donor rig, requires canonical retarget and mobile optimization, and is pending exact visual approval. Review binaries were delivered separately. Claude and Codex share the same runner and approval process. Existing assets and approved project art are unchanged.

**Visual revision V2:** [Dark Fantasy Ranger V2 source and review evidence](mpfb-ranger-pilot/v2/README.md). Broader compact head, darker crop, revised face, original layered fantasy wardrobe and modular shoes/cloak/armor. Godot import and three clip smoke tests passed; 96 meshes and 48,388 triangles require consolidation and LOD before mobile production. Owner approval and canonical rig retarget remain pending; V1 and original game assets are unchanged.

## Knight classes

[Samurai, Necromancer, Dragoon, Corsair, Plague Doctor and Archer](knight-classes/README.md), each male and female, on the modular knight rig with its 76 clips. Existing assets are unchanged.
