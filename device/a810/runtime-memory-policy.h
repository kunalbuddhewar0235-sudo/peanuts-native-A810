#ifndef A810_RUNTIME_MEMORY_POLICY_H
#define A810_RUNTIME_MEMORY_POLICY_H
#include <stdint.h>

enum {
    A810_MEM_ADMIT_OK = 0,
    A810_MEM_ADMIT_BAD_SAMPLE = -1,
    A810_MEM_ADMIT_PROCESS_CAP = -2,
    A810_MEM_ADMIT_VULKAN_CAP = -3,
    A810_MEM_ADMIT_SYSTEM_RESERVE = -4,
    A810_MEM_ADMIT_OVERFLOW = -5,
    A810_MEM_ADMIT_UNIFIED_CAP = -6
};

/* Conservative unified process + GPU commitment ceiling. PSS/RSS can include some
 * mapped GPU pages, so summing tracked VkDeviceMemory may double-count those pages;
 * this intentionally fails early rather than exceeding the 4 GiB total commitment. */
static inline int a810_runtime_mem_can_admit(
    uint64_t rss, int rss_valid,
    uint64_t available, int available_valid,
    uint64_t vulkan_live, uint64_t pending, uint64_t request,
    uint64_t cap, uint64_t reserve) {
    if (!rss_valid || !available_valid) return A810_MEM_ADMIT_BAD_SAMPLE;
    if (UINT64_MAX - pending < request) return A810_MEM_ADMIT_OVERFLOW;
    uint64_t growth = pending + request;
    if (cap) {
        if (UINT64_MAX - rss < vulkan_live) return A810_MEM_ADMIT_OVERFLOW;
        uint64_t committed = rss + vulkan_live;
        if (committed > cap || growth > cap - committed)
            return A810_MEM_ADMIT_UNIFIED_CAP;
    }
    if (available <= reserve || growth > available - reserve)
        return A810_MEM_ADMIT_SYSTEM_RESERVE;
    return A810_MEM_ADMIT_OK;
}
#endif
