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

## Dynamic resolution controller
The DRS controller implements enable/disable, 50%-100% scale, GPU busy/load and
frame-time feedback, exponential smoothing, 8-frame hysteresis, 12-frame
cooldown and 2.5 percentage-point scale steps. It does not impose an FPS limit;
it consumes the game's measured cadence. It avoids downscaling CPU-bound frames
when GPU telemetry is unavailable.

The controller is a policy primitive, not yet connected to NVN render-target
creation, Vulkan image dimensions, viewport/scissor semantics or presentation.
The renderer must scale eligible offscreen game render targets and upscale into
the existing presentation surface. Resizing the Android swapchain alone is not
dynamic resolution scaling.

## Required production integration gates
1. Feed completed-frame GPU busy time/load and frame duration into the
   controller from the Android Vulkan replay.
2. Identify eligible offscreen render targets. Preserve guest logical sizes,
   viewport/scissor, depth/stencil, MSAA, resolve, mip, copy, readback and
   shader-visible size semantics.
3. Apply scale to render-target allocation dimensions and upscale into the
   unchanged presentation surface.
4. Add a persistent user setting; default disabled until device tests pass.
5. Test 50%, intermediate and 100% scales, rapid load transitions, thermal
   throttling, CPU-bound frames, missing GPU counters, orientation and app
   lifecycle.
6. Test Qualcomm System Vulkan first, then Turnip separately on the Nothing
   Phone 3a. A successful compile is not proof of correct rendered output.

Current status: DRS controller and CI regression test are implemented.
Renderer hooks, setting persistence and real-device validation remain open.

## Game-owned frame target integration

The live Vulkan replay hook reads the effective frame target from the upstream NVN host's
`nvn_game_fps()` on each frame. This follows the title's active frame limiter / present
interval (including runtime changes) instead of imposing a global 30 FPS target. DRS
compares frame and completed-GPU timing against that target. If the host cannot provide
a valid target in the supported range, the sample is skipped rather than silently
substituting a different cap. DRS does not change the game's FPS limiter.
