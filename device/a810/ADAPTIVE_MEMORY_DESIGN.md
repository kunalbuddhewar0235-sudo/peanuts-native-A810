# A810 graphics-translation and adaptive-memory implementation contract

Target: Nothing Phone 3a, Snapdragon 7s Gen 3 / Adreno 810, Android 17, 8 GB RAM.
Priority: stable graphics, bounded memory use and consistent frame pacing.

## Scope decision

Do not build a CPU instruction translator or CPU JIT as part of this A810 graphics project. The game's ARM64 CPU code is executed natively by the host's ARM64 runtime. The work here is the graphics translation/replay path:

1. Translate Nintendo Switch NVN graphics commands and resource semantics into Android Vulkan operations.
2. Translate Switch Maxwell/Ampere shader programs into Vulkan-compatible SPIR-V for the target driver's capabilities.
3. Manage images, buffers, descriptors, pipelines, uploads, synchronization and presentation without losing guest-visible ordering or contents.

This does not mean Switch and Android have identical operating systems or ABIs. Existing host/runtime handling still has to provide the required guest services, but CPU instruction translation is not the optimization target here.

## Universal Switch 1 content compatibility

The required product target is one shared Switch 1 graphics translation backend for base games, installed game updates, patches and DLC. Do not fork the graphics backend per title or assume that a base-game profile alone describes the installed content set.

### Android execution architecture

The Android port takes over the guest NVN entry points and replays their recorded command stream through Vulkan. This is not a binary port of Nintendo's GM20B kernel driver, and it does not need to reproduce unused NVIDIA device nodes or ioctls. The host must implement the NVN-visible semantics and only the guest service calls that are actually required; Vulkan device memory, queue submission, fences and Android presentation are handled by the host backend. Keep the `nvdrv` failure stubs for paths that are intentionally unsupported clearly reported rather than pretending that a complete `nvservices` stack exists.

### Content and version identity

- Resolve the effective title identity and installed content set using the upstream emulator's canonical content metadata and precedence rules.
- Treat base content, updates, add-on content and their version/build identifiers as distinct inputs to compatibility and cache identity.
- Do not hard-code a single update or DLC version into a graphics profile.
- Invalidate or segregate shader, pipeline and derived-resource caches when executable, shader, firmware/runtime, graphics backend or relevant content-version identity changes.
- Preserve correct ownership and lifetime for resources created by base content and by update/DLC modules; do not let one module's teardown invalidate resources still referenced by another.
- Keep saves and user data outside graphics-cache cleanup and never delete them during cache invalidation.

### Shared backend and profile policy

- Implement NVN-facing semantics and Switch nvdrv/nvhost-style services once in the shared backend.
- Use per-title or per-version profiles only for measured compatibility workarounds. A profile may tune safe limits or disable a proven-broken optional path; it must not substitute for missing API/command support.
- Unknown titles and new updates must take a conservative generic path, report unsupported operations clearly, and avoid unsafe guesses.
- Profile matching must use stable title/content identifiers and explicit version constraints; never match only on a display name.
- Keep game-specific exceptions isolated, documented, testable and removable when upstream fixes make them unnecessary.

### Compatibility validation

- Maintain a machine-readable test manifest covering every discovered Switch 1 title profile in the upstream database.
- For each available test fixture, validate base-only, base-plus-update, base-plus-DLC and base-plus-update-plus-DLC content combinations where applicable.
- Exercise shader-cache versioning, pipeline-cache invalidation, resource lifetime across module boundaries, GPU synchronization and presentation after content changes.
- Add regression fixtures for titles with unusual NVN usage, large render targets, streaming textures, geometry workloads, compute workloads and heavy memory pressure.
- Report coverage honestly: a profile-presence check or successful APK build is not proof that every game, update or DLC works. Full-library compatibility requires per-title runtime testing and ongoing regression coverage.

## Graphics work priorities

1. Audit the current NVN command coverage and identify unsupported or partially implemented commands.
2. Audit shader translation correctness and SPIR-V validation for Adreno 810's reported Vulkan features and limits.
3. Profile CPU-side command recording separately from GPU execution; optimize the graphics path without changing guest CPU instruction semantics.
4. Add safe chunking to graphics work only: bounded command-recording/replay batches, incremental uploads and frame-spread cache pruning.
5. Preserve command order, barriers, semaphores, fences, resource lifetime, image layouts, formats, mip levels, render-target contents and guest-visible completion.
6. Test each graphics feature with focused self-tests and representative game scenes before enabling it broadly.

## Device-specific memory profile\n\nThe target has 8 GiB physical RAM and an Adreno 810 unified-memory Vulkan path; it must not be treated like a phone with dedicated VRAM. The current Luigi's Mansion 3 overlay uses `low_ram_place_part_mb=256` and `low_ram_img_cache_max_mb=1024`. These are per-title Android low-RAM hooks, not fixed allocations. The image-cache limit continues to be constrained by measured `MemAvailable`, Vulkan heap budget/usage and PSI. The guest Switch app-pool and heap profile remain unchanged.\n\n## Adaptive memory policy

Use adaptive allocation to work within the requested game/runtime compatibility budget of up to 4 GB where the title permits it. This is a planning budget, not a physical-RAM partition or a verified hard cap on total Android process RSS/PSS. Leave the remaining physical RAM as headroom for Android, the emulator APK process, Vulkan/driver allocations and other services. APK installation files use storage, while the running APK process consumes RAM. Enforce subsystem budgets only through coordinated measurements, not by blindly capping guest address space or Vulkan allocations. Every allocation must remain bounded by measured Android process headroom and Vulkan heap budget; reported free RAM is not automatically available to the app.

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

The upstream Android backend already contains NVN-to-Vulkan replay, guest pool placement, image allocation, draw/dispatch replay, shader-library loading, synchronization and presentation code. The A810 overlay currently supplies conservative per-title memory defaults and a separate guest-memory accounting foundation; that standalone module is not linked into the production APK. The CI build is a diagnostic build and its host-side tests are not proof of successful game execution on the Nothing Phone 3a. Device validation must establish Vulkan feature support, actual driver identity, shader coverage, memory headroom, sustained thermals and game-scene correctness before any A810-specific fast path is enabled.
