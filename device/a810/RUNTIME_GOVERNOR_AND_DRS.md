# A810 runtime governor and dynamic resolution

## Memory governor dependency
This branch is layered on the A810 Android runtime governor integration in
PR #11 (a810/android-memory-governor-design). That integration adds the Android
ActivityManager/PSS/trim telemetry bridge, Vulkan allocation admission
wrappers, per-heap budget handling where available, and process-aware
texture-cache pressure control. Its limits remain: the 4 GiB RSS and
Vulkan-allocation limits are independent to avoid double-counting; they are
not a hard combined cap on every byte or a kernel-enforced Switch memory pool.
Build and device verification are still required.

## Guest physical-backing ledger foundation

`guest-memory-ledger.c` is a thread-safe policy primitive for charging a
physical backing allocation once even when CPU and GPU both reference it.
It enforces a configurable guest limit, validates stable backing IDs and
sizes, tracks CPU/GPU references independently, and releases the charge only
after the final reference disappears. The strict C11 CI test covers shared
CPU/GPU aliases and cap rejection.

This is not yet connected to Horizon SVC memory allocation, NVN pool creation,
the Vulkan placed-segment table, sparse physical pages, or the Android runtime.
It must not be described as an active 4 GiB runtime cap until those allocation
and release paths pass stable backing IDs and are tested for partial unmaps,
pool aliases, pool joins, allocation failures, and teardown.

## Native DRS compatibility and optional adaptive DRS

The Vulkan replay keeps the game's requested NVN render-target dimensions as the
default. The A810 overlay's adaptive controller is **off by default** so a
title's own dynamic-resolution decisions are not overridden. The game may
continue changing its render-target dimensions as its own DRS logic requests.

A persistent per-game Advanced setting, **Graphics → Adaptive resolution**,
controls the optional A810 scaler:

- Off (default): preserve game-native render-target resolution changes.
- On: set `DM_A810_DRS=1` to enable optional GPU-time-driven scaling of
  eligible offscreen colour/depth targets between 50% and 100%.
- The controller reads the game's effective FPS target from
  `nvn_game_fps()`; it does not impose a global 30/60 FPS cap.
- It uses completed GPU timestamp data and host frame duration, smoothing,
  eight-frame hysteresis, a twelve-frame cooldown and 2.5-point scale steps.
- When GPU timing is unavailable, it does not downscale based only on slow CPU
  frames. Ineligible render targets remain at native dimensions.

The live integration is in the A810 overlay applied to `vka_exec.c`,
`vka_draw.c`, `vka_tex.c` and `vka_resscale.inc`. Image-scale transitions
preserve image ownership and defer old backing destruction until outstanding
GPU work has completed. The unit tests validate controller arithmetic and
resolution-scale geometry; a successful APK build does **not** prove that
every game's native DRS path or adaptive image transitions are correct on the
Nothing Phone 3a. Device capture/replay and game testing are still required.

## Memory and performance boundaries

The 4 GiB RSS ceiling and 4 GiB tracked Vulkan-allocation ceiling are separate
admission checks, not a single hard 4 GiB total-process cap. They do not account
for every Java/native allocation or every allocation inside Android's driver.
The guest physical-backing ledger remains a policy primitive and image-backing
diagnostic, not an integrated hard cap on all Horizon guest pools.

The low-latency submission predicate is unit-tested but is not wired into live
command submission. No CPU/GPU throughput gain is claimed without same-scene
measurements on the target phone.
