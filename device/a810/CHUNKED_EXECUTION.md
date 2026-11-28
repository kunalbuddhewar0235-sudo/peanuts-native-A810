# A810 chunked GPU execution rollout

## What is already present upstream

The pinned Peanuts Native source already has two chunk-oriented mechanisms:

- `dm/gfx/vk_android/vka_texlimit.h` defines a bounded, frame-spread texture-cache prune policy. `DM_VK_PRUNE_MS` limits replay-thread time spent evicting images in one frame; the prune continues on later frames until its target is reached.
- `dm/gfx/nvn/nvn_cmdarena.h` grants NVN command-recording memory in reusable chunks across four lanes and returns unused tails when a recording ends safely.

These are not a complete CPU/GPU translation scheduler. They are existing GPU memory and command-memory chunking mechanisms. Do not describe them as a new CPU instruction translator.

## A810 rollout

Target: Nothing Phone 3a, Snapdragon 7s Gen 3 / Adreno 810, 8 GB RAM. Stability is more important than peak throughput.

### First experiment: spread image-cache eviction

Use the existing live control channel; do not rebuild or change the guest memory layout for this test.

1. Start the game and wait until it reaches a stable scene.
2. Send this line to the app's live control file (`ctl.txt`):
   ```
   env DM_VK_PRUNE_MS=1
   ```
3. Confirm the log reports that the switch was applied at a frame boundary.
4. Capture 60 frames with the existing control command:
   ```
   capture 60
   ```
5. Request a statistics snapshot:
   ```
   stats
   ```
6. Record frame-time spikes, GPU time, image-cache bytes, number of images evicted, and any repeated uploads. Stop the game if it crashes, shows corrupted/missing render targets, or repeatedly falls back to the launcher.

The upstream documentation reports a 3 ms experiment on Adreno 740 / Turnip, but explicitly says Qualcomm Android behaviour was not measured there. Therefore 1 ms is only a cautious first measurement point, not a validated A810 optimum. Compare 0 (baseline), 1, then 3 ms under the same scene and test duration. Do not jump straight to a larger value.

### Memory safety invariants

- Never evict an image held by a live object, a playing video, or a pending GPU submission.
- Never evict current/previous-frame images during ordinary pruning.
- Preserve GPU-written image contents; do not treat render targets as reloadable textures.
- Keep the scene working set protected. If the working set exceeds the budget, report the over-budget condition rather than repeatedly evicting and re-uploading it.
- Do not lower the cache floor or pin a fixed image limit without measured Adreno 810 heap-budget and Android memory-pressure data.
- File-backed memory is not additional physical RAM. Do not increase `DM_MEM_FILEBACK_MB` to compensate for GPU image retention.

## Test matrix

For each run, use the same game version, scene, resolution, driver, and duration.

| Run | `DM_VK_PRUNE_MS` | Purpose |
|---|---:|---|
| A | 0 | Baseline |
| B | 1 | Small per-frame eviction budget |
| C | 3 | Compare with the upstream Turnip experiment |

Collect the same 60-frame capture and `stats` output for each run. A candidate is better only if it reduces worst-frame stalls without increasing repeated texture uploads, image-cache growth, rendering errors, or crashes. Average FPS alone is not enough.

## Follow-on implementation work

The next source-level work should be evidence-driven and title-independent:

1. Add A810-specific instrumentation for prune time, per-frame eviction count, cache working-set size, re-upload count, and fence-wait time if existing logs do not expose them.
2. Validate the existing four-lane command arena under Android ARM64 sanitizers and stress tests; preserve its ownership and lifetime invariants.
3. Profile CPU replay and command submission separately before introducing bounded replay batches. A batch boundary must preserve NVN ordering, barriers, semaphores, and guest-visible completion semantics.
4. Only then consider a scheduler for CPU replay chunks. Do not split arbitrary guest instruction streams: CPU execution boundaries must preserve guest exceptions, atomics, memory ordering, and thread scheduling.
5. Add regression tests for image lifetime, GPU-written render targets, pending fences, working-set protection, and interrupted multi-frame pruning.

## Current implementation status

This branch records the A810 rollout and validation plan. It does not claim a new JIT/CPU translator, a changed Vulkan eviction algorithm, a rebuilt APK, or a tested Adreno 810 optimum. The first device-specific code patch must be based on the A/B measurements above and must pass upstream's host tests plus the Android graphics self-test.
