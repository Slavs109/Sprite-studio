# Peasant 1.3 — reference-matching cleanup
User showed the 1.2.6 Sit view and requested all necessary cleanup closer
to the original citizen atlas. Original reference is kept, with a clearly
labeled 2D compare toggle beside the actual 3D view.
Actual sculpt changes: Taubin smooth surface cleanup, local quadratic
face reconstruction removes inherited carved-in eye/brow/mouth relief,
rounded upper hair quiff; rebuilt smooth real 3D eye lenses, thin lids,
soft brows, smile and blink; retained 95-bone rig. Clean reference-sampled
semantic material palette preserves controlled broad tone while removing
random baked scan artifacts. Real UV maps retained: actual high-to-low
tangent normal, authored roughness/metal and baked AO, base color improved
via per-texel geometry position masks for precise vest V-neck and cuff
boundaries. Real brass pins and buckle, new symmetric Sit pose. Surface
panel prototype rejected because it floated above garment; final design
uses precise UV material borders on the original 3D surface instead.
Godot imports PBR and all 10 moving clips. Body sampled deformation v1.2
Dig P99 1.62 -> cleaned 1.57; all sampled clips <=1.79. PBR slots and
all app controls plus reference image loaded locally. Android retest and
actual screenshot review must pass before release. No crowd benchmark or
claim of exact likeness; existing game and main unchanged.
