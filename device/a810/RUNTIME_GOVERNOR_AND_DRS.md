# A810 runtime governor and dynamic resolution design

Target: Nothing Phone 3a, Snapdragon 7s Gen 3 / Adreno 810, Android ARM64, 8 GB RAM.

## Memory policy
The 4 GiB setting is a ceiling for emulator-owned host allocations, not a claim
that 4 GiB is always available and not a replacement for Switch guest pool
semantics. Android, launcher, firmware services and other processes retain RAM.
Measure Android MemAvailable and process memory, Android pressure signals, and
Vulkan heap budget/usage. Missing VK_EXT_memory_budget is unknown, never zero;
fall back to Android headroom. Count allocations and frees symmetrically, roll
back failed allocations, and avoid double-counting guest aliases and placed
Vulkan backing. Never invent a Switch pool split.

The C policy primitive and tests are included, but it is not yet wired to all
production allocation/free paths. It must not be described as an active runtime
governor until that wiring is complete and verified.

## DRS policy
The controller supports enable/disable, 50%-100% scale, GPU load/busy time and
frame-time feedback, exponential smoothing, 8-frame hysteresis, 12-frame
cooldown and 2.5 percentage-point steps. It does not impose an FPS limit; it
consumes the game's measured frame cadence. The renderer must apply scale to
eligible offscreen game render targets, preserve guest logical dimensions and
upscale into the existing presentation surface. Resizing the Android swapchain
alone is not DRS.

The controller and unit tests are included, but are not connected yet to NVN
render-target creation, Vulkan image allocation, the present path or settings
persistence. Keep automatic DRS disabled/unavailable in a release until those
hooks and real-game tests pass.

## Remaining production integration gates
1. Hook every Vulkan allocation/free path (dedicated and suballocated images,
   buffers, placed pools, scratch, staging, helper resources); roll back on all
   failure paths.
2. Reconcile accounting with placed-pool/image/scratch counters and process RSS.
3. Feed Android memory telemetry, trim-memory/pressure signals and Vulkan budget.
4. Feed completed-frame GPU busy/load and frame duration to DRS.
5. Apply DRS only to eligible offscreen render targets; preserve depth, MSAA,
   resolve, mip, copies, readbacks, shader-visible dimensions, viewport/scissor,
   crop, orientation and swapchain behavior.
6. Add a persistent UI setting; default disabled until compatibility tests pass.
7. Run self-test and real-game tests on Qualcomm system Vulkan and Turnip
   independently. Compilation is not proof of correct rendered output.

Current status: tested policy primitives only. Production hooks, UI setting,
and real-device black-screen regression tests remain outstanding.
