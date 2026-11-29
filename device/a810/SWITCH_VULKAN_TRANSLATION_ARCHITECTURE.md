# A810 Switch-to-Vulkan graphics IR
## Purpose
A driver-independent intermediate representation between the Switch NVN/Maxwell frontend and the Vulkan backend. This is an incremental seam, not a replacement renderer or a new Qualcomm kernel driver.

## Layers
1. NVN frontend: decode guest queue commands, Maxwell shader/state and resource handles without exposing Vulkan handles to guest-facing code.
2. Graphics IR: stable resource IDs, ordered commands, explicit image layouts, access masks, pipeline stages, render-pass boundaries and presentation.
3. Vulkan lowering: map IR resources/barriers/passes to Vulkan objects only after querying the selected physical device's capabilities.
4. Backend: Qualcomm System Vulkan or Mesa Turnip. Both consume the same IR; backend-specific feature work stays behind capability-tested interfaces.

## Initial implementation
The a810_graphics_ir module defines driver-neutral resource descriptors, barriers, command records and a validator. It checks monotonic sequence numbers, resource existence, render-pass state, barrier placement, dispatch dimensions and presentation state. A strict C unit test exercises valid ordering and invalid transitions.

## Important limitations
- This module is currently a standalone IR contract and validator. It is not yet connected to upstream hle_nvn.c, vka_exec.c, Maxwell shader translation, actual Vulkan resource creation, or queue submission.
- It does not translate shader instructions or issue GPU commands.
- Resource IDs must eventually be allocated from the runtime's backing registry; they must not be guessed from guest virtual addresses.
- Image dimensions in the IR are physical allocation dimensions. Guest logical dimensions and viewport/scissor semantics must remain separately recorded when DRS is connected.
- Barriers must be derived from real NVN hazards and Vulkan access history; never synthesize a barrier solely to silence validation.
- Qualcomm and Turnip support must be queried at runtime. Do not infer feature support from GPU family names.

## Next integration gates
1. Add a resource registry backed by actual NVN pool and Vulkan allocation lifetimes, including guest alias identity.
2. Adapt NVN command decoding to emit this IR while preserving command order.
3. Lower IR barriers and passes to Vulkan with exact format/sample/usage checks.
4. Route the existing Maxwell-to-SPIR-V path through the common pipeline cache.
5. Connect the existing DRS controller to eligible IR image allocations and upscale to the unchanged presentation surface.
6. Compare rendered output and synchronization validation on Qualcomm Vulkan and Turnip before enabling the path by default.
