# Global Snapdragon 7s Gen 3 compatibility layer

Status: the generic upstream runtime memory policy is already present and built. This repository has not yet added an A810-specific runtime memory or Vulkan policy change. The remaining A810 work is device measurement, regression coverage, and evidence-based tuning; no unverified C/C++ change is presented as implemented.

## Scope

This is a device-wide policy for every supported title, not a Luigi's Mansion 3 patch. It must preserve per-title guest ABI, memory layout, shader behaviour and known workarounds. Device policy is shared; guest requirements remain title-specific.

Target: Snapdragon 7s Gen 3 / Adreno 810 / Android ARM64 / 8 GB physical RAM. Engineering objective: keep the emulator process working set around or below 4 GiB where the title and Android memory pressure allow it. This is a soft, measured target, never a fixed guest heap size or guaranteed free-RAM amount.

## Layer boundaries

1. **Device capability detection** — query Android RAM class, Vulkan physical-device properties, heap sizes/budgets where extensions are available, driver identity/version and memory-pressure signals. No hard-coded assumption that every Adreno 810 device/driver behaves identically.
2. **Global host-memory policy** — use upstream low-RAM and texture-pressure policy. Adapt cache ceilings and placement chunk sizes to measured budget/PSI; reduce reclaimable caches before critical allocations fail.
3. **Pool placement and file-backed memory** — retain upstream pool classification and safety hooks. File-back only pools proven CPU-read-mostly and never GPU-visible. Account for conversion copies, storage reservation, page faults and temporary peak memory. Disable/fallback to anonymous mapping on unsupported filesystems or errors.
4. **Vulkan/Adreno compatibility** — device/driver capability gates for optional extensions and format/features; conservative fallback paths. Do not ship speculative driver hacks or replace Turnip/system driver selection globally.
5. **Per-title guest profile** — preserve title-specific app_pool, mem_used, reserve, alias, stack, system-resource and shader settings. Generic host policy must not rewrite guest memory semantics.
6. **Telemetry and rollback** — log detected device/driver, effective limits, per-pool bytes, cache residency/evictions, allocation failures, PSI, PSS/RSS and selected fallback. Every experimental policy must be switchable off.

## Memory-budget controller

The controller must derive a conservative soft target from:
- Android total RAM and current memory availability;
- Vulkan heap budget/usage if supported (otherwise conservative fallback);
- process PSS/RSS and recent peak;
- Linux PSI memory pressure when readable;
- active title's guest-layout requirements and currently live Vulkan resources.

The controller must reserve headroom for Android, graphics driver allocations, transient copies, audio, JIT/rewriter and UI. It must never equate guest address-space reservation with resident physical memory.

Actions, in order:
1. stop cache growth and trim reclaimable shader/pipeline entries;
2. trim eligible decoded texture/image caches and defer nonessential prewarm;
3. reduce optional staging/transient duplication and release completed upload buffers promptly;
4. choose smaller placement chunks for future allocations, never split an active resource unsafely;
5. opt eligible CPU-only pools into upstream file-backed policy only when peak-copy overhead is budgeted;
6. return a clear allocation failure rather than corrupting guest memory or forcing Android into an OOM kill.

## Global defaults versus per-game overrides

Global defaults should be safe and adaptive. A title override is permitted only with reproducible evidence and a documented reason. No global cap may silently shrink a game's required app pool, stack region, alias region or guest heap.

Luigi's Mansion 3 is one regression case, not the template for all games. Its documented 4 GiB guest layout must remain a title profile. Other titles retain their own profile values.

## Incremental implementation gates

### Gate 0 — upstream baseline
- Import and pin upstream commit and preserve its license/NOTICE files.
- Record the exact upstream revision and toolchain.
- Build the untouched Android APK/native libraries.
- Run upstream host tests and profile validation.

### Gate 1 — device inventory, no runtime behaviour change
- Add diagnostic output for SoC/GPU/driver/Vulkan properties and memory budget availability.
- Add tests for missing Vulkan extensions and unavailable PSI.
- Confirm diagnostics do not change game behaviour.

### Gate 2 — adaptive cache policy
- Reuse and audit upstream `vka_lowram.h` and `vka_texlimit.h`.
- Add Adreno 810 device profile only if existing generic detection is insufficient.
- Unit-test budget boundaries, pressure hysteresis, cache eviction and overflow.

### Gate 3 — file-backed pool policy
- Audit `DM_MEM_FILEBACK` and pool-kind classification.
- Prove that selected pools are never bound to GPU-visible resources.
- Measure conversion peak memory and I/O latency.
- Keep per-title RAM-saver toggle and safe anonymous-memory fallback.

### Gate 4 — Vulkan compatibility
- Inventory Adreno 810 extension/format limits from the real device.
- Add only narrowly gated workarounds backed by failing tests/logs.
- Test both system driver and user-selected compatible driver where supported.

### Gate 5 — all-title regression
- Validate profile generation for every title.
- Run startup smoke tests for every game where test data is available.
- Maintain a compatibility matrix: title/version, boot, loading, intro, gameplay, peak PSS, GPU memory, FPS/frame pacing, visual/audio defects and exit reason.
- Do not claim all games work merely because the shared layer builds.

## Rollback and release requirements

- Every gate lands as a separate commit/PR.
- Global policy has a master disable switch and individual feature flags.
- Preserve upstream defaults and the original GPU driver path.
- Release only after Android builds and device A/B tests pass.
- Never bundle Nintendo firmware, keys, copyrighted game data or title dumps.
