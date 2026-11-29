# Peanuts Native A810 — translation-engine development

This repository tracks the upstream Peanuts Native graphics pipeline and develops measured, title-independent improvements for the Nothing Phone 3a (Snapdragon 7s Gen 3, Adreno 810, 8 GB RAM).

## Primary objective

**Develop the actual graphics translation path**, not a replacement GPU driver and not only a device compatibility layer:

- NVN host semantics and command recording: `upstream/dm/gfx/nvn/`
- Android Vulkan replay: `upstream/dm/gfx/vk_android/`
- Maxwell/Ampere shader translation and SPIR-V library generation: `upstream/dm/gfx/tools/`
- Translator integration and shader tests: `upstream/dm/gfx/tools/` and `upstream/dm/gfx/tests/`. The vendored `upstream/dm/third_party/` code is treated as immutable; dependency updates must follow upstream's documented process.

The shader translator runs during game preparation; the NVN host records API commands and the Android Vulkan backend replays them. See [the A810 translation-engine integration notes](device/a810/TRANSLATION_ENGINE.md).

## Upstream source

The upstream repository is pinned as a Git submodule at `upstream/`. Initialize it with:

```sh
git submodule update --init --recursive
```

The pin is updated through **Actions → Refresh upstream source pin**. This replaces the earlier full-snapshot import approach, which failed and unnecessarily duplicated large game shader tables and tool binaries.

## Build a test APK without a PC

The **A810 Android baseline APK** workflow builds a debuggable test app from the pinned upstream source, including the on-device packer, shader translator and SPIR-V validator. It uses the generic host and all profiles in upstream's Android game list.

1. Open this repository's **Actions** tab.
2. Select **A810 Android baseline APK** and run it, or wait for the automatic run after a workflow update is merged.
3. Open the completed run and download the `peanuts-native-a810-graphics-v3-apk` artifact. The current workflow also uploads a `peanuts-native-a810-build-info` artifact containing the APK SHA-256 and translator/SPIR-V build logs.
4. Install the APK on the phone. It is a test build with its own app ID (`dev.nxnative.android.a810`), so it can sit beside another installation.
5. Run **Graphics self-test** before loading a game. Share the resulting `selftest-*.log` using the app's Share log action.

Direct game-file loading: the Android launcher accepts a supported plaintext NSP (NSP Box format) and reads it in place; it does not first write a separate .nup file. The current NSP reader does not decrypt retail/encrypted NSP content and refuses encrypted NCAs or patch-only NSPs. A game still needs a compatible prepared pack/shader library before Play can launch it. The build now runs the dedicated NSP regression suite in addition to the native importer tests.

The APK is a baseline diagnostic build, not a claim that every game works on this device. The self-test needs no game dump, keys or firmware.

The CI gate currently runs six native importer tests (including the XCI parser test), Vulkan texture-cache, low-RAM profile and Qualcomm shared-memory safety tests, Android API 31 and log-digest regressions, builds the on-device packer/shader translator, then builds and signature-verifies the ARM64 APK. These checks do not exercise launching a retail XCI in the Android UI or prove game compatibility; validate those separately on the phone.

## Optional Adreno 810 Turnip driver

The repository also builds an optional Android ARM64/KGSL Mesa Turnip driver ZIP from a pinned A8XX-targeted source fork. It is experimental and is not the phone's kernel driver or a replacement for Qualcomm's system driver. Keep **System** as the default and test Turnip only per-game after a Vulkan readiness check. See [the driver build and test procedure](device/a810/TURNIP_DRIVER.md).

## Device target and constraints

- Android ARM64, Nothing Phone 3a.
- Snapdragon 7s Gen 3, Adreno 810.
- 8 GB physical RAM.
- Stability first; any 4 GB working-set goal is a measured target, not a fixed guest-memory limit or guaranteed allocation.
- Upstream's published Android requirements list 12 GB RAM or more; this phone has 8 GB, so it is below the currently documented memory target. Treat every game result as experimental and avoid increasing memory budgets without evidence.
- Adreno 810 Vulkan features and limits must be captured on the phone before changing translator answers, descriptor alignment, subgroup assumptions or shared-memory limits.

## Development sequence

1. Keep an untouched upstream baseline and establish a reproducible build/test path.
2. Run the Vulkan graphics self-test on the target device and capture driver properties.
3. Reproduce a shader or replay defect with a minimal test.
4. Fix the underlying translator/replay semantic error in an upstream-approved source location, preferably for all titles. Do not patch files under `dm/third_party/`.
5. Follow upstream's contributor and shader-chain procedure: regenerate chain headers only with the prescribed tools, rebuild the shader library, validate SPIR-V, and compare before/after outputs.
6. Test representative games and preserve a rollback path.

## Current status

The upstream source is pinned on `main`. The baseline APK workflow builds a test artifact; no translation semantics or GPU-driver code have been changed yet. The first runtime code patch will follow an observed failing test and the Adreno 810's actual Vulkan capabilities.

## Safety and reproducibility

- Keep the system GPU driver and a known-good app build as rollback options.
- File-backed memory is not extra physical RAM.
- Do not raise memory budgets merely to hide OOM termination.
- Use only game data lawfully dumped by the user; never commit firmware, keys, game dumps, saves or generated game shader libraries.
- Every code change needs a reproducible test, measured result and rollback path.
