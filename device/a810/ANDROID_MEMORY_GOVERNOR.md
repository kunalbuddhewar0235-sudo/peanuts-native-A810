# Android Memory Governor — Stability Design (Adreno 810)

Status: the Android build overlay now wires both a process-aware texture-cache retention target and a dispatch-wide Vulkan allocation admission governor. This is not a hard cap on every byte in the process: native CPU heaps, Java allocations, and allocations outside the replay's Vulkan dispatch are not directly intercepted. The 4 GiB value is not a reserved allocation.

## Goal

Keep Android responsive while reducing Switch-runtime out-of-memory failures. The governor must prefer a controlled reduction in game-side cache growth over system-wide memory pressure, launcher restarts, or abrupt process death.

Target context: Android on an 8 GB physical-RAM device with Adreno 810. The design is conservative and must be validated on the actual phone before enabling device-specific thresholds.

## Non-negotiable rules

1. Do not reserve all RAM for the game. Android, SurfaceFlinger, the launcher, input, audio, and background services need headroom.
2. Do not use a fixed "4 GB GPU RAM" setting. Physical RAM, Android process memory, and Vulkan heap budget are different quantities.
3. Do not treat `MemAvailable` or `ActivityManager.MemoryInfo.availMem` as memory owned by the game. They are system-wide signals and include reclaimable memory.
4. If `VK_EXT_memory_budget` is available, use its per-heap budget/usage as a GPU allocation signal, not as a substitute for system RAM telemetry. If absent, mark the signal unavailable; do not fabricate it.
5. Never evict memory still referenced by an in-flight command buffer, fence, descriptor, image view, or guest-visible NVN object. Defer destruction until the relevant GPU work completes.
6. Do not kill Android processes, change LMK policy, write privileged sysctls, or disable Android services.
7. Do not silently fall back to unsafe allocations when telemetry is missing. Use the conservative profile and record why.

## Signals to collect

- Physical RAM total and system available RAM (Android `ActivityManager.MemoryInfo`; optionally corroborate with `/proc/meminfo` where permitted).
- Android `lowMemory` and `threshold` flags/values.
- Runtime process PSS/RSS and native allocation estimates, sampled without blocking render or guest threads.
- Vulkan physical-device memory heaps and types.
- `VK_EXT_memory_budget` budget and usage, only when extension is enabled and the driver reports it.
- App lifecycle and Android trim-memory callbacks, where the app integration exposes them.
- Allocation failures, Vulkan result codes, and cache hit/miss/eviction counts.

Each sample must carry a timestamp and validity flag. Missing/stale signals must not be interpreted as zero usage or unlimited headroom.

## Budget policy

Compute independent limits for (a) process working set, (b) Vulkan heap allocations, and (c) reclaimable caches. Never add these limits together as if they were separate pools of physical RAM.

- Establish a configurable Android safety reserve from measured device data. The reserve is a floor for the system, not a promise that Android will never use more.
- `memory_governor.c` remains a host-tested policy/state-machine prototype; it is not called by the Vulkan dispatch hook. The active allocation admission path is `runtime-vk-memory.h` and its separately tested arithmetic in `runtime-memory-policy.h`.
- The active hook checks process RSS, tracked Vulkan live/pending bytes, and system `MemAvailable` at each Vulkan allocation request. Vulkan heap budget remains separately consumed by the upstream texture-cache policy; it is not added to RSS.
- Keep a separate emergency margin; stop speculative/pre-warming allocations before reaching it.
- Recompute on memory-pressure callbacks and periodically at safe points. Avoid frequent oscillation with hysteresis and minimum dwell time.
- If `lowMemory` is true, available memory falls below Android's reported threshold plus the safety margin, or Vulkan heap budget is nearly exhausted: enter PRESSURE mode immediately.
- If telemetry is invalid, stale, or inconsistent: enter CONSERVATIVE mode.

The runtime defaults are a 4 GiB process-RSS ceiling, a separate 4 GiB tracked Vulkan-allocation ceiling, and a 1 GiB `MemAvailable` reserve. These are conservative starting values, not device-calibrated guarantees. The older pure policy prototype's 512 MiB/1 GiB hysteresis thresholds and 256 MiB Vulkan-headroom warning are not currently wired into the dispatch admission decision.

## Implemented runtime slice: process-aware texture-cache growth

The A810 build overlay patches the pinned Vulkan replay's `vka_texlimit.h` and `vka_tex.c` before the Android build:

