# A810 / 4 GB memory-target profile — audit and design

Status: upstream memory paths audited; conservative Luigi's Mansion 3 low-RAM profile overrides are applied by the reproducible A810 overlay. The new standalone four-pool policy test is not wired into production.

## Device target
- Phone: Nothing Phone 3a
- SoC: Qualcomm Snapdragon 7s Gen 3
- GPU: Adreno 810
- Physical RAM: 8 GB
- Requested target: budget up to 4 GB for game/guest-runtime compatibility where the title permits it. This is a planning target, not a physical-RAM partition and not a verified hard cap on total Android process RSS/PSS or Vulkan driver memory. The remaining physical RAM is headroom for Android, the emulator APK process, the Vulkan/graphics driver and other services. APK installation files occupy storage, not RAM; the running APK process does consume RAM.

## Upstream audit (main at `dbbdb852e5fed02aeec6bdaba458f96e6b9c4db1`)
The upstream source already contains substantial memory-management work. We should extend and measure it rather than create a parallel allocator.

1. `dm/gfx/vk_android/vka_lowram.h`: low-RAM profile keys exist for devices with 12 GiB RAM or less. They tune placement part size, image-cache ceiling and app-pool sizing. The feature is profile-driven; it is not a blanket global 4 GB cap.
2. `dm/gfx/vk_android/vka_texlimit.h`: texture-cache policy responds to RAM, heap budget and Linux PSI memory pressure. The source notes Android lmkd reacts to time tasks stall on memory, not simply a free-RAM number.
3. `dm/gfx/vk_android/vka_fileback.h` and `vka_mem.c`: file-backed guest pools move selected CPU-read-only pools to a sparse file mapping. This can let clean pages be dropped and reread from storage, but transitions copy data and can temporarily increase RAM use. The source explicitly documents a 2.9 GB shader-code-pool case whose conversion increased process memory from 5.7 to 7.4 GB and was killed by Android.
4. `docs/reference/memory.md`: guest heap, app pool, alias region, stacks and virtual address memory must match the title's expectations. Do not treat these as interchangeable host-RAM knobs.
5. `dm/games/0100DCA0064A6000/README.md`: Luigi's Mansion 3 already has a documented 4 GB guest layout:
   - `mem_reserve=0x100000000` (4 GiB)
   - `mem_alias=0x10000000` (256 MiB)
   - `mem_stack=0x10000000` (256 MiB)
   - `app_pool=0xCD500000` (3,285 MiB)
   - `sys_resource=0`
   - `mem_used=0x4600000` (70 MiB)
   - It reports no virtual-address-memory use and a 2.94 GB game heap.
   This is a guest address-space layout, not a 4 GB physical-RAM reservation.

## Applied profile-only A/B configuration\n\nThe A810 build overlay now applies these keys to Luigi's Mansion 3 only:\n- `low_ram_place_part_mb=256`\n- `low_ram_img_cache_max_mb=1024`\n- Retains the already-reviewed `DM_LM3_FIXED_RES=on` recommendation for the Adreno profile.\n\nThe upstream low-RAM hooks apply on Android devices with `MemTotal <= 12 GiB`, which includes this 8 GB phone. The placement threshold is not a global RAM limit. The image-cache value is a ceiling on the existing measured limit, which still responds to Android `MemAvailable`, Vulkan heap budget/usage and PSI pressure. No `low_ram_app_pool_mb` value is forced: that setting only changes the total reported to the game SDK, and it has not been measured for Luigi's Mansion 3 on this phone.\n\nKeep the user's current `DM_MEM_FILEBACK_KINDS=2` and `DM_MEM_FILEBACK_MB=1024` as a separate experiment; do not raise the file-backed pool or change it in the same A/B run. File backing can transiently copy data and increase peak RSS.\n\n## Immediate A810 plan

### Phase A — baseline first
- Import and pin the exact upstream source commit.
- Build an untouched baseline APK and run the upstream tests.
- Run Luigi's Mansion 3 with the current profile before changing memory behaviour.
- Record readiness output, selected GPU driver, Android memory/PSI observations, process PSS/RSS, and the last log lines before exit.

### Phase B — profile-only A/B
- Keep the title's established guest layout above unless a log proves a guest-layout error.
- Use the existing per-game RAM saver/file-backed pool option only as an A/B experiment, not as a default assumption.
- Preserve the system GPU driver as rollback.
- Do not change allocator internals and profile values in the same test.

### Phase C — targeted changes
- Inspect actual implementations and call sites for low-RAM keys, cache ceilings, file-backed pool selection and Android memory telemetry.
- Add only device-justified Adreno 810 changes. Any change must have unit coverage, an A/B switch, and a rollback path.
- Prioritize reducing peak transient copies and cache residency; do not increase guest heap or app-pool values to mask Android process kills.

## Safety and acceptance criteria
- A successful compile is not a successful device test.
- File-backed storage is not extra RAM and does not guarantee stability; it consumes storage bandwidth and may add page faults.
- Do not interpret the 4 GB game/runtime budget as a hard global process-RSS cap or enforce a blunt 4 GiB cap by shrinking guest memory or killing allocations. First account for guest pools, Vulkan images/buffers, staging, shader/pipeline caches, native allocations and driver-visible memory; then enforce coordinated budgets with safe failure paths.
- Validate launcher, loading, intro and gameplay separately for Luigi's Mansion 3.
- Compare peak PSS/RSS, PSI/memory pressure, cache sizes, frame pacing, rendering correctness and Android kill/OOM reason.
- Keep every experimental option reversible.

## Source references
- Upstream: https://github.com/igawa6/peanuts-native
- Luigi's Mansion 3 profile: https://github.com/igawa6/peanuts-native/tree/main/dm/games/0100DCA0064A6000
- Memory reference: https://github.com/igawa6/peanuts-native/blob/main/docs/reference/memory.md
- Low-RAM policy: https://github.com/igawa6/peanuts-native/blob/main/dm/gfx/vk_android/vka_lowram.h
- Texture pressure policy: https://github.com/igawa6/peanuts-native/blob/main/dm/gfx/vk_android/vka_texlimit.h
- File-backed pools: https://github.com/igawa6/peanuts-native/blob/main/dm/gfx/vk_android/vka_fileback.h
