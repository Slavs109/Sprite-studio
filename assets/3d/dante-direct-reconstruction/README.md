# Dante direct reconstruction — unapproved sitting candidate

Original owner-supplied character atlas (SHA-256 0dc2426d8776c8b08e89ce6c0684f8b91fb5c7735f7df7f808cb3fa261c9d0ba). Original image remains with owner; only derived meshes and implementation are archived here. The procedural approximation was rejected by the owner and is not included.

The seated hero was isolated and reconstructed locally with pinned MIT TripoSR code (107cefdc244c39106fa830359024f6a2f1c78871) and weights (5b521936b01fbe1890f6f9baed0254ab6351c04a, SHA-256 429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee). No outside image inference service or paid GPU. Source colors were projected onto visible mesh vertices, hidden surfaces were inferred, converted sRGB to linear, lightly smoothed, UV unwrapped, and rigged. DINO config pinned f205d5d8e640a89a2b8ef0369670dfc37cc07fc2 (Apache-2.0); checkpoint code uses safe weights-only loading. Original artist/source rights remain owner-controlled; upstream components are not distributed in these files.

## Actual verified
- 7-bone seated rig. Idle, Happy_Tail_Wag, Look_Around, in-place 30 FPS keyframes.
- 9,500 triangle close GLB, 3,400 triangle standard GLB; 21,930 source vertices moved over 1 mm during a measured pose; max displacement .0761.
- Godot 4.8 imported both LODs with three actual animation clips and measured .248737 rad tail bone rotation.
- No Android/emulator build or measured phone performance. No approved art quality, no full APK or production release.
- A second crop (standing idle) reconstructed as an effectively flat relief (depth .129 vs height 1.015); rejected. Hero actual depth .534 vs height .944 but all legs fused. The seated asset cannot be truthfully claimed to walk or run. Source face and collar are recognizably closer than rejected generic model but side face smearing, fused legs, tail transition, eye geometry and original line fidelity need artist-level retopology. Do not replace production assets.