- Samples the game's process `VmRSS` from `/proc/self/status` on the existing texture-cache limit-update cadence.
- Applies `DM_VK_PROCESS_CACHE_CAP_MB` (default 4096 MiB) as an additional *retained-cache target*: current cached image bytes plus the remaining process RSS headroom. The upstream prune path may allocate an image before the next cache prune, so this is not a pre-allocation rejection gate.
- Retains the upstream independent `MemAvailable`, PSI, Vulkan heap-budget, working-set, floor, and fence-safe eviction rules.
- `DM_VK_PROCESS_CACHE_CAP_MB=0` disables this additional ceiling.

This is a real runtime cache-retention control, but **not a hard 4 GiB process limit or an allocation gate**. It cannot prevent guest placed-memory pools, native heaps, stacks, shader compilation, staging allocations, or other non-texture allocations from taking the process above 4 GiB. The existing 512 MiB texture-cache floor and protected working set can also take precedence over the soft target. Do not describe this change as a total process-memory cap or guaranteed OOM prevention.

## Implemented runtime slice: dispatch-wide Vulkan allocation admission

The A810 overlay adds `a810_runtime_vk_memory.h` to the pinned Android Vulkan replay and installs wrappers around the device dispatch's `vkAllocateMemory` and `vkFreeMemory` immediately after device entry points are loaded.

- Every Vulkan device-memory allocation made through that replay dispatch after installation is admitted and tracked by its exact `VkMemoryAllocateInfo.allocationSize`. This covers guest placed pools, image backing, scratch/staging buffers, and other replay allocations that use the shared dispatch table.
- Concurrent requests are accounted as pending bytes before the driver call. Successful allocations move from pending to live accounting; failed allocations roll back; `vkFreeMemory` releases the matching live entry.
- Before admitting growth, the hook samples process `VmRSS` from `/proc/self/status` and system `MemAvailable` from `/proc/meminfo`. Missing telemetry fails closed for new Vulkan allocations rather than being treated as unlimited memory.
- Defaults are `DM_VK_RUNTIME_CAP_MB=4096`, `DM_VK_RUNTIME_VK_CAP_MB=4096`, and `DM_VK_RUNTIME_RESERVE_MB=1024`. The process-RSS ceiling and tracked Vulkan-allocation ceiling are checked independently; the request must also fit above the Android available-memory reserve. Existing live Vulkan bytes are not added to RSS because mapped pages may already be resident in RSS. Only the pending/new allocation growth is projected against each ceiling. Set a cap to `0` only for diagnostics, not as the normal profile.
- A rejected request returns `VK_ERROR_OUT_OF_DEVICE_MEMORY` before calling the driver and logs the reason. The existing texture-cache governor remains responsible for its own fence-safe cache pruning.

**Scope limitation:** RSS and Vulkan allocation bytes are deliberately not added together because RSS may already include mapped Vulkan pages. The two independent 4 GiB ceilings avoid that double-counting, but are not a mathematically exact combined 4 GiB cap. This hook is per runtime process, not a shared quota across multiple simultaneously running game processes. Native `malloc`/`new`, Java allocations, non-Vulkan driver internals, and Vulkan allocations made outside this dispatch are not directly accounted. The integration therefore improves real runtime admission control and diagnostics; it does not guarantee that total process memory can never exceed 4 GiB or prevent every OOM. An essential guest allocation rejected by the policy can still make a game fail to load, so title testing is required.

## Pressure states and actions

| State | Entry condition | Allowed response |
|---|---|---|
| NORMAL | Valid telemetry; comfortable headroom | Normal bounded allocations; no unbounded caches |
| CONSERVATIVE | Missing/stale telemetry or headroom approaching reserve | Disable speculative uploads/prewarming; lower cache growth limits |
| PRESSURE | Android low-memory signal, reserve breach, or Vulkan budget pressure | Stop optional allocations; trim reclaimable caches; reduce texture/shader cache retention |
| CRITICAL | Allocation failure or imminent system reserve breach | Reject/defer nonessential allocations cleanly; drain completed work; release only unreferenced resources; surface a diagnostic reason |

Recovery must require headroom above the entry threshold by a hysteresis margin for a sustained interval. Do not jump directly from CRITICAL to NORMAL.

## Reclamation order

1. Drop unused CPU-side decoded assets and temporary staging buffers.
2. Evict least-recently-used shader/pipeline cache entries that are not in use.
3. Evict unreferenced texture/image cache entries after last-use fences complete.
4. Release completed transient upload/readback buffers and pools.
5. Reduce future texture/streaming residency and defer optional work.

