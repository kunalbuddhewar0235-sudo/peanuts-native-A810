# Switch-inspired memory policy for A810

## What is being modelled

The original Switch has 4 GiB of unified LPDDR4, not separate CPU and GPU VRAM. Its kernel separates application, applet, secure-system and non-secure-system budgets. A game obtains its application heap in 2 MiB increments; virtual address space and physical residency are distinct. The Switch does not use microSD as overflow RAM.

Peanuts Native runs on Android, not Horizon OS. Android's kernel owns the phone's physical memory and GPU driver allocations. This project therefore cannot reproduce Switch kernel pool enforcement, physical carveouts, memory-controller isolation, or Switch sleep semantics. It can preserve the guest's Switch memory layout and apply a conservative host-side budget policy.

## Mapping to Android

| Switch concept | A810 implementation boundary |
|---|---|
| Application pool | Keep each game's existing `app_pool`, heap, alias and stack profile values. Do not globally shrink guest address space. |
| Applet / secure / non-secure system pools | Do not fabricate guest pools. Reserve host headroom through the existing Android RAM/PSI-aware Vulkan cache policy. |
| 2 MiB heap growth | Preserve the upstream guest allocator and its alignment/granularity rules; do not round host allocations by editing game profiles. |
| No swap-as-RAM | Do not treat storage or file-backed mappings as extra GPU RAM. File backing is only eligible for upstream-classified CPU-only pools and remains separately gated. |
| GPU memory shared with CPU | Use Vulkan heap budget/usage where available, Android MemAvailable and PSI; never assume a dedicated VRAM heap. |
| Physical carveouts / protected regions | Leave Android/Qualcomm protected memory and system driver ownership untouched. |

## A810 / 8 GiB profile change

The Luigi's Mansion 3 profile retains its existing guest values:
- `app_pool = 0xCD500000` (the game's Switch application pool, about 3.2 GiB)
- `mem_reserve = 0x100000000`
- `mem_alias = 0x10000000`
- `mem_stack = 0x10000000`

For Android devices in the upstream low-RAM class (MemTotal <= 12 GiB), this repository now adds:
- `low_ram_place_part_mb = 256
- `low_ram_img_cache_max_mb = 1024``

This is a **ceiling on the Vulkan image-cache limit**, not a fixed VRAM allocation and not a hard cap on the game's working set. The upstream policy still measures MemAvailable, Vulkan heap budget/usage and memory PSI below the ceiling. It protects the recent working set; if all over-limit images are in use or GPU-owned and not safely evictable, the cache can remain above the ceiling rather than corrupting rendering. `DM_VK_IMG_LIMIT_MB`, when explicitly set, replaces the measured rule and this profile ceiling.

The 256 MiB placement threshold and 1024 MiB image-cache ceiling are conservative A810 A/B starting values, not Switch specifications and not yet validated on the Nothing Phone 3a. The 256 MiB threshold makes sufficiently large guest pools place incrementally; the 1024 MiB value caps the image cache only. Both remain subordinate to the upstream pressure/budget rules. No low_ram_app_pool_mb override is applied because Luigi's Mansion 3's heap/cache behaviour has not yet been measured on this phone. Keep the Qualcomm system Vulkan driver as default. Do not enable an experimental Turnip driver globally.

## Validation and next tuning gate

The Android baseline workflow verifies the profile override and runs the upstream low-RAM, texture-cache, zero-shared-memory and importer tests before producing the APK. A successful CI build is not proof of on-device stability.

On the phone, compare the same Luigi's Mansion 3 scene and driver with:
- image-cache limit / image bytes / working-set bytes;
- MemAvailable and PSI some avg10;
- process PSS and peak memory;
- allocation failures, GPU hangs, visual corruption and exit reason;
- FPS and frame-time stability.

If the working set remains above the ceiling, do not lower the value blindly. Capture the diagnostic line first. The next step is to identify whether the pressure comes from guest buffers, Vulkan images, GPU-written images, shader/pipeline caches or temporary upload copies. Preserve the game profile's application pool unless a reproducible guest allocation failure proves its sizing is wrong.

## Implemented foundation (2026-11-28)

The repository now contains `switch_guest_memory.h/.c` and
`test-switch-guest-memory.c`. This first implementation provides:

- Four separately accounted guest pools (application, applet, secure-system,
  non-secure-system), with pool capacities supplied by an explicit profile.
- Per-pool reserve/release accounting with limit and underflow checks.
- Application heap resize in exact 2 MiB increments, charged against the
  application pool.
- Guest virtual-address range validation for 32-, 36- and 38-bit profiles.
- A CI compile-and-run test step in the A810 baseline workflow.

The test fixture's pool split is synthetic test data only; it is not asserted
to be Nintendo's real pool split. No undocumented pool sizes are hard-coded.

**Important implementation boundary:** this foundation is not yet wired into
the production Horizon SVC dispatcher or the Android guest-memory backend.
The upstream runtime already has a real guest address reservation, heap/alias
mapping and a substantial SVC memory test suite, but currently models one
running application process. The new accounting module does not yet replace
or govern those allocations.

Still required before claiming the requested architecture is implemented:
1. Connect pool accounting to production SVC/process resource-limit paths.
2. Connect guest VA ranges to the existing reserved address space, mapping,
   permissions and ASLR setup; validate every mapping operation.
3. Implement real process classes/lifetimes for applet and system services,
   rather than reporting synthetic counters.
4. Verify page-table and physical-protection semantics that can be represented
   safely on Android; Android/Qualcomm carveouts remain owned by the host OS.
5. Integrate suspend/resume with the emulator lifecycle and prove guest state
   preservation across Android backgrounding.
6. Run the existing SVC memory suite plus new integration tests and on-device
   Vulkan/LM3 stress tests.

A successful C policy unit test or APK build is not proof of any of those
remaining runtime behaviours.


## Production integration boundary

The upstream runtime currently creates one emulated application process and enforces that title's application heap, alias mappings, and profile app-pool limits in its existing SVC dispatcher. It does not run a full Horizon system with independently scheduled HOME/applet/secure/non-secure processes. The four-pool C policy module added in this repository is a standalone, synthetic policy unit-test foundation; it is not linked into the Android APK and must not be described as production four-pool enforcement.

The safe production integration for this device is therefore:
1. Preserve the existing, title-specific Switch application memory layout and SVC enforcement.
2. Use upstream's measured Android RAM/Vulkan-budget/PSI texture-cache policy and low-RAM profile hooks.
3. Keep Android/Qualcomm system allocations and protected carveouts owned by Android.
4. Add any future applet/system-pool emulation only alongside real guest process/service lifetimes, backed by Switch firmware evidence and kernel-behaviour tests—not by assigning arbitrary slices of Android RAM.
