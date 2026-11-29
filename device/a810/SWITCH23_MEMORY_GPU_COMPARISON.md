# Switch 1 firmware memory model vs A810 Android host

Audit date: 2026-11-29. Reference firmware: Nintendo Switch 1 system version 23.0.1.

## What can and cannot be established

Nintendo's public 23.0.1 release notes list a software-start/pause/close timing fix and general stability improvements; they do **not** disclose memory allocator, GPU heap, eviction, or page-table changes. Therefore this audit uses public Switchbrew reverse-engineering documentation and the pinned Peanuts Native source. Do not treat a reverse-engineered implementation detail as a Nintendo guarantee.

## Switch 1 memory behaviour (publicly documented / reverse engineered)

- Switch 1 uses unified physical DRAM shared by CPU and Tegra GPU; it is not a PC-style discrete VRAM system. A game's NVN memory pools are guest-process memory that the GPU is given access to.
- The Horizon kernel controls guest address-space regions and mappings. The userspace address space has reserved heap/map regions; the kernel exposes region information through SVC queries. Address-space reservation is not equivalent to resident RAM use.
- NVN pool objects distinguish physical storage from virtual pools. A virtual pool describes a GPU address range; MapVirtual connects ranges of physical pools to offsets in that range. The GPU must resolve the virtual address through its mappings; holes are not valid physical storage.
- The GPU mapping path is more than an allocation counter: the guest's pool pages must be made visible to the GPU address space, and synchronization/cache visibility must be correct. SwitchBrew's GPU notes describe cache-attribute setup, nvmap allocation and the nvgpu address-space map operation.
- Public sources do not establish a universal fixed per-game graphics-memory quota or one allocator policy shared by every game. Pool sizes, usage and mapping patterns are game/runtime-specific.

## What our current app/runtime does

Pinned upstream is `igawa6/peanuts-native` at `dbbdb852e5fed02aeec6bdaba458f96e6b9c4db1`.

| Concern | Switch 1 | Current Android runtime |
|---|---|---|
| Physical memory | Unified DRAM shared by CPU/GPU | Android system RAM shared by CPU/GPU; Vulkan driver allocations still compete with app/system RAM |
| Guest heap/address space | Horizon-managed guest regions | Native guest mappings and Android process VM; address-space reservations do not themselves consume the full resident budget |
| NVN physical pools | Guest pool memory is GPU-mapped | Selective Vulkan placed-memory segments for pool ranges actually handed to GPU; pool finalization gives memory back |
| Virtual pool | GPU virtual address ranges map physical-pool pages | Full single-base alias can point at the physical pool; true sparse mapping is recorded in a 4 KiB page table. CPU texture uploads can read it, and buffer bindings can resolve a contiguous run of physical pages |
| Discontiguous GPU buffer range | Hardware GPU page table can map non-contiguous physical pages under one virtual range | **Not fully equivalent.** A Vulkan buffer binding resolves one contiguous physical run; a range crossing a hole or a different physical run is truncated/rejected or requires another path. This is the primary remaining gap |
| Sparse images | Hardware page mappings/residency | Some sampled sparse textures are reconstructed/uploaded from page-table content; GPU-written sparse image support depends on Vulkan sparse-residency support and format capabilities |
| Cache/sync | Tegra/Horizon cache and GPU ordering rules | NVN commands are replayed to Vulkan; barriers/fences/events are translated, but must be validated against real game traces |
| Memory pressure | Console OS and title resource policy | Android PSS/RSS + Vulkan budget + trim callbacks + texture cache controls; 4 GiB is a soft process target, not a hard kernel limit |

## Driver comparison

The Qualcomm System driver or optional Turnip driver is the **host Vulkan implementation**, not a Switch memory manager. It allocates Android-backed Vulkan heaps and executes Vulkan commands. It does not know Nintendo's NVN pool semantics unless our runtime translates those semantics correctly. Selecting Turnip cannot repair a missing guest virtual-address mapping. The system driver remains the baseline until the phone's Vulkan readiness report and self-test pass; no Adreno 810-specific capability should be inferred from Adreno 840 results.

