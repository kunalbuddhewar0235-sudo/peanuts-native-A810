# Peanuts Native A810 — stability test notes

This repository builds an A810-targeted Android test APK from the pinned Peanuts Native upstream. It does **not** contain a complete Switch CPU translation engine, and a successful build does not prove that every game runs.

## Current build

The APK is an ARM64 Android test build. Install only after preserving your current app data and save files. Keep the existing known-good APK available for rollback.

## Why the cache is not hard-capped

The upstream Vulkan image cache already measures Android `MemAvailable`, the Vulkan image-heap budget when available, and Linux memory PSI. Its working-set protection deliberately avoids evicting images used in the recent scene. A fixed `DM_VK_IMG_LIMIT_MB` overrides that policy and can cause repeated texture uploads or remove the protection, so do not set a fixed limit as a generic "optimization".

The CI now runs the upstream `t_android_texlimit.c` simulation test before building the APK. It checks the adaptive limit, working-set retention, pressure hysteresis, and regression scenarios for cache thrashing.

## Luigi's Mansion 3 diagnostic pass

Title ID: `0100DCA0064A6000`.

For a diagnostic run, leave the adaptive cache policy at its defaults and add this live diagnostic switch in the app's Extra environment / environment settings:

```ini
DM_VK_IMG_DIAG=5
```

This emits image-cache pressure data every five seconds: cache limit, current image bytes, working-set bytes, MemAvailable, memory PSI, and image creation/eviction counters. Keep the normal replay statistics enabled (`DM_VK_STATS=1`, its default).

Do **not** combine this first run with `DM_VK_IMG_LIMIT_MB`, `DM_VK_IMG_PSI=0`, or aggressive chunk overrides. Those change the policy being measured.

### Test sequence

1. Reboot or close memory-heavy background apps; launch the game from a cold start.
2. Record whether it exits at launcher, loading, intro, or gameplay.
3. Let the same scene run for 3–5 minutes if stable. Avoid changing resolution or driver options during the measurement.
4. Export the full Peanuts Native log and the digest. Include the `image cache pressure` lines and the final crash/OOM section.
5. Compare the same scene and duration across builds. Record average FPS, frame-time spikes, temperature, image bytes, working-set bytes, MemAvailable, PSI, and any prune/eviction lines.

### Optional GPU timing pass

Only after a normal run is captured, use `DM_VK_GPUPROF=60` for a short diagnostic pass (one profiled frame in 60). GPU timestamp profiling adds synchronization overhead, so **do not** use its FPS as a performance result. Remove the switch after collecting the `gpu prof` lines.

## Safety rules

- Do not evict GPU-written render targets or active working-set images just to meet a guessed memory number.
- Do not assume Android's reported free RAM equals allocatable Vulkan memory.
- Do not raise cache limits after an OOM without first checking PSI, heap budget, and the working-set size.
- Do not treat file-backed guest memory as extra physical RAM.
- Keep one variable changed per A/B test and use the same game scene, driver, resolution, and run duration.
- The A810 Qualcomm driver path must be validated on the actual Snapdragon 7s Gen 3 phone; results from Adreno 740/840 or Turnip are not proof of A810 behavior.

## What a useful LM3 report looks like

Please return:
- the complete log and digest from the same run;
- the exact stage where the app exited, if it did;
- whether the device became hot or Android showed a low-memory warning;
- the duration of the test and whether the same scene was used.

The next code change should be selected from those measurements, not from a speculative cache cap or scheduler value.
