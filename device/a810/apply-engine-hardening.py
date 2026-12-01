#!/usr/bin/env python3
"""Apply checked-range hardening to the pinned NVN/Vulkan engine source.

This deliberately changes only arithmetic and bounds checks. It does not turn
unsupported NVN commands into fake no-ops or claim universal game support.
"""
from pathlib import Path

root = Path("upstream/dm/gfx/nvn")
source = root / "hle_nvn.c"
header = root / "nvn_range.h"
if not source.is_file():
    raise SystemExit(f"Expected pinned NVN source missing: {source}")

header_text = r"""#ifndef NVN_RANGE_H
#define NVN_RANGE_H
#include <stdint.h>

/* Checked half-open range arithmetic for guest addresses and byte counts. */
static inline int nvn_range_end_u64(uint64_t start, uint64_t size, uint64_t *end) {
    if (!end || size > UINT64_MAX - start) return 0;
    *end = start + size;
    return 1;
}

static inline int nvn_range_within_u64(uint64_t start, uint64_t size, uint64_t limit) {
    return start <= limit && size <= limit - start;
}
#endif
"""
if header.exists() and header.read_text(encoding="utf-8") != header_text:
    raise SystemExit(f"Refusing to overwrite unexpected existing file: {header}")
header.write_text(header_text, encoding="utf-8")

s = source.read_text(encoding="utf-8")
if '#include "nvn_range.h"' not in s:
    anchor = '#include "nvn_dirty.h"'
    if s.count(anchor) != 1:
        raise SystemExit("NVN include anchor changed; refusing blind patch")
    s = s.replace(anchor, anchor + '\n#include "nvn_range.h"', 1)

def replace_once(old, new, label):
    global s
    count = s.count(old)
    if count == 0 and new in s:
        return
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}")
    s = s.replace(old, new, 1)

replace_once(
'''    if (off + n > DMSH_PUSH_SIZE || !data) {''',
'''    if (!nvn_range_within_u64(off, n, DMSH_PUSH_SIZE) || !data) {''',
    "push-constant bounds"
)

replace_once(
'''    for (int k = 0; k < g_nvp; k++) { struct vpool *v = g_vp[k]; if (a < (uint64_t)(uintptr_t)v->base || a >= (uint64_t)(uintptr_t)v->base + v->len) continue;
        uint64_t o = a - (uint64_t)(uintptr_t)v->base; ok = 0;
        for (int r = 0; r < v->nrun; r++) if (o >= v->run[r].lo && o + n <= v->run[r].hi) { ok = 1; break; }
        break; }''',
'''    for (int k = 0; k < g_nvp; k++) { struct vpool *v = g_vp[k]; uint64_t base = (uint64_t)(uintptr_t)v->base;
        if (a < base || a - base >= v->len) continue;
        uint64_t o = a - base; ok = 0;
        for (int r = 0; r < v->nrun; r++) if (o >= v->run[r].lo && o <= v->run[r].hi && n <= v->run[r].hi - o) { ok = 1; break; }
        break; }''',
    "sparse host-readable bounds"
)

replace_once(
'''    struct vpool *v = lo ? g_vp[lo - 1] : NULL, *hit = v && a < (uint64_t)(uintptr_t)v->base + v->len && a < (uint64_t)(uintptr_t)v->base + v->size ? v : NULL;
    if (hit && (const void *)hit->pool == pool) return hit;
    for (int k = 0; k < g_nvp; k++) { v = g_vp[k]; if ((const void *)v->pool == pool && a >= (uint64_t)(uintptr_t)v->base && a < (uint64_t)(uintptr_t)v->base + v->size) return v; }''',
'''    struct vpool *v = lo ? g_vp[lo - 1] : NULL;
    uint64_t base = v ? (uint64_t)(uintptr_t)v->base : 0;
    uint64_t offset = v && a >= base ? a - base : UINT64_MAX;
    struct vpool *hit = v && offset < v->len && offset < v->size ? v : NULL;
    if (hit && (const void *)hit->pool == pool) return hit;
    for (int k = 0; k < g_nvp; k++) { v = g_vp[k]; base = (uint64_t)(uintptr_t)v->base;
        if ((const void *)v->pool == pool && a >= base && a - base < v->size) return v; }''',
    "sparse pool address lookup"
)

replace_once(
'''        r = lo < base + v->len && base < hi;''',
'''        r = lo < hi && (lo >= base ? lo - base < v->len : base < hi);''',
    "sparse alias overlap"
)

replace_once(
'''    const uint8_t *rs = NULL, *re = NULL; uint64_t o = a - (uint64_t)(uintptr_t)v->base;
    for (uint64_t at = o & ~0xFFFull; at < o + n && at < v->size && !r; at += 0x1000) {''',
'''    const uint8_t *rs = NULL, *re = NULL; uint64_t o = a - (uint64_t)(uintptr_t)v->base;
    if (o >= v->size) { pthread_mutex_unlock(&g_vp_mu); return 0; }
    if (n > v->size - o) n = v->size - o;
    uint64_t end = o + n;
    for (uint64_t at = o & ~0xFFFull; at < end && at < v->size && !r; at += 0x1000) {''',
    "sparse page-walk range"
)

replace_once(
'''    pthread_mutex_lock(&g_vp_mu); struct vpool *v = vpool_at(pool, a); int ok = v != NULL;
    for (uint64_t o = v ? (a - (uint64_t)(uintptr_t)v->base) & ~0xFFFull : 0, end = v ? a - (uint64_t)(uintptr_t)v->base + n : 0; ok && o < end; o += 0x1000) { const vpte *e = o < v->size ? vpt_get(v, o) : NULL; ok = e && e->phys; }''',
'''    pthread_mutex_lock(&g_vp_mu); struct vpool *v = vpool_at(pool, a); int ok = v != NULL;
    uint64_t offset = v ? a - (uint64_t)(uintptr_t)v->base : 0;
    if (v && offset >= v->size) ok = 0;
    if (v && ok && n > v->size - offset) ok = 0;
    for (uint64_t o = v && ok ? offset & ~0xFFFull : 0, end = v && ok ? offset + n : 0; ok && o < end; o += 0x1000) { const vpte *e = o < v->size ? vpt_get(v, o) : NULL; ok = e && e->phys; }''',
    "sparse mapped range"
)

source.write_text(s, encoding="utf-8")
print("Applied NVN checked-range hardening: push constants, sparse lookup, alias, page walk and mapped-range checks.")
