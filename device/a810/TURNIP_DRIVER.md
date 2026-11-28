# Optional Adreno 810 Turnip driver

## What this builds

The optional workflow builds Mesa Turnip's Vulkan driver (libvulkan_freedreno.so) for Android ARM64 using KGSL, from the A8XX-targeted Mesa fork pinned in build-turnip-a810.sh. It packages the library in the flat ZIP format already accepted by Peanuts Native's Settings → GPU driver → Install flow.

This is a user-space Vulkan driver package, not a kernel driver, firmware, or replacement for Qualcomm's system driver. It is not bundled into the APK and does not become the default driver.

## Safety policy

- Keep System (the Qualcomm driver) as the default and rollback option.
- Install the Turnip ZIP only as an optional test. Select it for Luigi's Mansion 3 only after installation.
- Do not set a global TU_DEBUG, force GMEM, overclock, or change guest RAM sizes as part of the first test.
- If the readiness report shows missing required Vulkan features, or the game renders incorrectly/crashes, switch that game's driver back to System.
- The source fork's own README describes its A8XX work as experimental. A successful compile or readiness check is not proof of stable gameplay or lower temperatures.

## Build

Run Actions → Build optional A810 Turnip driver ZIP. The workflow pins the Mesa source commit, builds Release/stripped Android ARM64 code for KGSL with two parallel jobs, checks that the output is ELF64/AArch64, validates the ZIP, and uploads:

- peanuts-a810-turnip-experimental.zip — install this file directly in Peanuts Native; do not extract it first.
- peanuts-a810-turnip-sha256.txt — verify the artifact's ZIP hash.

The package includes Mesa's license overview and bundled license archive. It contains no game data, keys, firmware, or Qualcomm proprietary components.

## First device test

1. Run Graphics self-test/readiness with System and save the report.
2. Install the Turnip ZIP using Settings → GPU driver → Install → Pick a zip.
3. Keep the global driver on System. Choose the Turnip driver only in Luigi's Mansion 3's per-game GPU driver setting.
4. Run the same self-test/readiness check and compare Vulkan version, driver ID, required features, memory mapping and sparse-format results.
5. Only if readiness passes, run the same controlled game scene and compare launch/loading success, frame-time/GPU-time, image cache, process memory and crash/exit reason.
6. Revert to System immediately if the game becomes less stable.

Do not claim the Turnip package is faster, cooler, or more compatible until these A/B results exist on the actual Nothing Phone 3a.