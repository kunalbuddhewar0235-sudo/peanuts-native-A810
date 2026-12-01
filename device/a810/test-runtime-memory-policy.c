#include "runtime-memory-policy.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    const uint64_t MiB = 1024ULL * 1024ULL;
    const uint64_t GiB = 1024ULL * MiB;
    const uint64_t cap = 4 * GiB, reserve = 1 * GiB;

    /* The two 4 GiB limits are intentionally independent; this is not yet a unified guest-physical-memory cap. */
    /* RSS may already contain mapped Vulkan pages: do not add live Vulkan
       bytes to RSS a second time. Each independent ceiling still has room. */
    /* A zero-valued environment override must fall back to safe defaults,
       not turn the allocation ceiling into a zero-byte cap. */
    assert(a810_runtime_bytes_or_default(0, cap) == cap);
    assert(a810_runtime_bytes_or_default(512*MiB, cap) == 512*MiB);
    assert(a810_runtime_mem_can_admit(2*GiB,1,3*GiB,1,2*GiB,0,128*MiB,
                                      a810_runtime_bytes_or_default(0,cap),
                                      a810_runtime_bytes_or_default(0,cap),
                                      a810_runtime_bytes_or_default(0,reserve)) == A810_MEM_ADMIT_OK);

    assert(a810_runtime_mem_can_admit(3900*MiB,1,3*GiB,1,2*GiB,0,256*MiB,
                                      cap,cap,reserve) == A810_MEM_ADMIT_PROCESS_CAP);
    assert(a810_runtime_mem_can_admit(2*GiB,1,3*GiB,1,3900*MiB,0,256*MiB,
                                      cap,cap,reserve) == A810_MEM_ADMIT_VULKAN_CAP);
    assert(a810_runtime_mem_can_admit(1*GiB,1,1100*MiB,1,1*GiB,0,128*MiB,
                                      cap,cap,reserve) == A810_MEM_ADMIT_SYSTEM_RESERVE);
    assert(a810_runtime_mem_can_admit(1*GiB,1,1200*MiB,1,1*GiB,200*MiB,1,
                                      cap,cap,reserve) == A810_MEM_ADMIT_SYSTEM_RESERVE);
    assert(a810_runtime_mem_can_admit(0,0,3*GiB,1,0,0,1,cap,cap,reserve)
                                      == A810_MEM_ADMIT_BAD_SAMPLE);
    assert(a810_runtime_mem_can_admit(2*GiB,1,3*GiB,1,2*GiB,UINT64_MAX-4,8,
                                      cap,cap,reserve) == A810_MEM_ADMIT_OVERFLOW);
    assert(a810_runtime_mem_can_admit(2*GiB,1,3*GiB,1,2*GiB,0,1,0,0,reserve)
                                      == A810_MEM_ADMIT_OK);
    puts("A810 independent RSS/Vulkan memory policy tests passed");
    return 0;
}
