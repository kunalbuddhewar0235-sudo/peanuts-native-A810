#ifndef A810_GUEST_MEMORY_LEDGER_H
#define A810_GUEST_MEMORY_LEDGER_H
#include <stdint.h>
#include <stddef.h>
#include <stdatomic.h>

#define A810_GUEST_LEDGER_MAX_BACKINGS 1024u

typedef enum {
    A810_GUEST_OWNER_CPU = 0,
    A810_GUEST_OWNER_GPU = 1
} a810_guest_owner;

typedef enum {
    A810_GUEST_LEDGER_OK = 0,
    A810_GUEST_LEDGER_INVALID = -1,
    A810_GUEST_LEDGER_LIMIT = -2,
    A810_GUEST_LEDGER_FULL = -3,
    A810_GUEST_LEDGER_MISMATCH = -4,
    A810_GUEST_LEDGER_OVERFLOW = -5,
    A810_GUEST_LEDGER_NOT_FOUND = -6
} a810_guest_ledger_result;

typedef struct {
    uint64_t backing_id;
    uint64_t bytes;
    uint32_t cpu_refs;
    uint32_t gpu_refs;
    uint8_t live;
} a810_guest_backing;

typedef struct {
    a810_guest_backing entries[A810_GUEST_LEDGER_MAX_BACKINGS];
    uint64_t limit_bytes;
    uint64_t committed_bytes;
    uint32_t live_backings;
    atomic_flag lock;
} a810_guest_memory_ledger;

void a810_guest_ledger_init(a810_guest_memory_ledger *ledger, uint64_t limit_bytes);
a810_guest_ledger_result a810_guest_ledger_acquire(a810_guest_memory_ledger *ledger,
                                                    uint64_t backing_id, uint64_t bytes,
                                                    a810_guest_owner owner);
a810_guest_ledger_result a810_guest_ledger_release(a810_guest_memory_ledger *ledger,
                                                    uint64_t backing_id,
                                                    a810_guest_owner owner);
int a810_guest_ledger_valid(const a810_guest_memory_ledger *ledger);
#endif
