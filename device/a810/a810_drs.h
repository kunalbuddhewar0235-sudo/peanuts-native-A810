#pragma once
#include <stdbool.h>
typedef struct { float scale,target_ms,gpu_ema_ms,frame_ema_ms; unsigned overload_frames,headroom_frames,cooldown; bool enabled,initialized; } PnDrs;
typedef struct { float frame_ms,gpu_ms,target_ms,gpu_load_pct; } PnDrsSample;
void pn_drs_init(PnDrs*,bool);
void pn_drs_set_enabled(PnDrs*,bool);
float pn_drs_update(PnDrs*,const PnDrsSample*);
