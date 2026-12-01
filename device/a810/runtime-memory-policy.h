#ifndef A810_RUNTIME_MEMORY_POLICY_H
#define A810_RUNTIME_MEMORY_POLICY_H
#include <stdint.h>

enum {
    A810_MEM_ADMIT_OK = 0,
    A810_MEM_ADMIT_BAD_SAMPLE = -1,
    A810_MEM_ADMIT_PROCESS_CAP = -2,
    A810_MEM_ADMIT_VULKAN_CAP = -3,
    A810_MEM_ADMIT_SYSTEM_RESERVE = -4,
    A810_MEM_ADMIT_OVERFLOW = -5
};

/* RSS and VkDeviceMemory are independent limits: RSS may already include
 * mapped Vulkan pages, so never add existing live Vulkan bytes to RSS. */
static inline int a810_runtime_mem_can_admit(
    uint64_t rss, int rss_valid,
    uint64_t available, int available_valid,
    uint64_t vulkan_live, uint64_t pending, uint64_t request,
    uint64_t process_cap, uint64_t vulkan_cap, uint64_t reserve) {
    if (!rss_valid || !available_valid) return A810_MEM_ADMIT_BAD_SAMPLE;
    if (UINT64_MAX - pending < request) return A810_MEM_ADMIT_OVERFLOW;
    uint64_t growth = pending + request;

    /* Project only the new allocation growth onto current RSS. Existing
     * Vulkan allocations already resident in RSS must not be counted twice. */
    if (process_cap) {
        if (rss > process_cap || growth > process_cap - rss)
            return A810_MEM_ADMIT_PROCESS_CAP;
    }
    if (vulkan_cap) {
        if (vulkan_live > vulkan_cap || growth > vulkan_cap - vulkan_live)
            return A810_MEM_ADMIT_VULKAN_CAP;
    }
    if (available <= reserve || growth > available - reserve)
        return A810_MEM_ADMIT_SYSTEM_RESERVE;
    return A810_MEM_ADMIT_OK;
}
/* A configured zero must not silently disable the runtime safety budget.
 * Zero-valued environment overrides are treated as unset and normalized to
 * the conservative configured limit; do not use zero to bypass admission checks. */
static inline uint64_t a810_runtime_bytes_or_default(uint64_t configured_bytes,
                                                      uint64_t fallback_bytes) {
    return configured_bytes ? configured_bytes : fallback_bytes;
}

#endif
