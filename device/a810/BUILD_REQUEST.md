# A810 graphics translation build request

This is the build contract for one manually dispatched A810 Android baseline workflow run. A repository commit must not dispatch the workflow automatically. The optional Turnip driver job is disabled by default so the baseline APK can be built in one run without spending Actions minutes on a separate experimental driver.

## Target

- Nothing Phone 3a, Snapdragon 7s Gen 3, Adreno 810.
- Android ARM64, 8 GB physical RAM.
- Requested game/guest-runtime compatibility budget: up to 4 GB where the title permits it. This is not a physical-RAM partition or a hard process RSS cap. Remaining RAM is headroom for Android, the running APK, Vulkan/driver allocations and other services. APK installation files occupy storage, not RAM.

## Firmware reverse-engineering evidence and host mapping

Research source: [Switch firmware reverse-engineering report (23.5.0)](https://github.com/kunalbuddhewar0235-sudo/switch-runtime-android/blob/main/switch-firmware-complete-reverse-engineering.json) and its [derived optimization notes](https://github.com/kunalbuddhewar0235-sudo/switch-runtime-android/blob/main/docs/FIRMWARE_DERIVED_OPTIMIZATIONS.md).

The report records a Horizon kernel zeroing path using `DC ZVA` at 64-byte steps, plus cache-range maintenance rounded to 64-byte boundaries and followed by `DSB SY`. Treat these as evidence about the guest Tegra/Horizon implementation, not as a specification of the Snapdragon host's cache geometry or permissions.

- Keep compatible guest AArch64 code native. Preserve architectural ordering and visibility at SVC/ABI boundaries; do not add a general CPU interpreter or JIT.
- Do not issue privileged cache-maintenance instructions such as `DC ZVA`, `DC CVAC`, `DC CIVAC`, `DC IVAC`, `IC IVAU`, or guest cache-identification-register accesses directly from Android userspace.
- Let Android/Linux provide anonymous-page zero initialization and demand paging. Avoid eager full-range zeroing when the guest-visible contract is already satisfied by fresh anonymous mappings.
- Keep GPU synchronization in Vulkan: barriers, semaphores/timeline operations, fences, queue ordering and resource lifetime. Tegra cache-maintenance sequences are not substitutes for Vulkan synchronization on Adreno.
- Keep Maxwell/Ampere shader translation in the existing prepare-time SPIR-V pipeline. Keep the replay path low-latency through bounded command/replay work, asynchronous pipeline creation/prewarm and a driver/device-compatible pipeline cache; do not move full shader translation onto every draw.
- Keep pipeline-cache compatibility tied to Vulkan's device/driver cache identity and the existing shader-library stamp. Never reuse cache data across incompatible drivers or devices merely because both are Adreno.
- Keep the existing native touchscreen/gamepad controls and their functional mappings; visual restyling must not replace input behavior.

The firmware report is a guest-semantics source. Adreno 810 Vulkan limits, cache behavior, memory budgets and driver identity must still be measured on the Nothing Phone 3a itself before any device-specific compiler, subgroup, alignment or synchronization change.

## CPU execution

- Keep the existing ARM64-native guest/runtime execution path; do not add a general CPU instruction translator or JIT.
- Preserve AArch64 memory ordering, atomics, exceptions, TLS and ABI behaviour. Use narrow compatibility handling only for demonstrated guest/host differences or privileged/system boundaries.
- Treat firmware 23.5.0 findings about `DC CVAC`, `DC CIVAC`, `DC IVAC`, `DC ZVA`, `IC IVAU`, cache-identification registers (`CTR_EL0`, `CLIDR_EL1`, `CCSIDR_EL1`, `CSSELR_EL1`) and `ISB`/`DMB`/`DSB` as guest CPU/kernel semantics. Do not copy Tegra cache geometry or privileged cache-maintenance assumptions into Qualcomm/Android userspace. Any emulation must follow a verified call path and preserve the architectural ordering/visibility contract.

## GPU translation and latency

- Keep the NVN host API/command-recording layer and Android Vulkan replay backend.
- Keep Maxwell/Ampere shader translation to Vulkan-compatible SPIR-V in the existing prepare/build pipeline; do not add an unmeasured per-draw translation step.
- Improve latency only at safe boundaries: overlap CPU-side command preparation/replay with GPU execution where the existing worker path permits it, use bounded replay chunks, and retain asynchronous pipeline prewarm/cache behaviour.
- Preserve NVN ordering, Vulkan barriers, semaphores, timeline/fence completion, image layouts, resource ownership and in-flight resource lifetime. Never remove a barrier or evict a live/GPU-owned resource merely to reduce latency.
- Measure command-recording time, replay/submit time, GPU time, pipeline creation/waits, fence waits, frame-time percentiles and cache re-uploads before claiming an improvement.
- The Switch firmware report describes Tegra/Horizon behaviour. It is not an Adreno 810 register manual; Adreno Vulkan capabilities and memory-budget data must come from the actual phone.

## Game loading and cache policy

- Retain the existing Peanuts Native content import/prepare path for user-owned game dumps and the existing title/content profile identity rules.
- Keep guest Switch memory pools distinct from Android process memory, Vulkan heap allocations, staging buffers, image cache and pipeline cache.
- Use the existing adaptive Vulkan image-cache policy (MemAvailable, Vulkan heap budget/usage and memory PSI), preserving the current/previous-frame working set and resources referenced by pending GPU work.
- File-backed guest memory is storage backing, not extra RAM, and can temporarily raise RSS during conversion. Do not raise file-backed pool sizes or force a global 4 GiB process cap without measurements.
- Keep the 4 GB game/runtime budget as a planning target; do not rewrite title-specific guest app-pool layouts to force a host-RAM number.

## Eden-style Android controls

Preserve the upstream launcher and controller features already present in the pinned Android app:
- game library, Add game/import and per-game game page/settings;
- global settings and per-title overrides;
- on-screen touch-control modes and in-game overlay;
- controller/gamepad navigation, button mapping and per-game controller settings;
- graphics resolution and game preparation/readiness/self-test/log controls.

The A810 launcher skin may change appearance, but must not remove or replace these working controls with decorative, non-functional UI.

## One-run build scope

- Run the native importer, memory/cache, Vulkan safety, translator/SPIR-V and Android regression tests.
- Build the on-device packer/shader translator and ARM64 A810 baseline APK.
- Verify package ID, Android minimum API, required ARM64 libraries and APK signature.
- Upload the APK and build identity/log artifacts.
- Do not run the optional Turnip build unless the workflow is explicitly dispatched with its opt-in input.

This is a diagnostic baseline build, not proof of retail-game compatibility or a measured on-device latency/RAM improvement. The final validation still requires the phone's Graphics self-test/readiness output and repeatable in-game measurements.
