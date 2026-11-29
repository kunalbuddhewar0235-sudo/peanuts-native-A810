#include "switch_guest_memory.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    /* Pool sizes are an explicit profile input; this fixture is not a claim
       about Nintendo's undocumented per-pool split. */
    const PnSwitchMemoryConfig c = {
        .guest_ram_bytes = UINT64_C(4) << 30,
        .pool_bytes = {
            UINT64_C(3200) << 20, UINT64_C(128) << 20,
            UINT64_C(128) << 20, UINT64_C(640) << 20
        },
        .address_bits = 42
    };
    PnSwitchMemoryState s;
    assert(pn_switch_memory_init(&s, &c) == PN_MEM_OK);
    assert(pn_switch_pool_reserve(&s, &c, PN_POOL_APPLET, 16 << 20) == PN_MEM_OK);
    assert(pn_switch_pool_reserve(&s, &c, PN_POOL_APPLET, 200 << 20) == PN_MEM_LIMIT);
    assert(pn_switch_heap_resize(&s, &c, (UINT64_C(64) << 20) + 1) == PN_MEM_ALIGNMENT);
    assert(pn_switch_heap_resize(&s, &c, UINT64_C(2048) << 20) == PN_MEM_OK);
    assert(pn_switch_heap_resize(&s, &c, UINT64_C(4096) << 20) == PN_MEM_LIMIT);
    assert(pn_switch_pool_release(&s, PN_POOL_APPLET, 17 << 20) == PN_MEM_INVALID);
    assert(pn_switch_pool_release(&s, PN_POOL_APPLET, 16 << 20) == PN_MEM_OK);
    assert(pn_switch_guest_range_valid(&c, (UINT64_C(1) << 37), 4096));
    assert(!pn_switch_guest_range_valid(&c, (UINT64_C(1) << 38) - 4, 8));
    assert(!pn_switch_guest_range_valid(&c, 0, 0));
    PnSwitchMemoryConfig bad = c; bad.address_bits = 40;
    assert(pn_switch_memory_init(&s, &bad) == PN_MEM_INVALID);
    puts("Switch guest memory policy tests passed");
    return 0;
}
