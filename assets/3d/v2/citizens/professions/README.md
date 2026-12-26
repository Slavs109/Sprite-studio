# Tiny Kingdom V2 modular wardrobe

Original, editable mesh components fit the V2 sculpted citizen's shared deform skeleton. The wardrobe is independent of citizen gender and appearance. Each profession chooses a base material palette, garment overlay, optional headwear and optional equipment. The attached atlas is the visual benchmark, and no reference pixels or third-party models were copied into the geometry.

## Included

- All 25 named professions: peasant, farmer, rancher, fisher (fisherman), miner, lumberjack, builder, blacksmith, carpenter, tailor, chef, merchant, innkeeper, healer, alchemist, mage, scholar, guard, knight, archer, bard, king, queen, noble and undead citizen.
- Soft profiled, thick headwear geometry: curved straw/ranch/bard/noble brims, peaked caps, miner headlamps, rib-knit caps, chef toque, healer caps, curved wizard/alchemist hats with clasps/goggles, layered hoods, shaped helmet shell with visor details and crest, jeweled crowns and tiara.
- Continuous swept and draped meshes for aprons, suspenders, pockets, tool belts, work and merchant vests, pleated robes/gowns, cape trim and royal collar, rounded body armor and pauldrons.
- Distinct actual equipment models for each profession (tools, pack, rope, rod with fish, potion, book, musical instrument, mug, chef pan with food, knight shield and ornamental sword, bow/quiver, staff/scepter, etc.). Props align to the common tool/offhand/chest bones; tall items angle away from the oversized head while their grip pivot remains attached.
- Ten hairstyle choices (including bald): layered swept hair, compact hat-friendly hair, side-part, long, royal, bun, braids, curly, elder. Seven beard choices (including clean) such as sculpted goatee, full, elder and royal beards. Hair and beard parts use hair_front/hair_back/jaw bones.
- Editable wardrobe_library.blend stores one shared compatible deform rig with 79 separate mesh objects marked as reusable Blender Asset Browser assets, each with UV maps, armature modifier, normalized skin weights and appropriate bone names. Each role has its own collection; the hair and beard collections are separate from the roles. Select and toggle collection visibility as needed; no need to duplicate the entire model.

## Use in Python

    import wardrobe
    import hairstyles
    opts = wardrobe.role_style("farmer")
    # parts: the sculpt generator's dictionary of fresh Parts by module name.
    wardrobe.apply_profession("farmer", parts, {
        "head_center": (0,.012,1.43),
        "head_radii": (.493,.365,.465),
        "chest_center": (0,0,.76),
        "chest_radii": (.30,.20,.25),
        "hand_right": (.438,-.058,.597),
        "hand_left": (-.438,-.058,.597),
    })
    # Independent role overrides: hat, gear, garment, palette, trim.
    # To swap a hairstyle, use an EMPTY hair Part instead of appending it to existing hair.
    hairstyles.apply_hairstyle("long", parts["hair"], color="783825")
    hairstyles.apply_beard("royal", parts["hair"], color="5f3521")

This module is compatible with both the original Part and V2 SculptPart geometry API. Anchor/radius values above are standard V2 proportions; pass corresponding anchors for custom bind shapes. Prefer compact hair under hats; suppress scalp hair under full helmets/hoods. Use standalone garment overlays separately from the shirt, vest, belt and trousers. Age/body morph fitting and runtime equipment swaps are provided by the main character pipeline/runtime, not by a new skeleton per garment. Extreme custom body shapes still need clipping checks. Mesh sources prioritize the sculpted close-up appearance; use the LOD pipeline for distant citizens, not these raw source polygon counts.

## Reproduce and verify

From this directory:

    blender -b -t 2 --python-exit-code 1 --python build_wardrobe_library.py -- --output "$PWD/wardrobe_library.blend"
    blender -b wardrobe_library.blend -t 2 --python-exit-code 1 --python verify_wardrobe_blend.py
    blender -b -t 2 --python-exit-code 1 --python verify_wardrobe.py -- --json "$PWD/wardrobe_mesh_validation.json" --render "$PWD/wardrobe_contact_sheet.png"

Validation checks every role selection, finite vertices, legal nondegenerate faces, distinct mesh counts; reopening the actual saved Blender Asset library verifies UV coordinates, existing joint groups, matching armature and normalized vertex weights. See the JSON evidence and directly rendered Workbench contact sheet (technical sample, not the final Cycles lighting/art approval). Real mobile benchmark and final visual comparison are separate quality gates. Tool hand poses and IK need verification within gameplay and are not guaranteed solely by these mesh checks.

All geometry is original procedural authored source, with no third-party meshes or paid resources. **CC0-1.0** for these generated asset modules.