Never evict live guest memory, active render targets, resources referenced by pending GPU work, or resources still reachable through NVN object handles. Cache eviction must not invalidate persistent on-disk shader caches unless the cache format/version changes.

## Allocation and failure handling

- Check allocation sizes and arithmetic for overflow before calling Vulkan.
- Track allocation ownership, heap/type, lifetime, and last-use fence.
- Handle `VK_ERROR_OUT_OF_DEVICE_MEMORY` and `VK_ERROR_OUT_OF_HOST_MEMORY` as explicit state transitions; do not blindly retry the same request.
- Retry only after a meaningful reclamation step and only when the resource is safe to recreate.
- Keep guest-visible behavior deterministic: if an essential allocation cannot be satisfied, report a controlled game/runtime error rather than corrupting memory or silently substituting an incompatible resource.
- Record the requested size, heap, budget/usage snapshot, process memory snapshot, pressure state, and reclamation result.

## Luigi's Mansion 3 validation

Use the existing low-RAM test profile as a baseline; do not change its values without new logs:

- `low_ram_place_part_mb=256`
- `low_ram_img_cache_max_mb=1024`

Run the same game build, update/DLC set, save, scene, graphics driver, resolution, and test sequence for each comparison. Capture logs before launch, during loading, after entering gameplay, and after a repeat scene transition. A single successful launch is not sufficient.

Pass criteria:
- Android remains responsive and the launcher does not restart.
- No runtime OOM, Vulkan allocation failure, device loss, or GPU use-after-free.
- Cache trimming never destroys in-flight resources.
- Repeated load/scene transitions do not show monotonically growing process or Vulkan heap usage without a bounded plateau.
- Performance degradation under pressure is graceful and logged.
- Qualcomm System driver remains a tested fallback; Turnip is evaluated separately.

## Required implementation sequence

1. Add telemetry and structured diagnostics only; verify readings against Android system tools on the phone.
2. Add a pure policy/state-machine module with host-side unit tests and synthetic telemetry cases. (Prototype code and a CI test workflow are now present.)
3. Integrate Android trim-memory and lifecycle signals without doing heavy work on callback threads.
4. Add bounded cache controls and fence-safe deferred reclamation.
5. Add allocation-failure handling and pressure-state diagnostics.
6. Validate on the phone with Qualcomm System driver first, then test Turnip independently.

Do not combine this work with shader translation changes or virtual-pool mapping changes in one patch. Keep each change reviewable and bisectable.


## Android callback and Vulkan heap admission integration

The follow-up overlay `apply-android-runtime-memory.py` now wires the policy to the actual Android game process:

- `NxApp` runs in each application process, including `:game`. It samples `ActivityManager.MemoryInfo` (available, total and low-memory threshold) and `Debug.getPss()`, then forwards the sample through the already-loaded `Native` JNI bridge. It publishes again after a game activity resumes and on `onTrimMemory()` / `onLowMemory()`.
- The native runtime continues to sample live `VmRSS` and `MemAvailable` at each Vulkan allocation admission. A fresh Java PSS sample is used as an additional process-footprint signal; a Java sample older than 30 seconds is ignored. The configured Android reserve is never lower than the OS-reported low-memory threshold.
- Android trim levels lower the reclaimable texture-cache target (12.5% at UI-hidden, 25% at background) and enable the existing GPU-only image shrink path. The callback only publishes an atomic pressure level; eviction remains on the render thread.
- The existing pruner checks image holds, pending writes, the protected working set, last-use fences and completed GPU timeline values before destroying an image. The callback thread never frees Vulkan resources directly.
- When `VK_EXT_memory_budget` is enabled, the allocation hook queries the target heap's budget/usage and accounts for concurrent pending allocations on that heap before calling the driver. If the extension is unavailable, the upstream texture-cache heap-budget policy remains the fallback; if it is advertised but its query cannot be made, new Vulkan allocations fail closed.

The process-RSS ceiling and tracked Vulkan-allocation ceiling remain **independent 4 GiB admission limits**, not a sum: RSS can already include mapped Vulkan pages. The hook covers Vulkan allocations routed through this replay's device dispatch. It does not intercept arbitrary Java objects, every native `malloc/new`, non-Vulkan driver internals, or allocations made by other processes. It is therefore a real allocation gate for the replay's Vulkan memory plus pressure-aware cache reclamation, but not a kernel-enforced universal 4 GiB process limit. The game may still reject an essential allocation; device testing is required before changing defaults or calling this release-ready.
