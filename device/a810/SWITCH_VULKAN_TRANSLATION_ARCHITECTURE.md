# A810 Switch-to-Adreno Vulkan translation architecture

## Selected production path

Use the pinned Peanuts Native Android Vulkan shader pipeline. Do not create a second Maxwell shader compiler or route shaders through the Metal backend.

```
Switch package (user-owned dump)
  -> shader_split.py / game profile tables
  -> dmsh_xlate (Ryujinx Maxwell translator)
  -> SPIR-V 1.3 for Vulkan
  -> SPIR-V validation and Vulkan-specific variants/reflection
  -> dmsh_vk.lib (versioned, resumable shader library)
  -> Android NVN/Vulkan replay (vka_shader.c, vka_pso.c, vka_exec.c)
  -> selected Android Vulkan driver
  -> Adreno 810 GPU
```

The Android pipeline is already present in the pinned upstream source:
- `dm/gfx/tools/vk_android_build.py`: offline Switch shader-to-SPIR-V build, Vulkan-specific ABI and versioned library.
- `dm/gfx/tools/vk_android_spv.py`: SPIR-V parsing and Vulkan lowering/variants.
- `dm/gfx/tools/dmsh_xlate/Program.cs`: Ryujinx-based Maxwell instruction translator.
- `dm/gfx/tools/dmsh_xlate_android/`: Android NativeAOT shared-library form used by the on-device builder.
- `android/SHADERS.md`: build, cache, validation and replay contract.
- `dm/gfx/vk_android/vka_shader.c`: runtime shader-library loading, variant selection and VkShaderModule creation.
- `dm/gfx/vk_android/vka_pso.c` and `vka_exec.c`: Vulkan pipeline creation and command replay.

The Android app's packer stage builds and packages `libdmsh_xlate.so` and SPIRV-Tools. The game-specific SPIR-V library is produced from the user's own game package during the shader preparation/packing workflow, not by the generic CI APK build (CI has no game dump to translate).

## Runtime responsibilities

1. Preserve NVN command ordering and guest-visible semantics in the existing NVN frontend.
2. Use the existing offline shader translator and the game's shader facts/profile to resolve texture, image, vertex input/output and compute metadata.
3. Validate every emitted module for the Vulkan 1.3 target environment before writing the library.
4. Load only a shader library whose game ID, translator chain, Vulkan chain and ABI match the runtime; use the upstream compatibility rules for older libraries.
5. Let the selected Vulkan driver compile SPIR-V into its own device-specific executable representation. Do not generate Qualcomm machine code in this project.
6. Keep shader library generation resumable and content-addressed; reuse valid cached per-shader results and rebuild only invalidated entries.
7. Test the same runtime path on Qualcomm's system Vulkan and Mesa Turnip where supported.

## Role of the A810 graphics IR

`a810_graphics_ir` remains a driver-independent validation/diagnostic contract. It is not an extra mandatory translation stage and must not duplicate or replace the existing NVN command replay. Do not add an IR round-trip to every draw or dispatch unless profiling demonstrates a need and correctness tests prove it safe.

## CI and validation gates

The generic APK CI can verify that the Android translator and SPIRV-Tools shared libraries build, that the APK packages the expected ARM64 libraries, and that the source-level shader pipeline tests pass. It cannot prove game-specific shaders compile or render without a user-owned game package and a physical Adreno device.

For a game-specific validation run:
- Build the library with `DM_GAME=<profile-id> python3 dm/gfx/tools/vk_android_build.py --target vulkan <package-dir> <cache-dir>`.
- Run `vk_android_build.py --check <cache-dir>/v-<chain>/dmsh_vk.lib` to validate every module with `spirv-val`.
- Run the Android shader-library self-test and enable the runtime shader-library check on the target phone.
- Verify actual title rendering, compute workloads, synchronization and frame captures on both Qualcomm Vulkan and Turnip; a successful SPIR-V validation is not proof of correct pixels or Adreno execution.

## Explicit limitations

- The existence of the upstream offline translator and Vulkan replay is not proof that every game shader translates or that a game renders correctly on Adreno 810.
- The earlier standalone IR tests do not establish end-to-end NVN-to-Vulkan integration.
- The generic CI APK build has no game dump and cannot produce a game-specific shader library.
- Adreno 810 hardware validation is still required; no performance or compatibility claim should be made from host-side unit tests alone.
