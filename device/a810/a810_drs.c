#include "a810_drs.h"
#define MIN_SCALE 0.50f
#define MAX_SCALE 1.00f
#define STEP 0.025f
#define ALPHA 0.20f
#define HYST 8u
#define COOLDOWN 12u

static float clampf(float x, float lo, float hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}
void pn_drs_init(PnDrs *d, bool enabled) {
    if (d) *d = (PnDrs){ .scale = MAX_SCALE, .enabled = enabled };
}
void pn_drs_set_enabled(PnDrs *d, bool enabled) {
    if (!d) return;
    d->enabled = enabled;
    d->overload_frames = d->headroom_frames = d->cooldown = 0;
    if (!enabled) { d->scale = MAX_SCALE; d->initialized = false; }
}
float pn_drs_update(PnDrs *d, const PnDrsSample *s) {
    if (!d || !s) return MAX_SCALE;
    if (!d->enabled) return d->scale = MAX_SCALE;
    if (!(s->frame_ms > 0.0f) || !(s->target_ms > 0.0f)) return d->scale;
    d->target_ms = s->target_ms;
    if (!d->initialized) {
        d->frame_ema_ms = s->frame_ms;
        d->gpu_ema_ms = s->gpu_ms > 0.0f ? s->gpu_ms : s->frame_ms;
        d->initialized = true;
        return d->scale;
    }
    d->frame_ema_ms += ALPHA * (s->frame_ms - d->frame_ema_ms);
    if (s->gpu_ms > 0.0f)
        d->gpu_ema_ms += ALPHA * (s->gpu_ms - d->gpu_ema_ms);
    const bool gpu_known = s->gpu_ms > 0.0f || s->gpu_load_pct >= 0.0f;
    /* Never lower resolution for a slow CPU-bound frame without GPU evidence. */
    const bool overloaded =
        (s->gpu_load_pct >= 90.0f) ||
        (gpu_known && d->gpu_ema_ms >= s->target_ms * 0.92f) ||
        (gpu_known && d->frame_ema_ms >= s->target_ms * 1.08f &&
         d->gpu_ema_ms >= s->target_ms * 0.80f);
    const bool headroom =
        (!gpu_known || (s->gpu_load_pct >= 0.0f && s->gpu_load_pct <= 75.0f) ||
         d->gpu_ema_ms <= s->target_ms * 0.72f) &&
        d->frame_ema_ms <= s->target_ms * 0.88f;
    if (overloaded) {
        d->overload_frames++;
        d->headroom_frames = 0;
    } else if (headroom) {
        d->headroom_frames++;
        d->overload_frames = 0;
    } else {
        d->overload_frames = d->headroom_frames = 0;
    }
    if (d->cooldown) { d->cooldown--; return d->scale; }
    if (d->overload_frames >= HYST) {
        d->scale = clampf(d->scale - STEP, MIN_SCALE, MAX_SCALE);
        d->overload_frames = 0;
        d->cooldown = COOLDOWN;
    } else if (d->headroom_frames >= HYST) {
        d->scale = clampf(d->scale + STEP, MIN_SCALE, MAX_SCALE);
        d->headroom_frames = 0;
        d->cooldown = COOLDOWN;
    }
    return d->scale;
}
