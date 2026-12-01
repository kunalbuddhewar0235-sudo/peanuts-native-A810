#ifndef A810_SUBMIT_POLICY_H
#define A810_SUBMIT_POLICY_H
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    uint32_t queue_id;
    uint32_t command_buffer_count;
    uint32_t wait_count;
    uint32_t signal_count;
    uint64_t flush_epoch;
    bool has_fence;
    bool is_present;
    bool is_sparse_bind;
    bool has_external_sync;
} A810SubmitInfo;
/* Conservative same-queue batching predicate. The caller must keep flush_epoch
 * stable and must never batch across NVN flush/present boundaries. */
bool a810_submit_can_coalesce(const A810SubmitInfo *previous,
                              const A810SubmitInfo *next);
#endif
