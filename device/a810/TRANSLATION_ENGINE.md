# A810 translation-engine integration

## Scope

This project develops and validates the graphics translation path used by Peanuts Native on the Nothing Phone 3a (Snapdragon 7s Gen 3, Adreno 810). The target is global correctness across titles, not a title-specific patch and not a replacement GPU driver.

## Actual upstream pipeline

The upstream implementation has three distinct pieces:

1. **NVN host implementation / command capture** — `dm/gfx/nvn/hle_nvn.c` implements the NVN API surface, records commands and maintains guest-facing NVN objects.
2. **Vulkan replay** — `dm/gfx/vk_android/` replays the recorded command stream through Vulkan on Android.
3. **Shader translation** — `dm/gfx/tools/dmsh_*` and the vendored Ryujinx shader translator decode Maxwell/Ampere shader instructions and produce SPIR-V; `vk_android_build.py` builds the Android shader library consumed by the Vulkan replay.

This is not a conventional runtime NVN-to-Vulkan wrapper: shader translation is performed during the build/prepare stage, while NVN calls are implemented and replayed by the host.

## Development rules

- Keep upstream source pinned as a Git submodule at `upstream/`; do not copy the entire upstream tree into this repository. The prior snapshot-import workflow failed and a full source snapshot is unnecessarily large.
- Put A810-specific, reviewable changes in `patches/` or in this repository's own source overlay. Do not edit the upstream submodule in-place and assume those edits will persist. Upstream's contributor rules prohibit edits under `dm/third_party/`; treat the vendored Ryujinx dependency as immutable and use upstream-approved translator integration points or submit dependency fixes upstream.
- A general translation fix must be title-independent. Use a game profile only to reproduce or verify a bug, not to hide a shared translator defect.
- Do not hand-edit `dmsh_chain.h`, `dmsh_chain_vk.h`, or chain lock files. The upstream scripts regenerate them.
- Any change to the shader translator or its chain requires the upstream prescribed full-chain rebuild, SPIR-V validation, and before/after library comparison. A successful Python unit test alone is not proof of GPU correctness.
- Do not change subgroup size, descriptor alignment, shared-memory limits, or Vulkan feature declarations until the Adreno 810's actual Vulkan properties are captured from the target device.

## First implementation sequence

1. Pin and inspect upstream source and its own contributor instructions.
2. Establish a reproducible Android/Vulkan shader self-test on the target device.
3. Capture the target driver's Vulkan limits/features and compare them with the translator answers and Vulkan ABI.
4. Reproduce a translation defect with a minimal shader test; fix the decoder/lowering rule at its source.
5. Follow upstream's contributor and shader-chain procedure: regenerate chain headers only with the prescribed tools, rebuild the shader library, run SPIR-V validation and the graphics self-test, then test representative games. Never commit binaries, chain lock files, or hand-edited chain headers.

## Current status

The pinned upstream NVN host, Android Vulkan replay, and Maxwell/Ampere shader translator are built into the ARM64 A810 test APK. The A810 overlay now adds live Vulkan allocation admission, process-aware texture-cache pressure handling, Android memory telemetry, Vulkan image-backing accounting, and an optional per-game adaptive DRS hook. Adaptive DRS is off by default to preserve game-native render-target resolution changes. The overlay does not change Maxwell/Ampere shader translation semantics, and its low-latency submission predicate is still a tested policy primitive rather than a live batching implementation.

The upstream Vulkan replay supports placed guest memory/pools, textures, clears, copies, barriers, fences, presentation, draws and dispatches. The A810 workflow's host tests and Android APK build passing do not prove correct rendering on the Nothing Phone 3a; retail-game frame capture, Vulkan self-test and device profiling remain required. The existing memory governor enforces independent RSS and Vulkan-allocation admission ceilings, not a mathematically strict combined 4 GiB total-process cap. The guest physical-backing ledger is not yet connected to every Horizon SVC/NVN pool allocation and release path.

The pinned upstream Vulkan shader-build notes describe Adreno 840 answers, not Adreno 810 answers. Do not guess GPU limits, reuse Adreno 840 capability assumptions, or alter shader semantics without Vulkan readiness output and a reproducible device failure. The firmware reverse-engineering report remains evidence about Tegra/Horizon guest semantics, not an Adreno 810 hardware specification.
