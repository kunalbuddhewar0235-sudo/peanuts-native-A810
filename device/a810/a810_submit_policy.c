#include "a810_submit_policy.h"
#include <limits.h>
bool a810_submit_can_coalesce(const A810SubmitInfo *a,
                              const A810SubmitInfo *b) {
    if (!a || !b || !a->command_buffer_count || !b->command_buffer_count)
        return false;
    if (a->queue_id != b->queue_id || a->flush_epoch != b->flush_epoch)
        return false;
    if (UINT32_MAX - a->command_buffer_count < b->command_buffer_count)
        return false;
    if (a->wait_count || b->wait_count)
        return false;
    if (a->signal_count || a->has_fence)
        return false;
    if (a->is_present || b->is_present ||
        a->is_sparse_bind || b->is_sparse_bind ||
        a->has_external_sync || b->has_external_sync)
        return false;
    /* A signal/fence on b remains the terminal output of the merged batch. */
    return true;
}
