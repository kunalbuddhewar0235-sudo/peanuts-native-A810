#include "../../upstream/dm/gfx/vk_android/vka_texlimit.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

int main(void) {
    vktl_cfg cfg = vktl_cfg_default();
    vktl_in in = {
        .img_bytes = 1024ULL * VKTL_MIB,
        .mem_total = 8ULL * 1024 * VKTL_MIB,
        .mem_avail = 3ULL * 1024 * VKTL_MIB,
        .heap_size = 8ULL * 1024 * VKTL_MIB,
        .heap_budget = 8ULL * 1024 * VKTL_MIB,
        .heap_usage = 2ULL * 1024 * VKTL_MIB,
        .process_rss = 3800ULL * VKTL_MIB,
        .process_cap = 4096ULL * VKTL_MIB,
        .psi_some10 = 0.0
    };
    uint64_t limit = vktl_limit(&in, &cfg, 0);
    assert(limit <= 1320ULL * VKTL_MIB);
    assert(limit >= in.img_bytes);

    in.process_rss = 4096ULL * VKTL_MIB;
    limit = vktl_limit(&in, &cfg, 0);
    assert(limit <= in.img_bytes);

    /* Unknown RSS does not fabricate a process reading; the existing
     * independent system-RAM, Vulkan-budget and PSI controls still apply. */
    in.process_rss = 0;
    limit = vktl_limit(&in, &cfg, 0);
    assert(limit > 0);

    /* A disabled cap leaves the established upstream policy unchanged. */
    in.process_cap = 0;
    uint64_t without_cap = vktl_limit(&in, &cfg, 0);
    assert(without_cap == limit);

    puts("A810 process-aware texture-cache governor tests passed");
    return 0;
}
