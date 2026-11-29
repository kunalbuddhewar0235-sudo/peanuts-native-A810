#include "a810_memory_governor.h"
void pn_memgov_init(PnMemoryGovernor *g, uint64_t cap, uint64_t reserve) {
    if (g) *g = (PnMemoryGovernor){ .hard_cap_bytes=cap, .android_reserve_bytes=reserve };
}
void pn_memgov_update(PnMemoryGovernor *g, uint64_t available, bool mem_valid,
                      uint64_t budget, bool budget_valid) {
    if (!g) return;
    g->mem_available_valid = mem_valid;
    g->vulkan_budget_valid = budget_valid;
    if (mem_valid) g->mem_available_bytes = available;
    if (budget_valid) g->vulkan_budget_bytes = budget;
}
uint64_t pn_memgov_limit(const PnMemoryGovernor *g) {
    if (!g) return 0;
    uint64_t limit = g->hard_cap_bytes;
    if (g->mem_available_valid) {
        uint64_t headroom = g->mem_available_bytes > g->android_reserve_bytes
            ? g->mem_available_bytes - g->android_reserve_bytes : 0;
        if (headroom < limit) limit = headroom;
    }
    /* Missing VK_EXT_memory_budget is unknown, not a zero-byte heap. */
    if (g->vulkan_budget_valid && g->vulkan_budget_bytes < limit)
        limit = g->vulkan_budget_bytes;
    return limit;
}
bool pn_memgov_reserve(PnMemoryGovernor *g, uint64_t bytes) {
    if (!g) return false;
    uint64_t limit = pn_memgov_limit(g);
    if (bytes > limit || g->tracked_bytes > limit - bytes) return false;
    g->tracked_bytes += bytes;
    if (g->tracked_bytes > g->peak_bytes) g->peak_bytes = g->tracked_bytes;
    return true;
}
bool pn_memgov_release(PnMemoryGovernor *g, uint64_t bytes) {
    if (!g || bytes > g->tracked_bytes) return false;
    g->tracked_bytes -= bytes;
    return true;
}
