#include "memory_governor.h"

static uint64_t min_u64(uint64_t a, uint64_t b) { return a < b ? a : b; }

a810_mem_decision a810_mem_govern(const a810_mem_sample *s,
                                  a810_mem_state previous_state) {
    a810_mem_decision d = {0};
    uint64_t reserve, system_headroom, dynamic_limit;

    if (!s) {
        /* No sample means no trustworthy headroom. Fail closed consistently:
         * reject growth and request every safe cache-trim/defer action. */
        d.state = A810_MEM_CONSERVATIVE;
        d.process_limit_bytes = 0;
        d.gpu_headroom_bytes = 0;
        d.stop_optional_allocations = true;
        d.trim_cpu_caches = true;
        d.trim_gpu_caches = true;
        d.defer_nonessential_work = true;
        return d;
    }

    /* An invalid enum must not weaken the pressure policy. */
    if (previous_state < A810_MEM_NORMAL || previous_state > A810_MEM_CRITICAL)
        previous_state = A810_MEM_CRITICAL;

    reserve = s->configured_android_reserve_bytes;
    if (!s->system_memory_valid || !s->process_memory_valid || reserve == 0) {
        d.state = A810_MEM_CONSERVATIVE;
        d.process_limit_bytes = min_u64(A810_PROCESS_HARD_CAP,
                                       s->process_memory_valid ? s->process_bytes : 0);
        d.stop_optional_allocations = true;
        d.defer_nonessential_work = true;
    } else {
        system_headroom = s->system_available_bytes > reserve
                        ? s->system_available_bytes - reserve : 0;
        /* Existing process bytes are already resident; only additional
         * growth may consume measured headroom above Android's reserve. */
        dynamic_limit = s->process_bytes + system_headroom;
        if (dynamic_limit < s->process_bytes) dynamic_limit = UINT64_MAX;
        d.process_limit_bytes = min_u64(A810_PROCESS_HARD_CAP, dynamic_limit);

        if (s->allocation_failed ||
            (s->android_low_memory) ||
            s->system_available_bytes <= reserve) {
            d.state = A810_MEM_CRITICAL;
        } else if (s->android_low_memory_threshold_bytes &&
                   s->system_available_bytes <=
                       (UINT64_MAX - s->android_low_memory_threshold_bytes < reserve
                            ? UINT64_MAX
                            : s->android_low_memory_threshold_bytes + reserve)) {
            d.state = A810_MEM_PRESSURE;
        } else if (system_headroom < (512ULL * A810_MIB)) {
            d.state = A810_MEM_CONSERVATIVE;
        } else {
            d.state = A810_MEM_NORMAL;
        }

        /* Hysteresis: require stronger headroom to leave a pressure state.
         * The integration layer should also enforce a recovery dwell time. */
        if (previous_state >= A810_MEM_PRESSURE &&
            d.state < A810_MEM_PRESSURE &&
            system_headroom < (1024ULL * A810_MIB)) {
            d.state = A810_MEM_CONSERVATIVE;
        }
    }

    if (s->vulkan_budget_valid) {
        d.gpu_headroom_bytes =
            s->vulkan_heap_budget_bytes > s->vulkan_heap_usage_bytes
            ? s->vulkan_heap_budget_bytes - s->vulkan_heap_usage_bytes : 0;
    } else {
        /* Unknown GPU budget is not unlimited GPU memory. */
        d.gpu_headroom_bytes = 0;
        if (d.state < A810_MEM_CONSERVATIVE)
            d.state = A810_MEM_CONSERVATIVE;
    }
    if (s->vulkan_budget_valid && d.gpu_headroom_bytes == 0 &&
        d.state < A810_MEM_CRITICAL) {
        d.state = A810_MEM_PRESSURE;
    } else if (s->vulkan_budget_valid &&
               d.gpu_headroom_bytes < 256ULL * A810_MIB &&
               d.state < A810_MEM_PRESSURE) {
        d.state = A810_MEM_PRESSURE;
    }

    d.stop_optional_allocations = d.state >= A810_MEM_PRESSURE;
    d.trim_cpu_caches = d.state >= A810_MEM_CONSERVATIVE;
    d.trim_gpu_caches = d.state >= A810_MEM_PRESSURE;
    d.defer_nonessential_work = d.state >= A810_MEM_PRESSURE;
    return d;
}
