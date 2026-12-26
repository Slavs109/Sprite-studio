# Peasant Motion Studio 1.2
Scope: improve the actual reference peasant and add UV physically based
textures, preserving the fitted v1.1 body and existing application ID.
New surface-conforming 3D eye lenses, eyelid rims, eyebrows, smile and brass
buckle; 95-joint rig, 10 original clips with actual eye-bone blink channels,
closed eyes during sleep and animated mouth during talk.
PBR pipeline: 1024 UV base color from original cleaned reference surface,
tangent normal baked from 145k-triangle original to 30k body, baked AO,
authored roughness/metalness per material region. Packed ORM matches glTF.
Actual GLB embeds three PNGs for five map slots and refuses to report ready
unless decoded. WebView CSP permits local blob URLs only, no network
permission and no remote runtime assets. Three.js uses imported PBR materials,
environment lighting, three light presets, close-up camera and pose scrubber.
Android offline test verifies 3D readiness and PBR load. 
Local validation: 7 source integrity tests; Godot 4.8 imported all texture
slots and ten clips; browser sees all five loaded maps, renders a different
paused pose under two lighting presets, and tests 10 controls, camera,
playback and scrubber. Final Android emulator screenshots/QA pending.
Known limitation: reference albedo retains source baked shading; derived
roughness/metalness are artist-authored, not measured materials. Body retains
fitted reconstruction, not a fully modular production citizen. Test signing
may require reinstalling only this standalone demo. Main untouched.
