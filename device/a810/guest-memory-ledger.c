#include "guest-memory-ledger.h"
#include <string.h>
#include <stdbool.h>

static void ledger_lock(a810_guest_memory_ledger *l) { while (atomic_exchange_explicit(&l->lock, true, memory_order_acquire)) { } }
static void ledger_unlock(a810_guest_memory_ledger *l) { atomic_store_explicit(&l->lock, false, memory_order_release); }

void a810_guest_ledger_init(a810_guest_memory_ledger *l, uint64_t limit) {
    if (!l) return;
    memset(l, 0, sizeof(*l));
    atomic_init(&l->lock, false);
    l->limit_bytes = limit;
}

static a810_guest_backing *find(a810_guest_memory_ledger *l, uint64_t id) {
    for (size_t i = 0; i < A810_GUEST_LEDGER_MAX_BACKINGS; ++i)
        if (l->entries[i].live && l->entries[i].backing_id == id) return &l->entries[i];
    return NULL;
}

static a810_guest_backing *free_slot(a810_guest_memory_ledger *l) {
    for (size_t i = 0; i < A810_GUEST_LEDGER_MAX_BACKINGS; ++i)
        if (!l->entries[i].live) return &l->entries[i];
    return NULL;
}

a810_guest_ledger_result a810_guest_ledger_acquire(a810_guest_memory_ledger *l,
                                                    uint64_t id, uint64_t bytes,
                                                    a810_guest_owner owner) {
    if (!l || !id || !bytes || (owner != A810_GUEST_OWNER_CPU && owner != A810_GUEST_OWNER_GPU)) return A810_GUEST_LEDGER_INVALID;
    ledger_lock(l);
    if (!l->limit_bytes) { ledger_unlock(l); return A810_GUEST_LEDGER_INVALID; }
    a810_guest_backing *b = find(l, id);
    if (b) {
        if (b->bytes != bytes) { ledger_unlock(l); return A810_GUEST_LEDGER_MISMATCH; }
        uint32_t *refs = owner == A810_GUEST_OWNER_CPU ? &b->cpu_refs : &b->gpu_refs;
        if (*refs == UINT32_MAX) { ledger_unlock(l); return A810_GUEST_LEDGER_OVERFLOW; }
        ++*refs; /* CPU/GPU aliases of one physical backing are charged exactly once. */
        ledger_unlock(l);
        return A810_GUEST_LEDGER_OK;
    }
    if (bytes > l->limit_bytes || l->committed_bytes > l->limit_bytes - bytes)
        { ledger_unlock(l); return A810_GUEST_LEDGER_LIMIT; }
    b = free_slot(l);
    if (!b) { ledger_unlock(l); return A810_GUEST_LEDGER_FULL; }
    *b = (a810_guest_backing){ .backing_id=id, .bytes=bytes,
        .cpu_refs=owner == A810_GUEST_OWNER_CPU,
        .gpu_refs=owner == A810_GUEST_OWNER_GPU, .live=1 };
    l->committed_bytes += bytes;
    ++l->live_backings;
    ledger_unlock(l);
    return A810_GUEST_LEDGER_OK;
}

a810_guest_ledger_result a810_guest_ledger_release(a810_guest_memory_ledger *l,
                                                    uint64_t id, a810_guest_owner owner) {
    if (!l || !id || (owner != A810_GUEST_OWNER_CPU && owner != A810_GUEST_OWNER_GPU))
        return A810_GUEST_LEDGER_INVALID;
    ledger_lock(l);
    a810_guest_backing *b = find(l, id);
    if (!b) { ledger_unlock(l); return A810_GUEST_LEDGER_NOT_FOUND; }
    uint32_t *refs = owner == A810_GUEST_OWNER_CPU ? &b->cpu_refs : &b->gpu_refs;
    if (!*refs) { ledger_unlock(l); return A810_GUEST_LEDGER_NOT_FOUND; }
    --*refs;
    if (!b->cpu_refs && !b->gpu_refs) {
        l->committed_bytes -= b->bytes;
        --l->live_backings;
        memset(b, 0, sizeof(*b));
    }
    ledger_unlock(l);
    return A810_GUEST_LEDGER_OK;
}

int a810_guest_ledger_valid(a810_guest_memory_ledger *l) {
    if (!l) return 0;
    ledger_lock(l);
    if (!l->limit_bytes || l->committed_bytes > l->limit_bytes) { ledger_unlock(l); return 0; }
    uint64_t sum = 0; uint32_t count = 0;
    for (size_t i = 0; i < A810_GUEST_LEDGER_MAX_BACKINGS; ++i) {
        const a810_guest_backing *b = &l->entries[i];
        if (!b->live) continue;
        if (!b->backing_id || !b->bytes || (!b->cpu_refs && !b->gpu_refs) ||
            UINT64_MAX - sum < b->bytes) { ledger_unlock(l); return 0; }
        sum += b->bytes; ++count;
        for (size_t j = i + 1; j < A810_GUEST_LEDGER_MAX_BACKINGS; ++j)
            if (l->entries[j].live && l->entries[j].backing_id == b->backing_id) { ledger_unlock(l); return 0; }
    }
    int ok = sum == l->committed_bytes && count == l->live_backings;
    ledger_unlock(l);
    return ok;
}
