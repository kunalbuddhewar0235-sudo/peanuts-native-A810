# A810 low-latency graphics translation layer

## Target and boundary

This is an Android Vulkan translation/replay layer for Adreno 810, not a
replacement kernel driver. Android's Qualcomm Vulkan driver or a compatible
Turnip driver still owns the GPU, memory manager, firmware interface and
hardware scheduling. The emulator translates Switch NVN/Maxwell work to Vulkan.

The target is Snapdragon 7s Gen 3 / Adreno 810. Do not assume Adreno 8xx
features, sparse-format support, queue priorities, timestamp behavior or
memory-placement extensions without querying the physical device and testing
the exact driver.

## Latency strategy

1. Keep CPU command recording ahead of GPU execution where resource hazards
   permit; avoid a CPU fence wait on the normal frame path.
2. Batch adjacent same-queue command buffers only inside one NVN flush epoch.
   Preserve every wait, intermediate signal/fence, present, sparse bind and
   externally observable synchronization boundary.
3. Keep one terminal signal/fence at the end of a merged batch. Never move an
   earlier signal past later commands.
4. Keep presentation scheduling separate from recording. Select the display
   target as late as possible, immediately before present, without dropping
   queue order or completion tracking.
5. Use asynchronous pipeline compilation/cache population; avoid compiling a
   pipeline on the critical draw/present path when the host can safely use a
   fallback.
6. Prefer guest-memory aliasing/placed mappings only after a runtime probe
   confirms the driver can map and expose the backing to the GPU. Fall back
   explicitly when it cannot; never submit GPU work against anonymous memory.
7. Use GPU timestamps and CPU phase timing to distinguish recording, queue
   submit, driver wait, GPU execution and present delay. Do not infer bottlenecks
   from FPS alone.

## Current implementation in this branch

The C policy module is a conservative, unit-tested predicate for deciding
whether two Vulkan submissions are eligible to coalesce. It rejects queue or
flush-epoch changes, waits, earlier signals/fences, presentation, sparse binds,
external synchronization and count overflow. It permits a terminal signal or
fence on the second submission.

This policy is not yet wired into vka_exec.c or hle_nvn.c. It is not yet
a functioning command batching path and does not change frame latency until
the replay integration is implemented and measured.

## Required integration and validation

- Map actual NVN queue flush/present/sync semantics to a monotonically
  increasing flush epoch.
- Preserve command-buffer ordering, semaphore values, fences, query results,
  events, memory barriers and failure propagation.
- Add a bounded batch size and a short age limit so batching cannot add a
  whole frame of latency.
- Compare baseline and coalesced replay on Qualcomm System Vulkan and Turnip:
  CPU recording, vkQueueSubmit duration, GPU busy, frame time, 1% low,
  queue depth, missed presents, power and thermal behavior.
- Disable coalescing automatically on any validation error, driver-specific
  regression or missing synchronization evidence.

No latency improvement is claimed until measured on the target phone.
