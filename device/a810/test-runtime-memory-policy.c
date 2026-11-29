#include "runtime-memory-policy.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    const uint64_t MiB = 1024ULL * 1024ULL;
    const uint64_t GiB = 1024ULL * MiB;
    assert(a810_runtime_mem_can_admit(1536*MiB,1,3*GiB,1,2*GiB,0,128*MiB,4*GiB,1*GiB) == A810_MEM_ADMIT_OK);
    assert(a810_runtime_mem_can_admit(3900*MiB,1,3*GiB,1,2*GiB,0,256*MiB,4*GiB,1*GiB) == A810_MEM_ADMIT_UNIFIED_CAP);
    assert(a810_runtime_mem_can_admit(2*GiB,1,3*GiB,1,3900*MiB,0,256*MiB,4*GiB,1*GiB) == A810_MEM_ADMIT_UNIFIED_CAP);
    assert(a810_runtime_mem_can_admit(2*GiB,1,1100*MiB,1,2*GiB,0,128*MiB,4*GiB,1*GiB) == A810_MEM_ADMIT_SYSTEM_RESERVE);
    assert(a810_runtime_mem_can_admit(2*GiB,1,1200*MiB,1,2*GiB,200*MiB,1,4*GiB,1*GiB) == A810_MEM_ADMIT_SYSTEM_RESERVE);
    assert(a810_runtime_mem_can_admit(0,0,3*GiB,1,0,0,1,4*GiB,1*GiB) == A810_MEM_ADMIT_BAD_SAMPLE);
    assert(a810_runtime_mem_can_admit(2*GiB,1,3*GiB,1,2*GiB,UINT64_MAX-4,8,4*GiB,1*GiB) == A810_MEM_ADMIT_OVERFLOW);
    assert(a810_runtime_mem_can_admit(2*GiB,1,3*GiB,1,2*GiB,0,1,0,1*GiB) == A810_MEM_ADMIT_OK);
    puts("A810 runtime Vulkan memory policy tests passed");
    return 0;
}
