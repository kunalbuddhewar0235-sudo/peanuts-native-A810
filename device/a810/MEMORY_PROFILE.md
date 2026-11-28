# A810 / 4 GB working-set profile — design note

Status: design only; not wired into runtime yet.

## Device facts
- SoC: Qualcomm Snapdragon 7s Gen 3
- GPU: Adreno 810
- Physical RAM: 8 GB
- Android reports substantial OS and vendor memory use; available memory is dynamic.

## Budget policy
The 4 GB target is a soft ceiling for the emulator process working set, not a promise that 4 GB is available to it. The runtime must query Android memory pressure and lower optional caches before critical allocations fail.

Priority order:
1. Preserve process stability and avoid Android low-memory-killer termination.
2. Bound shader and pipeline caches.
3. Bound decoded texture and transient render-target caches.
4. Avoid duplicate staging copies; release staging buffers promptly.
5. Use file-backed mappings only where the existing allocator and access pattern support them; treat them as storage-backed, not as extra RAM.
6. Log allocation category, requested bytes, resident bytes where measurable, cache evictions, and failure reason.

## Not yet safe to implement as fixed numbers
Exact per-pool limits require inspection of upstream allocators and measurements on the target phone. Do not set a single 4 GB hard allocation cap or blindly tune DM_MEM_FILEBACK_* variables without tracing their implementation.

## Acceptance tests
- Baseline and profile builds compile.
- Unit tests cover budget accounting, overflow, allocation failure and cache eviction.
- No regression in startup/readiness checks.
- Repeatable game tests at launcher, loading, intro and gameplay.
- Compare peak PSS/RSS, Android kill/OOM evidence, frame pacing and visual correctness.
