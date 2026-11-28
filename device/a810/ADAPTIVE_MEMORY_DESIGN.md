# A810 adaptive-memory implementation contract

Target: Nothing Phone 3a, Snapdragon 7s Gen 3 / Adreno 810, Android 17, 8 GB physical RAM.

## Decision

Use adaptive allocation. There is no fixed 4 GB hard cap. The engine may grow its working set when a title requires it, but every allocation is bounded by live Android memory headroom and the Vulkan heap budget.

## Required accounting domains

Track these independently; never add them together as if they were one interchangeable pool:

- guest address space and guest-backed pages;
- native host allocations and translated-code cache;
- Vulkan device-local allocations and image/pipeline caches;
- staging/upload/readback allocations;
- Android process and system memory pressure.

## Allocation policy

1. Query Android memory pressure and Vulkan heap/budget data at startup and periodically during play.
2. Set soft targets from measured headroom; do not hard-code a 4 GB ceiling or assume all reported free memory is available to the app.
3. Grow allocations incrementally. Check every allocation result and retain a recoverable failure path.
4. Under pressure, reclaim only reconstructible data first: stale shader/pipeline cache entries, unused translation blocks, completed staging buffers and safely evictable texture cache entries.
5. Never evict live render targets, GPU-written contents that have not been preserved, resources referenced by in-flight submissions, or guest-visible memory.
6. If the live working set cannot fit, report the exact failing allocation/domain and fail safely. Do not silently discard game state or repeatedly evict and re-upload the active scene.
7. File-backed memory is a backing mechanism, not extra physical RAM. Include its page-cache and I/O costs in measurements.

## Chunked execution constraints

- CPU execution batches must end only at translator-defined safe boundaries and preserve guest exceptions, atomics, memory ordering and thread scheduling.
- NVN/Vulkan replay batches must preserve command order, barriers, semaphores, fences and guest-visible completion.
- Texture streaming may split transfers, but must preserve format, layout, mip, copy and lifetime semantics.
- Every batch has a bounded work/time target and can yield; no arbitrary splitting of guest instruction streams.

## Measurements required before tuning

Capture Android process PSS/RSS, Vulkan heap size and budget, allocation failures, cache bytes/hits/evictions/re-uploads, in-flight resource counts, CPU translation cache bytes, frame p50/p95/p99, GPU time and thermal state. Compare identical scenes and builds.

## Current status

This file is the design contract only. It does not implement an adaptive allocator or chunk scheduler. Runtime changes must be made in the canonical upstream source/overlay, accompanied by tests and an APK build. The existing A810 baseline workflow is triggered by changes under device/a810 and produces a diagnostic test APK; it does not prove game compatibility.
