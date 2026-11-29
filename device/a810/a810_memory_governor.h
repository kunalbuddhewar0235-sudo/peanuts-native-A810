#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct { uint64_t hard_cap_bytes,android_reserve_bytes,mem_available_bytes,vulkan_budget_bytes,tracked_bytes,peak_bytes; bool mem_available_valid,vulkan_budget_valid; } PnMemoryGovernor;
void pn_memgov_init(PnMemoryGovernor*,uint64_t,uint64_t);
void pn_memgov_update(PnMemoryGovernor*,uint64_t,bool,uint64_t,bool);
bool pn_memgov_reserve(PnMemoryGovernor*,uint64_t);
bool pn_memgov_release(PnMemoryGovernor*,uint64_t);
uint64_t pn_memgov_limit(const PnMemoryGovernor*);
