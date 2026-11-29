# Switch 1 graphics-stack audit — Adreno 810

Audit date: 2026-11-28

Target: Nothing Phone 3a, Snapdragon 7s Gen 3 / Adreno 810, Android 17, 8 GB shared system RAM.

Pinned upstream submodule: `igawa6/peanuts-native` at `dbbdb852e5fed02aeec6bdaba458f96e6b9c4db1`.

## Executive finding

The project is a native Switch 1 compatibility runtime, not a conventional Switch emulator. Game ARM64 code is rewritten for Android and executed natively; Horizon services are implemented through HLE; NVN graphics commands are recorded and replayed through the Android Vulkan backend; Maxwell shaders are translated ahead of time to SPIR-V. Therefore, a full Tegra X1 kernel-driver clone is neither the correct architecture nor a prerequisite.

Do not implement a fake Nintendo `nvdrv` kernel driver, a Tegra GPFIFO kernel, or a second shader translator. Implement only the guest-visible service and graphics semantics actually required by the host and games.

## Verified source facts at the pinned revision

- `README.md`: describes Switch 1 games running natively on Android, with game ARM64 code rewritten for the phone CPU, graphics replayed on Vulkan, and shaders translated on-device.
- `android/README.md`: describes one launcher APK, per-game host libraries, and packs generated from the user's own dump.
- `android/PORTING.md`: identifies `dm/gfx/vk_android` as the Android NVN-to-Vulkan replay. It lists Vulkan device creation, placed guest memory/pools, textures and bindless tables, clears/copies/barriers/fences, presentation, draws and dispatches. It reports the self-test draw/dispatch/readback passing on an Android emulator, but explicitly says no retail game frame has yet been drawn and the phone has not been run.
- `android/PORTING.md`: identifies a remaining limitation: physical memory pools are implemented, but NVN virtual-pool aliases do not yet have a GPU-side mapping.
- `dm/host/hle_nvdrv.c`: deliberately rejects `NvOsDrvOpen`; its comment says the host has no nvdrv and that the path was only used for hardware movie decoding. The Android movie path must use its MediaCodec/HLE implementation, not a fabricated GPU device node.
- `dm/gfx/nvn/hle_nvn.c`: the NVN interface takes over the game's NVN bootstrap, implements semantic NVN objects, records state-changing commands, and reports called-but-unimplemented NVN entry points with `[RED]`.
- `dm/gfx/tools/vk_android_build.py`: builds Android Vulkan SPIR-V libraries and validates modules with `spirv-val --target-env vulkan1.3`; its header describes Adreno 840 answers. Those answers must not be assumed correct for Adreno 810.
- `android/README.md` and the device probe notes describe the reference device as Adreno 840. This is not evidence of Adreno 810 capability or performance.
- Upstream's Android contribution guidance says supported phones have Snapdragon/Adreno and at least 12 GB RAM. This target has 8 GB and is outside that stated support baseline; treat it as experimental and keep conservative memory limits.

## Correct Switch-to-Android mapping

| Switch-facing concept | Android implementation boundary |
|---|---|
| NVN API and guest objects | Existing NVN HLE/object layer; audit called entry points and ABI/layout semantics |
| `nvdrv`, `nvmap`, `nvhost` | HLE only for service calls proven necessary by guest imports/runtime traces; no kernel driver clone |
| GPU virtual addresses and memory pools | Vulkan placed-memory/guest-pool layer; virtual-pool aliases remain a known gap |
| GPFIFO/channel submission | Translate guest NVN command recording into Vulkan command buffers; preserve ordering and guest completion semantics |
| Maxwell 3D/compute/2D/DMA work | Translate operations supported by the NVN replay; explicitly report unsupported operations |
| Host1x syncpoints and fences | Map guest-visible NVN sync/event semantics to Vulkan timeline/fences and CPU completion |
| nvnflinger / VI / nvdisp | Map NVN window/swapchain semantics to Android Surface/Vulkan presentation; do not reproduce Nintendo display kernel services |
| Docked/handheld modes and clocks | Preserve guest-visible resolution/mode behaviour where implemented; Android device clocks and thermal policy remain host-managed |
| Updates and DLC | Resolve effective content/version identity in pack preparation and segregate shader/pipeline caches by relevant inputs |

## Work sequence and acceptance gates

### Gate 0 — baseline and source integrity
- Keep the upstream submodule pinned and immutable; A810 changes belong in the overlay or reviewable patches.
- Build the untouched Android ARM64 host and run its existing native/Python regression suite.
- Preserve a known-good System-driver build and the optional Turnip package separately.

### Gate 1 — target-device Vulkan capability capture
- Run the graphics self-test on the actual Adreno 810 phone with Qualcomm System driver.
- Capture Vulkan API version, vendor/device/driver IDs and versions, extensions, feature bits, descriptor limits, subgroup properties, storage-buffer alignment, memory heaps/budget and sparse-format support.
- Do not reuse Adreno 840 shader answers or alter subgroup/descriptor/shared-memory assumptions until this report exists.

### Gate 2 — guest service and NVN coverage
- Inventory every called NVN function that currently reaches the unimplemented thunk; distinguish never-called names from called names.
- Trace actual guest service imports and calls. Add HLE service support only where a real game/runtime trace proves it is required.
- Add tests for object ABI sizes, pool/virtual-pool aliasing, guest address mapping, resource lifetime and invalid guest handles.
- Do not add an unused nvdrv/nvhost/nvmap implementation merely to match the Switch's internal architecture diagram.

### Gate 3 — Vulkan replay correctness
- Close the virtual-pool GPU mapping gap with an address/alias design that preserves guest aliasing and lifetime.
- Verify command-buffer ordering, barriers, cross-queue waits, timeline completion, event writes and presentation lifetime.
- Extend focused self-tests for image formats, copies, clears, draw, dispatch, readback, aliases and surface recreation.
- Require SPIR-V validation and shader-chain impact reports for translator changes; never hand-edit generated chain headers or lock files.

### Gate 4 — Adreno 810 adaptation
- Add device/driver-ID and feature-based decisions, not a driver-name check.
- Keep Qualcomm System as default. Test Turnip per game only after the System baseline passes.
- Tune descriptor pools, upload chunking, image-cache ceilings and command batch sizes from measured headroom and frame timings.
- Never evict live or in-flight resources; never use storage-backed pages as if they were extra physical RAM.
- Treat 30 FPS and lower thermals as test goals, not guarantees.

### Gate 5 — updates/DLC and regression
- Ensure base, update and DLC build/version identities participate in pack and shader/pipeline cache identity.
- Test base-only, base+update, base+DLC and base+update+DLC where fixtures exist.
- Test resource ownership across module load/unload and cache invalidation without touching saves/user data.
- Report coverage per tested title/build; no universal compatibility claim without a representative runtime test matrix.

## What is blocked on device evidence

The target phone's actual Vulkan properties and a reproducible game/self-test failure are not present in this repository audit. Consequently, it is unsafe to change shader feature declarations, descriptor alignment, subgroup handling, memory limits, or driver-specific fast paths yet. These are device-measured implementation tasks, not documentation guesses.

## Current implementation status

This audit does not claim that the missing virtual-pool GPU mapping, retail-game draw correctness, full guest-service coverage, Adreno 810 shader answers, or all update/DLC combinations are implemented. The next code patch must address one reproduced gap, include a focused regression test, pass the host build, and then be validated on the target phone.
