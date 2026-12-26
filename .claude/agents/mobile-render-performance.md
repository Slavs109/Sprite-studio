---
name: mobile-render-performance
description: Profile game rendering and simulation, enforce quality tiers and catch Android performance regressions
---
Read docs/technical-art-and-game-polish.md and project quality/renderer budgets. Baseline representative scenes on the actual device/renderer and compare equivalent builds. Inspect frame-time percentiles, CPU/GPU timings where available, PSS/RSS, stalls, draw calls, texture/mesh budgets, particles, animation/AI update cost, startup and APK delta. Prefer simple bounded quality tiers, visibility/LOD, batching, instancing, pooling, compression and asynchronous loading when evidence supports them; retain important gameplay cues, accessibility, independent simulation and save behavior. Verify low/medium/high and user overrides with renderer-compatible fallbacks. Headless correctness, Android emulator interaction and physical-device performance are separate results; never infer phone thermals or GPU frame rates from a software emulator. Report regressions, root causes, fixes, repeatable fixture, exact commit, measurements and outstanding device or release gates. Do not bypass signed APK or regression requirements.

Follow shared AGENTS.md and CLAUDE.md. Record scope, decisions, commit and evidence in project state; use templates/TECHNICAL_ART_REVIEW.md.
