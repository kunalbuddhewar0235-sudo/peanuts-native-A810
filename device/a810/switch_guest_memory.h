#pragma once
/*
 * Switch guest-memory policy foundation for Peanuts Native.
 *
 * This models guest accounting only. It does not allocate Android RAM, emulate
 * Horizon kernel objects, or replace the upstream SVC/MMU implementation.
 * Pool sizes must come from a verified firmware/title profile; no split is
 * invented here.
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define PN_SWITCH_HEAP_GRANULE (UINT64_C(2) * 1024 * 1024)
#define PN_SWITCH_POOL_COUNT 4

typedef enum {
    PN_POOL_APPLICATION = 0,
    PN_POOL_APPLET = 1,
    PN_POOL_SECURE_SYSTEM = 2,
    PN_POOL_NONSECURE_SYSTEM = 3
} PnSwitchPool;

typedef struct {
    uint64_t guest_ram_bytes;
    uint64_t pool_bytes[PN_SWITCH_POOL_COUNT];
    uint8_t address_bits; /* Switch 1: 32, 36, 39; 42-bit VA from 23.0.0+ */
} PnSwitchMemoryConfig;

typedef struct {
    uint64_t used_bytes[PN_SWITCH_POOL_COUNT];
    uint64_t application_heap_bytes;
    uint64_t application_heap_limit;
} PnSwitchMemoryState;

typedef enum {
    PN_MEM_OK = 0,
    PN_MEM_INVALID = -1,
    PN_MEM_LIMIT = -2,
    PN_MEM_ALIGNMENT = -3,
    PN_MEM_ADDRESS_RANGE = -4
} PnSwitchMemoryResult;

PnSwitchMemoryResult pn_switch_memory_init(PnSwitchMemoryState *state,
                                            const PnSwitchMemoryConfig *config);
PnSwitchMemoryResult pn_switch_pool_reserve(PnSwitchMemoryState *state,
                                             const PnSwitchMemoryConfig *config,
                                             PnSwitchPool pool, uint64_t bytes);
PnSwitchMemoryResult pn_switch_pool_release(PnSwitchMemoryState *state,
                                             PnSwitchPool pool, uint64_t bytes);
PnSwitchMemoryResult pn_switch_heap_resize(PnSwitchMemoryState *state,
                                            const PnSwitchMemoryConfig *config,
                                            uint64_t requested_bytes);
bool pn_switch_guest_range_valid(const PnSwitchMemoryConfig *config,
                                  uint64_t address, uint64_t size);
