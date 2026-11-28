#include "nvn_range.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint64_t end = 0;
    assert(nvn_range_end_u64(0, 0, &end) && end == 0);
    assert(nvn_range_end_u64(12, 20, &end) && end == 32);
    assert(!nvn_range_end_u64(UINT64_MAX - 3, 8, &end));
    assert(!nvn_range_end_u64(1, 1, NULL));

    assert(nvn_range_within_u64(0, 256, 256));
    assert(nvn_range_within_u64(255, 1, 256));
    assert(nvn_range_within_u64(256, 0, 256));
    assert(!nvn_range_within_u64(257, 0, 256));
    assert(!nvn_range_within_u64(255, 2, 256));
    assert(!nvn_range_within_u64(UINT64_MAX, 2, UINT64_MAX));

    puts("NVN checked-range tests passed");
    return 0;
}
