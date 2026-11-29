#include "a810_memory_governor.h"
void pn_memgov_init(PnMemoryGovernor*g,uint64_t cap,uint64_t reserve){if(g)*g=(PnMemoryGovernor){.hard_cap_bytes=cap,.android_reserve_bytes=reserve};}
void pn_memgov_update(PnMemoryGovernor*g,uint64_t avail,bool mv,uint64_t budget,bool bv){if(!g)return;g->mem_available_valid=mv;g->vulkan_budget_valid=bv;if(mv)g->mem_available_bytes=avail;if(bv)g->vulkan_budget_bytes=budget;}
uint64_t pn_memgov_limit(const PnMemoryGovernor*g){
 if(!g)return 0;uint64_t n=g->hard_cap_bytes;
 if(g->mem_available_valid){uint64_t h=g->mem_available_bytes>g->android_reserve_bytes?g->mem_available_bytes-g->android_reserve_bytes:0;if(h<n)n=h;}
 /* An unavailable VK_EXT_memory_budget is unknown, not a zero-byte heap. */
 if(g->vulkan_budget_valid&&g->vulkan_budget_bytes<n)n=g->vulkan_budget_bytes;return n;
}
bool pn_memgov_reserve(PnMemoryGovernor*g,uint64_t n){uint64_t lim=pn_memgov_limit(g);if(!g||n>lim||g->tracked_bytes>lim-n)return false;g->tracked_bytes+=n;if(g->tracked_bytes>g->peak_bytes)g->peak_bytes=g->tracked_bytes;return true;}
bool pn_memgov_release(PnMemoryGovernor*g,uint64_t n){if(!g||n>g->tracked_bytes)return false;g->tracked_bytes-=n;return true;}
