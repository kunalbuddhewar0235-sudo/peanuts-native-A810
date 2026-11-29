#include "switch_guest_memory.h"
#include <string.h>

static bool config_valid(const PnSwitchMemoryConfig *c) {
    if (!c || !c->guest_ram_bytes) return false;
    if (c->address_bits != 32 && c->address_bits != 36 &&
        c->address_bits != 39 && c->address_bits != 42) return false;
    uint64_t sum = 0;
    for (unsigned i = 0; i < PN_SWITCH_POOL_COUNT; ++i) {
        if (UINT64_MAX - sum < c->pool_bytes[i]) return false;
        sum += c->pool_bytes[i];
    }
    return sum <= c->guest_ram_bytes;
}

PnSwitchMemoryResult pn_switch_memory_init(PnSwitchMemoryState *s,
                                            const PnSwitchMemoryConfig *c) {
    if (!s || !config_valid(c)) return PN_MEM_INVALID;
    memset(s, 0, sizeof(*s));
    s->application_heap_limit = c->pool_bytes[PN_POOL_APPLICATION];
    return PN_MEM_OK;
}

PnSwitchMemoryResult pn_switch_pool_reserve(PnSwitchMemoryState *s,
                                             const PnSwitchMemoryConfig *c,
                                             PnSwitchPool pool, uint64_t bytes) {
    if (!s || !config_valid(c) || pool < 0 || pool >= PN_SWITCH_POOL_COUNT || s->used_bytes[pool] > c->pool_bytes[pool]) return PN_MEM_INVALID;
    if (bytes > c->pool_bytes[pool] - s->used_bytes[pool]) return PN_MEM_LIMIT;
    s->used_bytes[pool] += bytes;
    return PN_MEM_OK;
}

PnSwitchMemoryResult pn_switch_pool_release(PnSwitchMemoryState *s,
                                             PnSwitchPool pool, uint64_t bytes) {
    if (!s || pool < 0 || pool >= PN_SWITCH_POOL_COUNT) return PN_MEM_INVALID;
    if (bytes > s->used_bytes[pool]) return PN_MEM_INVALID;
    s->used_bytes[pool] -= bytes;
    return PN_MEM_OK;
}

PnSwitchMemoryResult pn_switch_heap_resize(PnSwitchMemoryState *s,
                                            const PnSwitchMemoryConfig *c,
                                            uint64_t requested) {
    if (!s || !config_valid(c) || s->used_bytes[PN_POOL_APPLICATION] < s->application_heap_bytes) return PN_MEM_INVALID;
    if (requested % PN_SWITCH_HEAP_GRANULE) return PN_MEM_ALIGNMENT;
    uint64_t other_app = s->used_bytes[PN_POOL_APPLICATION] - s->application_heap_bytes;
    if (requested > s->application_heap_limit || other_app > s->application_heap_limit - requested)
        return PN_MEM_LIMIT;
    s->used_bytes[PN_POOL_APPLICATION] = other_app + requested;
    s->application_heap_bytes = requested;
    return PN_MEM_OK;
}

bool pn_switch_guest_range_valid(const PnSwitchMemoryConfig *c,
                                  uint64_t address, uint64_t size) {
    if (!config_valid(c) || !size) return false;
    const uint64_t limit = UINT64_C(1) << c->address_bits;
    return address < limit && size <= limit - address;
}
