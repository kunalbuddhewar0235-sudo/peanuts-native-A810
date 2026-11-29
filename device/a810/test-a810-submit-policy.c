#include "a810_submit_policy.h"
#include <assert.h>
#include <limits.h>
#include <stdio.h>
static A810SubmitInfo base(void) {
    return (A810SubmitInfo){ .queue_id = 1, .command_buffer_count = 1,
        .flush_epoch = 7 };
}
int main(void) {
    A810SubmitInfo a = base(), b = base();
    assert(a810_submit_can_coalesce(&a, &b));
    b.signal_count = 1;
    assert(a810_submit_can_coalesce(&a, &b));
    a.signal_count = 1;
    assert(!a810_submit_can_coalesce(&a, &b));
    a = base(); b = base(); b.has_fence = true;
    assert(a810_submit_can_coalesce(&a, &b));
    a.has_fence = true;
    assert(!a810_submit_can_coalesce(&a, &b));
    a = base(); b = base(); b.wait_count = 1;
    assert(!a810_submit_can_coalesce(&a, &b));
    b = base(); b.queue_id++;
    assert(!a810_submit_can_coalesce(&a, &b));
    b = base(); b.flush_epoch++;
    assert(!a810_submit_can_coalesce(&a, &b));
    b = base(); b.is_present = true;
    assert(!a810_submit_can_coalesce(&a, &b));
    b = base(); b.is_sparse_bind = true;
    assert(!a810_submit_can_coalesce(&a, &b));
    b = base(); b.has_external_sync = true;
    assert(!a810_submit_can_coalesce(&a, &b));
    a = base(); b = base(); a.command_buffer_count = UINT32_MAX;
    assert(!a810_submit_can_coalesce(&a, &b));
    a.command_buffer_count = 0;
    assert(!a810_submit_can_coalesce(&a, &b));
    assert(!a810_submit_can_coalesce(NULL, &b));
    puts("A810 conservative submit-coalescing policy tests passed");
    return 0;
}
