# Peanuts Native A810 — device compatibility work

This repository is the device-specific development workspace for the Nothing Phone 3a (Snapdragon 7s Gen 3, Adreno 810, 8 GB physical RAM).

## Upstream source

The upstream project is https://github.com/igawa6/peanuts-native. Its current architecture uses native ARM64 game code, a Horizon/SVC and SDK service host, and NVN-to-Vulkan graphics translation. This repository must track upstream rather than invent a replacement emulator.

## Bootstrap

1. Open **Actions → Import upstream source**.
2. Select `main` (or a reviewed upstream tag) and run the workflow.
3. The workflow imports a source snapshot into this repository's `main` branch.
4. Review the imported upstream commit and license before making device changes.

The import workflow intentionally creates a snapshot commit, not a claim that upstream Git history has been preserved. Do not run it after device changes without first preserving those changes in a branch.

## Device target and constraints

- Android ARM64, Nothing OS on Snapdragon 7s Gen 3.
- Adreno 810; Vulkan driver behaviour must be measured on-device.
- 8 GB physical RAM; the requested 4 GB budget is an application/emulator working-set ceiling, **not** 4 GB of guaranteed free RAM.
- Stability is the primary objective. No claim of all-game compatibility or a guaranteed 30 FPS target is made.

## Engineering sequence

1. Import and pin upstream source; record exact upstream commit.
2. Build an untouched baseline APK and run existing tests.
3. Audit allocation, cache, shader, texture and mapped-file lifetimes using actual source.
4. Add an opt-in A810 memory profile with conservative budgets and telemetry; never change global Android memory policy.
5. Add targeted Vulkan/device workarounds only when logs or reproducible tests justify them.
6. Test Luigi's Mansion 3 at launcher, loading, intro and gameplay checkpoints; compare logs and peak memory.

## Safety rules

- Keep the upstream/system GPU driver as a rollback option.
- Do not claim file-backed memory is equivalent to RAM or that swap guarantees stability.
- Do not increase memory budgets simply to suppress an OOM; Android may kill the process or another app.
- Never bundle Nintendo firmware, keys, copyrighted game data or title dumps. Use only user-owned lawful test data.
- Every change needs a test, measured result, and a rollback path.
