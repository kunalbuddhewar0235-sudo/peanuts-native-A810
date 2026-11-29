#include "memory_governor.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    a810_mem_sample s = {
        .system_available_bytes = 3 * A810_GIB,
        .android_low_memory_threshold_bytes = 512 * A810_MIB,
        .process_bytes = 2 * A810_GIB,
        .configured_android_reserve_bytes = 1 * A810_GIB,
        .vulkan_heap_budget_bytes = 2 * A810_GIB,
        .vulkan_heap_usage_bytes = 512 * A810_MIB,
        .system_memory_valid = true,
        .process_memory_valid = true,
        .vulkan_budget_valid = true
    };
    a810_mem_decision d = a810_mem_govern(&s, A810_MEM_NORMAL);
    assert(d.state == A810_MEM_NORMAL);
    assert(d.process_limit_bytes == 4 * A810_GIB); /* capped at 4 GiB */
    assert(d.gpu_headroom_bytes == 1536 * A810_MIB);

    s.system_available_bytes = 700 * A810_MIB;
    d = a810_mem_govern(&s, A810_MEM_NORMAL);
    assert(d.state == A810_MEM_CRITICAL);
    assert(d.stop_optional_allocations);

    s.system_available_bytes = 3 * A810_GIB;
    s.android_low_memory = false;
    s.allocation_failed = false;
    s.vulkan_budget_valid = false;
    d = a810_mem_govern(&s, A810_MEM_NORMAL);
    assert(d.state == A810_MEM_CONSERVATIVE);
    assert(d.gpu_headroom_bytes == 0);

    s.configured_android_reserve_bytes = 0;
    d = a810_mem_govern(&s, A810_MEM_NORMAL);
    assert(d.state == A810_MEM_CONSERVATIVE);
    assert(d.process_limit_bytes == s.process_bytes);

    s.configured_android_reserve_bytes = 1 * A810_GIB;
    s.vulkan_budget_valid = true;
    s.vulkan_heap_budget_bytes = 2 * A810_GIB;
    s.vulkan_heap_usage_bytes = 2 * A810_GIB;
    d = a810_mem_govern(&s, A810_MEM_NORMAL);
    assert(d.state == A810_MEM_PRESSURE);
    assert(d.trim_gpu_caches);

    /* A missing sample must set every conservative action, not just reject
     * optional allocations. Invalid prior state must also fail closed. */
    d = a810_mem_govern(NULL, A810_MEM_NORMAL);
    assert(d.state == A810_MEM_CONSERVATIVE);
    assert(d.process_limit_bytes == 0);
    assert(d.stop_optional_allocations);
    assert(d.trim_cpu_caches);
    assert(d.trim_gpu_caches);
    assert(d.defer_nonessential_work);

    d = a810_mem_govern(&s, (a810_mem_state)99);
    assert(d.state >= A810_MEM_CONSERVATIVE);

    /* Overflow in process + headroom must saturate before the 4 GiB cap. */
    s.system_available_bytes = UINT64_MAX;
    s.configured_android_reserve_bytes = 1;
    s.process_bytes = UINT64_MAX - 1024;
    s.process_memory_valid = true;
    s.system_memory_valid = true;
    s.vulkan_budget_valid = false;
    d = a810_mem_govern(&s, A810_MEM_NORMAL);
    assert(d.process_limit_bytes == A810_PROCESS_HARD_CAP);

    puts("A810 memory governor policy tests passed");
    return 0;
}
