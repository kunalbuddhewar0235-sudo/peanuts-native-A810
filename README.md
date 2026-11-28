# Peanuts Native A810 — translation-engine development

This repository tracks the upstream Peanuts Native graphics pipeline and develops measured, title-independent improvements for the Nothing Phone 3a (Snapdragon 7s Gen 3, Adreno 810, 8 GB RAM).

## Primary objective

**Develop the actual graphics translation path**, not a replacement GPU driver and not only a device compatibility layer:

- NVN host semantics and command recording: `upstream/dm/gfx/nvn/`
- Android Vulkan replay: `upstream/dm/gfx/vk_android/`
- Maxwell/Ampere shader translation and SPIR-V library generation: `upstream/dm/gfx/tools/`
- Translator integration and shader tests: `upstream/dm/gfx/tools/` and `upstream/dm/gfx/tests/`. The vendored `upstream/dm/third_party/` code is treated as immutable; any dependency update must follow upstream's documented process.

The shader translator runs during game preparation; the NVN host records API commands and the Android Vulkan backend replays them. See [the A810 translation-engine integration notes](device/a810/TRANSLATION_ENGINE.md).

## Upstream source

The upstream repository is pinned as a Git submodule at `upstream/`. Initialize it with:

```sh
git submodule update --init --recursive
```

The pin is updated through **Actions → Refresh upstream source pin**. This replaces the earlier full-snapshot import approach, which failed and unnecessarily duplicated large game shader tables and tool binaries.

## Device target and constraints

- Android ARM64, Nothing Phone 3a.
- Snapdragon 7s Gen 3, Adreno 810.
- 8 GB physical RAM.
- Stability first; any 4 GB working-set goal is a measured target, not a fixed guest-memory limit or guaranteed allocation.
- Adreno 810 Vulkan features and limits must be captured on the phone before changing translator answers, descriptor alignment, subgroup assumptions or shared-memory limits.

## Development sequence

1. Keep an untouched upstream baseline and establish a reproducible build/test path.
2. Run the Vulkan graphics self-test on the target device and capture driver properties.
3. Reproduce a shader or replay defect with a minimal test.
4. Fix the underlying translator/replay semantic error in an upstream-approved source location, preferably for all titles. Do not patch files under `dm/third_party/`.
5. Regenerate chain headers using upstream tools, rebuild shader libraries, validate SPIR-V, and compare before/after outputs.
6. Test representative games and preserve a rollback path.

## Current status

The upstream source is pinned in the open development PR. **No translation code or APK has been modified or built yet.** The first runtime code change must be based on an observed failing test and the Adreno 810's actual Vulkan capabilities.

## Safety and reproducibility

- Keep the system GPU driver and a known-good app build as rollback options.
- File-backed memory is not extra physical RAM.
- Do not raise memory budgets merely to hide OOM termination.
- Use only game data lawfully dumped by the user; never commit firmware, keys, game dumps, saves or generated game shader libraries.
- Every code change needs a reproducible test, measured result and rollback path.
