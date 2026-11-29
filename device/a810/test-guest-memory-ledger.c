#include "guest-memory-ledger.h"
#include <stdlib.h>
#include <stdio.h>
#include <pthread.h>
#include <stdatomic.h>

#define MiB (UINT64_C(1024) * 1024)
#define GiB (UINT64_C(1024) * MiB)

#define CHECK(expr) do { \
    if (!(expr)) { \
        fprintf(stderr, "CHECK failed: %s at %s:%d\\n", #expr, __FILE__, __LINE__); \
        return EXIT_FAILURE; \
    } \
} while (0)

typedef struct { a810_guest_memory_ledger *ledger; a810_guest_owner owner; atomic_int *failed; } worker_args;

static void *ledger_worker(void *opaque) {
    worker_args *a = opaque;
    for (unsigned i = 0; i < 20000; ++i) {
        if (a810_guest_ledger_acquire(a->ledger, 99, 64 * MiB, a->owner) != A810_GUEST_LEDGER_OK ||
            a810_guest_ledger_release(a->ledger, 99, a->owner) != A810_GUEST_LEDGER_OK) {
            atomic_store(a->failed, 1);
            break;
        }
    }
    return NULL;
}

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

    a810_guest_memory_ledger concurrent;
    a810_guest_ledger_init(&concurrent, 4 * GiB);
    atomic_int failed;
    atomic_init(&failed, 0);
    pthread_t threads[8];
    worker_args args[8];
    for (unsigned i = 0; i < 8; ++i) {
        args[i] = (worker_args){ .ledger = &concurrent,
            .owner = (i & 1) ? A810_GUEST_OWNER_GPU : A810_GUEST_OWNER_CPU,
            .failed = &failed };
        CHECK(pthread_create(&threads[i], NULL, ledger_worker, &args[i]) == 0);
    }
    for (unsigned i = 0; i < 8; ++i)
        CHECK(pthread_join(threads[i], NULL) == 0);
    CHECK(atomic_load(&failed) == 0);
    CHECK(concurrent.committed_bytes == 0 && concurrent.live_backings == 0);
    CHECK(a810_guest_ledger_valid(&concurrent));

    puts("A810 unified guest backing ledger tests passed");
    return 0;
}
