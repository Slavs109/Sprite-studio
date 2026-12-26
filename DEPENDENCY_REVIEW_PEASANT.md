# Dependency review — Peasant Motion
Three.js 0.180.0 (MIT) official npm distribution / github.com/mrdoob/three.js.
Used existing GLTFLoader, animation mixer and WebGL render pipeline; exact version.
The entire renderer is bundled offline. No remote executable requests or native
permissions. The source license is carried with the bundle. Esbuild 0.25.12
(MIT) is a build-only tool, no runtime package manager. Verify GLB hash and
dependency output. Android Gradle plugin 8.7.3, Gradle 8.9, API 35 mirror the
verified Puzzle Arcade Android build. No data collection or internet permission.
