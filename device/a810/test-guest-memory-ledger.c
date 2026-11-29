#include "guest-memory-ledger.h"
#include <assert.h>
#include <stdio.h>

#define MiB (UINT64_C(1024) * 1024)
#define GiB (UINT64_C(1024) * MiB)

int main(void) {
    a810_guest_memory_ledger l;
    a810_guest_ledger_init(&l, 4 * GiB);
    assert(a810_guest_ledger_acquire(&l, 1, 3 * GiB, A810_GUEST_OWNER_CPU) == A810_GUEST_LEDGER_OK);
    assert(a810_guest_ledger_acquire(&l, 1, 3 * GiB, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_OK);
    assert(l.committed_bytes == 3 * GiB && l.live_backings == 1);
    assert(a810_guest_ledger_acquire(&l, 1, 2 * GiB, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_MISMATCH);
    assert(a810_guest_ledger_acquire(&l, 2, 2 * GiB, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_LIMIT);
    assert(a810_guest_ledger_release(&l, 1, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_OK);
    assert(l.committed_bytes == 3 * GiB);
    assert(a810_guest_ledger_release(&l, 1, A810_GUEST_OWNER_CPU) == A810_GUEST_LEDGER_OK);
    assert(l.committed_bytes == 3 * GiB);
    assert(a810_guest_ledger_release(&l, 1, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_OK);
    assert(l.committed_bytes == 0 && l.live_backings == 0);
    assert(a810_guest_ledger_release(&l, 1, A810_GUEST_OWNER_CPU) == A810_GUEST_LEDGER_NOT_FOUND);
    assert(a810_guest_ledger_acquire(&l, 3, 4 * GiB, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_OK);
    assert(a810_guest_ledger_acquire(&l, 4, 1, A810_GUEST_OWNER_CPU) == A810_GUEST_LEDGER_LIMIT);
    assert(a810_guest_ledger_valid(&l));
    puts("A810 unified guest backing ledger tests passed");
    return 0;
}
