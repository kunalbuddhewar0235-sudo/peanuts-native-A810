#include "a810_memory_governor.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#define MiB (UINT64_C(1024)*1024)
int main(void) {
    PnMemoryGovernor g;
    pn_memgov_init(&g,UINT64_C(4)*1024*MiB,768*MiB);
    pn_memgov_update(&g,6000*MiB,true,0,false);
    assert(pn_memgov_limit(&g)==UINT64_C(4)*1024*MiB);
    assert(pn_memgov_reserve(&g,3*1024*MiB));
    assert(!pn_memgov_reserve(&g,2*1024*MiB));
    assert(pn_memgov_release(&g,3*1024*MiB));
    pn_memgov_update(&g,1200*MiB,true,0,false);
    assert(pn_memgov_limit(&g)==432*MiB);
    assert(!pn_memgov_reserve(&g,433*MiB));
    pn_memgov_update(&g,3000*MiB,true,256*MiB,true);
    assert(pn_memgov_limit(&g)==256*MiB);
    assert(pn_memgov_reserve(&g,256*MiB));
    assert(!pn_memgov_reserve(&g,1));
    assert(!pn_memgov_release(&g,257*MiB));
    assert(pn_memgov_release(&g,256*MiB));
    puts("A810 memory governor tests passed");
    return 0;
}
