#ifndef PEANUTS_A810_MEMORY_GOVERNOR_H
#define PEANUTS_A810_MEMORY_GOVERNOR_H

#include <stdbool.h>
#include <stdint.h>

#define A810_MIB (1024ULL * 1024ULL)
#define A810_GIB (1024ULL * A810_MIB)
#define A810_PROCESS_HARD_CAP (4ULL * A810_GIB)

typedef enum {
    A810_MEM_NORMAL = 0,
    A810_MEM_CONSERVATIVE = 1,
    A810_MEM_PRESSURE = 2,
    A810_MEM_CRITICAL = 3
} a810_mem_state;

typedef struct {
    uint64_t system_available_bytes;
    uint64_t android_low_memory_threshold_bytes;
    uint64_t process_bytes;
    uint64_t configured_android_reserve_bytes;
    uint64_t vulkan_heap_budget_bytes;
    uint64_t vulkan_heap_usage_bytes;
    bool system_memory_valid;
    bool process_memory_valid;
    bool vulkan_budget_valid;
    bool android_low_memory;
    bool allocation_failed;
} a810_mem_sample;

typedef struct {
    a810_mem_state state;
    uint64_t process_limit_bytes;
    uint64_t gpu_headroom_bytes;
    bool stop_optional_allocations;
    bool trim_cpu_caches;
    bool trim_gpu_caches;
    bool defer_nonessential_work;
} a810_mem_decision;

/*
 * Pure policy function. The caller supplies fresh telemetry and owns all
 * Android/Vulkan collection and fence-safe resource reclamation.
 *
 * The 4 GiB process ceiling is enforced by the Vulkan dispatch governor using
 * a conservative combined PSS/RSS + tracked VkDeviceMemory commitment estimate.
 * Per-heap Vulkan budget checks remain an additional driver-reported constraint.
 */
a810_mem_decision a810_mem_govern(const a810_mem_sample *sample,
                                  a810_mem_state previous_state);

#endif
