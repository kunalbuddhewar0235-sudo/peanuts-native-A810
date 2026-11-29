# A810 runtime governor and dynamic resolution

## Memory governor dependency
This branch is layered on the existing A810 Android runtime governor work in
PR #11 (branch a810/android-memory-governor-design). That integration already
adds the Android ActivityManager/PSS/trim telemetry bridge, Vulkan allocation
admission wrappers, per-heap budget handling where available, and process-aware
texture-cache pressure control. Its documented limits still apply: the 4 GiB
RSS and Vulkan-allocation limits are independent to avoid double-counting;
they are not a hard combined cap on every byte or a kernel-enforced Switch
memory partition. Build and device verification are still required.

## Dynamic resolution controller
The DRS controller in a810_drs.* implements:
- an enable/disable API;
- a 50%-100% resolution scale range;
- GPU busy/load and frame-time feedback;
- exponential smoothing, 8-frame hysteresis, 12-frame cooldown and 2.5%
  scale steps;
- no independent FPS limiter; it consumes the game's measured cadence;
- no downscaling of CPU-bound frames when GPU telemetry is unavailable.

The controller is a policy primitive, not yet connected to NVN render-target
creation, Vulkan image dimensions, viewport/scissor semantics, or presentation.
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
5. Run 50%, intermediate and 100% render-scale tests, rapid load transitions,
   thermal throttling, CPU-bound frames, missing GPU counters, orientation and
   app lifecycle.
6. Test Qualcomm System Vulkan first, then Turnip separately on the Nothing
   Phone 3a. A successful compile is not proof of correct rendered output.

Current status: DRS controller and CI regression test are implemented. Renderer
hooks, setting persistence, and real-device validation remain outstanding.
