# A810 graphics-translation and adaptive-memory implementation contract

Target: Nothing Phone 3a, Snapdragon 7s Gen 3 / Adreno 810, Android 17, 8 GB RAM.
Priority: stable graphics, bounded memory use and consistent frame pacing.

## Scope decision

Do not build a CPU instruction translator or CPU JIT as part of this A810 graphics project. The game's ARM64 CPU code is executed natively by the host's ARM64 runtime. The work here is the graphics translation/replay path:

1. Translate Nintendo Switch NVN graphics commands and resource semantics into Android Vulkan operations.
2. Translate Switch Maxwell/Ampere shader programs into Vulkan-compatible SPIR-V for the target driver's capabilities.
3. Manage images, buffers, descriptors, pipelines, uploads, synchronization and presentation without losing guest-visible ordering or contents.

This does not mean Switch and Android have identical operating systems or ABIs. Existing host/runtime handling still has to provide the required guest services, but CPU instruction translation is not the optimization target here.

## Graphics work priorities

1. Audit the current NVN command coverage and identify unsupported or partially implemented commands.
2. Audit shader translation correctness and SPIR-V validation for Adreno 810's reported Vulkan features and limits.
3. Profile CPU-side command recording separately from GPU execution; optimize the graphics path without changing guest CPU instruction semantics.
4. Add safe chunking to graphics work only: bounded command-recording/replay batches, incremental uploads and frame-spread cache pruning.
5. Preserve command order, barriers, semaphores, fences, resource lifetime, image layouts, formats, mip levels, render-target contents and guest-visible completion.
6. Test each graphics feature with focused self-tests and representative game scenes before enabling it broadly.

## Device-specific memory profile\n\nThe target has 8 GiB physical RAM and an Adreno 810 unified-memory Vulkan path; it must not be treated like a phone with dedicated VRAM. The current Luigi's Mansion 3 overlay uses `low_ram_place_part_mb=256` and `low_ram_img_cache_max_mb=1024`. These are per-title Android low-RAM hooks, not fixed allocations. The image-cache limit continues to be constrained by measured `MemAvailable`, Vulkan heap budget/usage and PSI. The guest Switch app-pool and heap profile remain unchanged.\n\n## Adaptive memory policy

Use adaptive allocation rather than a fixed 4 GB ceiling. Every allocation must remain bounded by measured Android process headroom and Vulkan heap budget; reported free RAM is not automatically available to the app.

Track these separately:
- Vulkan device-local allocations and image/pipeline caches;
- staging, upload and readback allocations;
- guest-backed graphics resources and aliases;
- native host allocations;
- Android process and system memory pressure.

Grow allocations incrementally and check every result. Under pressure, reclaim only reconstructible data first: stale pipeline/shader cache entries, completed staging buffers and safely evictable texture-cache entries. Never evict live render targets, GPU-written contents that have not been preserved, resources referenced by in-flight submissions, or guest-visible memory. If the active graphics working set cannot fit, report the failing allocation/domain and fail safely rather than corrupting the frame or repeatedly evicting and re-uploading active resources.

File-backed memory is a backing mechanism, not extra physical RAM. Include its page-cache and I/O costs in measurements.

## Graphics chunking constraints

- NVN/Vulkan replay batches may yield only at safe command boundaries and must preserve all ordering and synchronization semantics.
- Texture/buffer transfers may be split into bounded pieces only when formats, layouts, offsets, pitches, mip levels and completion semantics remain identical.
- Cache pruning must preserve current/live images and all resources referenced by pending GPU work.
- Every chunk has a bounded work/time target; never split an operation whose semantics require atomic completion.

## Measurements required before tuning

Capture Vulkan heap size/budget, allocation failures, image and pipeline cache bytes/hits/evictions/re-uploads, in-flight resource counts, staging bytes, command-recording time, GPU time, frame p50/p95/p99, Android process PSS/RSS and thermal state. Compare identical scenes, driver, resolution and duration.

## Current status

This is a design contract, not a claim that a new allocator or graphics chunk scheduler has already been implemented. The existing upstream adaptive Vulkan image-cache policy is being configured through the reproducible A810 profile overlay; the standalone four-pool accounting module is not linked into the production APK. Runtime changes must be made in canonical upstream graphics source or a reproducible overlay, with regression tests and an APK build. The existing A810 baseline workflow builds a diagnostic test APK; it does not prove game compatibility.