## Engineering priority: virtual-pool GPU mapping

### Confirmed current limitation

The pinned runtime already has a useful partial path:
1. `nvnMemoryPoolMapVirtual` records 4 KiB physical-page mappings.
2. `nvn_sparse_run` resolves only the first contiguous physical run for a guest GPU address.
3. `vka_gpu_addr_run` places that physical run in Vulkan memory and returns a Vulkan buffer/offset.
4. Draw/descriptor code uses this resolver for selected vertex, index and storage bindings.

This is **not** a complete Switch-style GPU page table. A binding that spans physically discontiguous runs cannot be represented by one returned VkBuffer range. Sparse texture uploads are a different path and do not close the buffer/SSBO/indirect-address gap. Do not claim virtual-pool GPU mapping is complete.

### Safe implementation sequence

1. Capture a baseline on the actual Adreno 810 device with the Qualcomm System driver. Save `nxhost_vk_readiness`, graphics self-test output, and a per-title log.
2. Run each target title with `DM_NVN_COUNT=1` and `DM_NVN_TSV=/path/nvn.tsv`; collect logcat/app logs too. These expose functions actually called and the explicit `[RED] NVN unimplemented function called` warnings.
3. Use `nvn-call-audit.py` to rank runtime-called NVN functions and isolate called-but-unimplemented functions. Implement only a function demonstrated by a real trace, preserving the NVN ABI and object lifetime.
4. For virtual pools, build a page-run resolver test matrix: single page, unaligned byte offset, adjacent physical pages, non-contiguous physical pages, holes, remap/replacement, unmap, pool finalize/reinitialize at the same object address, and cross-page range overflow.
5. Choose the GPU representation from measured device capabilities:
   - native Vulkan sparse buffer binding only if the Adreno 810 driver advertises and passes the required sparse-buffer features;
   - otherwise a bounded per-submission gather buffer for read-only/vertex/index/indirect inputs, with exact page-run copies and explicit lifetime through the fence;
   - writable SSBO/report/copy destinations need a reverse scatter after GPU completion, with ordering and overlap rules. Never silently treat a read-only gather as writable.
6. Keep one mapping-generation and pool-lifetime token on each resolved range. Invalidate descriptors and staging buffers on MapVirtual, unmap, remap, pool finalize and address reuse. Hold the pool-use lock until the mapping snapshot is complete.
7. Verify all NVN consumers: vertex, index, uniform, storage, indirect arguments/counts, buffer copy source/destination, clear, report/event writes, texture-buffer and raw global-memory accesses. Reject or safely split unsupported ranges; never return a shortened descriptor while the shader may legally access the missing tail.
8. Add adversarial host tests and run Vulkan self-tests, then compare game traces and rendered output on the phone. Keep the feature behind a runtime kill switch until A/B testing is clean.

## Real-game NVN coverage protocol

- Capture a clean log for boot, title screen, loading, and at least 10 minutes of gameplay; capture a separate session for every title.
- Enable `DM_NVN_COUNT=1` or `DM_NVN_TSV=/path/nvn.tsv` (call rows are included unless `DM_NVN_TSV_CALLS=0`).
- Save the complete log containing `[RED] NVN unimplemented function called` messages.
- Run: `python3 device/a810/nvn-call-audit.py --tsv nvn.tsv --log logcat.txt --out nvn-audit.json`.
- Treat the result as coverage for that title/build/scene only. No static export list or another game's trace can prove a function is unused.

## Acceptance gates

- No virtual buffer descriptor silently truncates a guest range.
- Every GPU-visible virtual page resolves to the correct physical bytes; holes fail safely.
- CPU writes before submission are visible; GPU writes become visible to the guest only after the proper completion point.
- Remap/unmap/finalize cannot free or recycle memory still referenced by in-flight submissions.
- All mapped/unmapped page boundary tests pass under sanitizers where available.
- Qualcomm System and Turnip are tested independently on the actual Adreno 810; no driver preference is changed by default.
- Per-title NVN called-but-unimplemented report has no unexplained required calls for the tested scene.
