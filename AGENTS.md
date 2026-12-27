# Android development standard

For every app change, inspect the existing architecture and build configuration. Preserve application ID, signing identity, user data and existing functionality. Prefer small changes and stable UI identifiers. Use Android architecture guidance: https://developer.android.com/topic/architecture/recommendations.

## Required release process
Use the reusable android-apk.yml workflow. Run unit tests and Android lint. Configure Detekt and ktlint for Kotlin projects where compatible; add their tasks to quality-tasks. Set require-maestro: true for production callers and maintain app-specific flows in .maestro. Test new features, regression cases, navigation, invalid inputs and persistence. Review emulator screenshots and UI hierarchy; compare against approved baselines using Paparazzi or Roborazzi when configured. Do not claim visual review happened unless actually performed.

Review manifest permissions, APK size, signing certificate, memory and rendering reports. Use LeakCanary in debug builds, Chucker only in debug builds with sensitive data redacted, Macrobenchmark for performance-sensitive apps, and MobSF for deeper security review when available. Configure Renovate with reviewed dependency updates, not unconditional auto-merge. Use JADX for APK inspection when needed. Consider R8 and baseline profiles; verify behavior after optimization.

On failure inspect logs, reproduce, fix root cause, add regression coverage and rerun. Never bypass a failed gate to publish. Limit automatic retries to three attempts before reporting a blocker. AI repair requires an active coding agent; CI does not independently repair code.

Publish only verified signed APKs; verify download checksum and report exact version, tested features, screenshots, limitations and direct release link. Use least-privilege credentials and never commit secrets. Pin reviewed workflow/action versions for production.

## App-specific coverage
Woodworking: create/edit cabinets, add doors/drawers/shelves, dimensions, colors, save/reopen.
Murdoku/Sudoku: generation, valid solutions, input, difficulty, persistence.
Clothing deals: search, empty results, discount math, links.
Bluetooth radar: permissions, simulated scanning, saved locations; physical radio accuracy requires real-device testing.
Stock options: calculation correctness, historical backtesting, stale-data handling; no live trades in tests.

## Adoption
Copy these instructions into AGENTS.md and CLAUDE.md in each caller repository, preserving existing project-specific instructions. Keep architecture, testing, design and changelog documentation current. Use Android CLI where available for local agent-driven device inspection. Shared CI is not a replacement for real-device testing.

## Extended agent workflow
Follow [review stages](docs/review-pipeline.md) and define acceptance criteria using [feature template](templates/FEATURE.md). Use [agent tooling](docs/agent-tooling.md) when available; configure and verify MCP servers before use. Follow [shared component guidance](docs/shared-app-components.md) when relevant. Do not install unrelated dependencies or claim unavailable tools ran.

## Project continuity and quality gates
Maintain PROJECT_STATE.md using templates/PROJECT_STATE.md. Follow docs/quality-gates.md; use isolated branches, regression coverage and verified evidence. Configure the reusable security-scan.yml as a required caller job before production release. Developer Hub snapshots are available as workflow artifacts; latest workflow status is not a percentage of feature completion.

## Game development
Follow docs/free-game-tools.md and templates/GAME_DESIGN.md. Maintain an asset manifest using templates/GAME_ASSETS.csv. Default to free local tooling and Godot when appropriate; do not introduce mandatory paid services. Verify asset licenses and game-specific tests before release.

## Resource discovery and dependency selection
Consult docs/resource-catalog.md and resources/catalog.json before reinventing common systems. Use templates/DEPENDENCY_REVIEW.md for new dependencies or assets. Catalog entries are candidates, not preapproved installations. Prefer free local options, official documentation, verified licenses and pinned compatible versions. Keep the catalog current when a useful resource is actually evaluated.

## Studio automated build review
Follow the shared studio standards at https://github.com/Slavs109/android-build-tools/blob/main/AGENTS.md and https://github.com/Slavs109/android-build-tools/blob/main/docs/studio-review-automation.md. Review every new completed build attempt, including errors in otherwise successful jobs. Download the studio-build-review artifact, inspect actual evidence, use the shared review roles, prioritize actionable fixes and suggestions, implement confirmed approved-scope improvements in the authorized development branch, then retest. Keep signing, existing save data, user-approved scope and all mandatory release gates. Mark unknown evidence; never silently certify a build. Claude/Codex use the same review packet and task instructions; separate hosted provider review requires explicit repository opt-in and credentials. No automatic paid activation or auto-publish. Respect branch protections; the designated rollout branch is peasant-motion-demo.

## Operational studio resource selection
Before game/asset work, load the `studio-resource-router` portable skill and run `python3 .studio/resource-router.py --check` then `python3 .studio/resource-router.py --task all` (or the task being worked on). The project-specific route uses its current engine/layout, reviewed resource pins, native-first fallback and acceptance scenario. Follow [shared operational guidance](https://github.com/Slavs109/android-build-tools/blob/145d901d0116c23ede7e56bd82e0cae8f0fa5dc9/docs/studio-operational-resource-router.md). No automated installation, migration, model call, visual approval, gameplay/device verification or publishing is implied. Preserve existing mandatory stage, build, signing, test and art approval gates.
