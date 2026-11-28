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
- `low_ram_img_cache_max_mb = 1536`

This is a **ceiling on the Vulkan image-cache limit**, not a fixed VRAM allocation and not a hard cap on the game's working set. The upstream policy still measures MemAvailable, Vulkan heap budget/usage and memory PSI below the ceiling. It protects the recent working set; if all over-limit images are in use or GPU-owned and not safely evictable, the cache can remain above the ceiling rather than corrupting rendering. `DM_VK_IMG_LIMIT_MB`, when explicitly set, replaces the measured rule and this profile ceiling.

The 1536 MiB value is an initial conservative A/B tuning value for the 8 GiB device class, not a Switch specification and not yet validated on the Nothing Phone 3a. Keep the Qualcomm system Vulkan driver as default. Do not enable an experimental Turnip driver globally.

## Validation and next tuning gate

The Android baseline workflow verifies the profile override and runs the upstream low-RAM, texture-cache, zero-shared-memory and importer tests before producing the APK. A successful CI build is not proof of on-device stability.

On the phone, compare the same Luigi's Mansion 3 scene and driver with:
- image-cache limit / image bytes / working-set bytes;
- MemAvailable and PSI some avg10;
- process PSS and peak memory;
- allocation failures, GPU hangs, visual corruption and exit reason;
- FPS and frame-time stability.

If the working set remains above the ceiling, do not lower the value blindly. Capture the diagnostic line first. The next step is to identify whether the pressure comes from guest buffers, Vulkan images, GPU-written images, shader/pipeline caches or temporary upload copies. Preserve the game profile's application pool unless a reproducible guest allocation failure proves its sizing is wrong.
