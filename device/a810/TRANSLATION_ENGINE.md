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

The pinned upstream NVN host, Android Vulkan replay, and Maxwell/Ampere shader translator are built into the ARM64 test APK. The existing Vulkan backend already performs capability detection and includes generic Qualcomm/driver-ID fallbacks; it is not an Adreno 810-specific replacement driver. The A810 repository currently adds a Luigi's Mansion 3 fixed-resolution profile recommendation and build/diagnostic automation, but has not changed shader translation semantics or Vulkan replay semantics. The pinned upstream `android/PORTING.md` reports that the Vulkan replay includes placed guest memory/pools, textures, clears, copies, barriers, fences, presentation, draws and dispatches; its draw/dispatch/readback self-test passed on an Android emulator, but no retail game frame had yet been drawn and the phone had not been run. It also records a remaining gap: physical pools are implemented, but NVN virtual-pool aliases have no GPU-side mapping. `dm/host/hle_nvdrv.c` intentionally rejects nvdrv opens because NVN is taken over and the only identified caller was the hardware movie decoder; this is not evidence that games require a full nvdrv/nvmap/nvhost kernel emulation. The correct approach is to add only guest-visible HLE semantics proven necessary by runtime traces, not clone unused Switch kernel internals. See [the verified Switch 1 stack audit](SWITCH1_GRAPHICS_STACK_AUDIT.md).

The pinned upstream Vulkan shader-build notes describe Adreno 840 answers, not Adreno 810 answers. The target phone has 8 GB RAM and is below the upstream project's stated 12 GB Android support baseline. Therefore the target is experimental. The next device-specific code patch requires the phone's `Graphics self-test` / Vulkan readiness output and a reproducible failure. Do not guess GPU limits, reuse Adreno 840 capability assumptions, or alter shader semantics without that evidence.
