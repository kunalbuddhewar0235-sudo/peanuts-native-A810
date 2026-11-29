#include "guest-memory-ledger.h"
#include <stdlib.h>
#include <stdio.h>

#define MiB (UINT64_C(1024) * 1024)
#define GiB (UINT64_C(1024) * MiB)

#define CHECK(expr) do { \
    if (!(expr)) { \
        fprintf(stderr, "CHECK failed: %s at %s:%d\n", #expr, __FILE__, __LINE__); \
        return EXIT_FAILURE; \
    } \
} while (0)

int main(void) {
    a810_guest_memory_ledger l;
    a810_guest_ledger_init(&l, 4 * GiB);
    CHECK(a810_guest_ledger_acquire(&l, 1, 3 * GiB, A810_GUEST_OWNER_CPU) == A810_GUEST_LEDGER_OK);
    CHECK(a810_guest_ledger_acquire(&l, 1, 3 * GiB, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_OK);
    CHECK(l.committed_bytes == 3 * GiB && l.live_backings == 1);
    CHECK(a810_guest_ledger_acquire(&l, 1, 2 * GiB, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_MISMATCH);
    CHECK(a810_guest_ledger_acquire(&l, 2, 2 * GiB, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_LIMIT);
    CHECK(a810_guest_ledger_release(&l, 1, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_OK);
    CHECK(l.committed_bytes == 3 * GiB);
    CHECK(a810_guest_ledger_release(&l, 1, A810_GUEST_OWNER_CPU) == A810_GUEST_LEDGER_OK);
    CHECK(l.committed_bytes == 3 * GiB);
    CHECK(a810_guest_ledger_release(&l, 1, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_OK);
    CHECK(l.committed_bytes == 0 && l.live_backings == 0);
    CHECK(a810_guest_ledger_release(&l, 1, A810_GUEST_OWNER_CPU) == A810_GUEST_LEDGER_NOT_FOUND);
    CHECK(a810_guest_ledger_acquire(&l, 3, 4 * GiB, A810_GUEST_OWNER_GPU) == A810_GUEST_LEDGER_OK);
    CHECK(a810_guest_ledger_acquire(&l, 4, 1, A810_GUEST_OWNER_CPU) == A810_GUEST_LEDGER_LIMIT);
    CHECK(a810_guest_ledger_valid(&l));
    puts("A810 unified guest backing ledger tests passed");
    return 0;
}
