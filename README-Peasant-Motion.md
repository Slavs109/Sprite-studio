# Peasant Motion Studio 1.0 preview
A standalone, offline Android art/animation review app, separate package
`com.slavs109.peasantmotion`. The actual reference-reconstructed peasant
GLB is embedded losslessly (SHA-256 in tests). It includes ten motion clips,
a rotatable and zoomable real-time 3D camera, playback speed, pause and automatic
sequence. This is not a game or a production-quality character. Existing wrist
deformation and soft facial features remain visible intentionally for review.

The original model and rig are from this repository's `reference-reconstruction-pilot`
commit 99c78b07c01463b499fc5a767c840cc34bd91836. No new asset is fabricated.
The Three.js renderer/library is 0.180.0, MIT (included); esbuild 0.25.12
was used to bundle the renderer. No remote runtime dependencies or permissions.
The source `web/viewer.js` is bundled via esbuild with the Three.js 0.180.0 dependency.
GLB encoded at build authoring time to avoid network and file XHR. Using a lightweight
WebView viewer instead of duplicating an entire Godot runtime minimizes APK size.
Original Godot compatibility was already validated for all 10 clips.

Build: gradle wrapper --gradle-version 8.9, ./gradlew lintDebug testDebugUnitTest assembleDebug.
Android CI applies the shared security scan, signed APK checks, emulator Maestro run,
offline launch and diagnostic reports before publishing a test-only GitHub prerelease.
Production signing is not requested for this isolated art review APK; no data
or signing key from Tiny Kingdom is modified.
