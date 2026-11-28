# A810 memory optimization: implementation boundary and validation

Target: Nothing Phone 3a, Snapdragon 7s Gen 3 / Adreno 810, 8 GB RAM.

This document maps the proposed Switch-game memory techniques to changes that an emulator host can safely make. It distinguishes host-side resource management from changes that require modifying a game's own engine or assets.

## Implementable in the emulator

| Technique | Host-side implementation | Safety / status |
|---|---|---|
| Nearby-world / cell streaming | Bound emulator-owned caches and release resources after the GPU has finished using them. The host cannot decide which world cells, NPCs, physics objects, or distant LODs the guest game loads. | Existing adaptive Vulkan image cache is the safe host-side mechanism. World streaming remains game-engine controlled. |
| Mipmap streaming | Preserve mip levels and layouts supplied by the game; avoid duplicate image data and unnecessary staging copies. The game controls when higher-resolution mip levels are requested. | Do not synthesize or discard mip levels globally; that can change sampling and break titles. |
| ASTC / texture compression | Keep supported ASTC Vulkan formats native where the device reports support; avoid unnecessary decompression/recompression and duplicate staging copies. | Do not force ASTC on other formats or change texture dimensions globally. |
| Audio streaming | Keep host audio queues bounded and release decoded data when its output lifetime ends. | Do not recompress guest audio or change sample formats without per-codec compatibility tests. |
| Asset reuse | Reuse compatible Vulkan resources and safely share zero-initialized GPU image backing where Vulkan aliasing rules and the device profile permit it. | Existing zero-share path is guarded; GPU-written resources must get private memory before their first write. |
| Memory pools / fragmentation | Reuse guest pool mapping and placement machinery; use file-backed clean guest pages only for supported pool kinds and preserve GPU-visible ranges. | Do not impose guessed fixed-size buckets on all guest allocations. |
| Asset density reduction | No generic host-side equivalent. | Removing NPCs, props, animations, or debris changes game behavior and requires game-specific patches/assets. |
| Hidden transition / airlock pauses | No generic host-side equivalent. | The emulator cannot safely insert loading pauses into arbitrary game logic. |

## Existing protections to preserve

- The Vulkan image cache measures Android `MemAvailable`, Vulkan heap budget when available, and Linux memory PSI.
- Recently used scene images are protected as the working set. Do not evict images still referenced by a pending submission.
- GPU-written images are not treated as re-uploadable CPU textures. The zero-share path gives an image private backing before its first write.
- Prefer the adaptive cache over fixed `DM_VK_IMG_LIMIT_MB`; a hard cap can evict the scene working set and cause upload thrash.
- Retain the conservative Qualcomm zero-share color-image cap. Do not set `DM_VK_ZSHARE_MAX_MB=0` on this Adreno target: upstream documents a GPU hang when very large color images were shared on a Qualcomm Adreno 740. This is not proof of an A810 failure, but it is reason not to remove the guard without A810 measurements.
- File-backed memory is storage-backed paging, not additional physical RAM. Keep default shader-only behavior unless a separate texture-pool A/B test demonstrates that flash I/O and major faults do not hurt loading or gameplay. Texture pools can write streamed game data to flash.

## A810 validation gates

1. Run `t_android_texlimit` for adaptive limits, PSI hysteresis, working-set retention, and pruning behavior.
2. Run `t_android_zshare` for zero-share eligibility, reference counting, accounting, and the Qualcomm-safe 32 MiB default cap.
3. Build and verify the ARM64 APK package, required native libraries, and signature.
4. On the actual phone, run the same Luigi's Mansion 3 scene with `DM_VK_IMG_DIAG=5`. Record cache bytes, working-set bytes, MemAvailable, PSI, image creation/eviction counts, FPS, frame time, temperature, and exit stage.
5. Change one memory policy at a time. Do not claim an OOM fix until repeated same-scene device runs complete without the previous failure.

## Explicit non-goals

This change set does not rewrite guest game code, build a universal world-cell streaming system, remove NPCs or physics objects, insert loading-screen pauses, or guarantee all Switch games run. Those changes are game-specific and cannot be inferred safely from emulator graphics or memory logs.
