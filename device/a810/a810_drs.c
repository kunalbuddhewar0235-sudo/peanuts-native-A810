#include "a810_drs.h"
#define MIN_SCALE .50f
#define MAX_SCALE 1.00f
#define STEP .025f
#define ALPHA .20f
#define HYST 8u
#define COOLDOWN 12u
static float clampf(float x,float a,float b){return x<a?a:(x>b?b:x);}
void pn_drs_init(PnDrs*d,bool on){if(d)*d=(PnDrs){.scale=MAX_SCALE,.enabled=on};}
void pn_drs_set_enabled(PnDrs*d,bool on){if(!d)return;d->enabled=on;d->overload_frames=d->headroom_frames=d->cooldown=0;if(!on){d->scale=MAX_SCALE;d->initialized=false;}}
float pn_drs_update(PnDrs*d,const PnDrsSample*s){
 if(!d||!s)return MAX_SCALE;if(!d->enabled)return d->scale=MAX_SCALE;
 if(!(s->frame_ms>0)||!(s->target_ms>0))return d->scale;
 d->target_ms=s->target_ms;
 if(!d->initialized){d->frame_ema_ms=s->frame_ms;d->gpu_ema_ms=s->gpu_ms>0?s->gpu_ms:s->frame_ms;d->initialized=true;return d->scale;}
 d->frame_ema_ms+=ALPHA*(s->frame_ms-d->frame_ema_ms);
 if(s->gpu_ms>0)d->gpu_ema_ms+=ALPHA*(s->gpu_ms-d->gpu_ema_ms);
 const bool known=s->gpu_ms>0||s->gpu_load_pct>=0;
 const bool over=(s->gpu_load_pct>=90)||(known&&d->gpu_ema_ms>=s->target_ms*.92f)||d->frame_ema_ms>=s->target_ms*1.08f;
 const bool head=(!known||(s->gpu_load_pct>=0&&s->gpu_load_pct<=75)||d->gpu_ema_ms<=s->target_ms*.72f)&&d->frame_ema_ms<=s->target_ms*.88f;
 if(over){d->overload_frames++;d->headroom_frames=0;}else if(head){d->headroom_frames++;d->overload_frames=0;}else d->overload_frames=d->headroom_frames=0;
 if(d->cooldown){d->cooldown--;return d->scale;}
 if(d->overload_frames>=HYST){d->scale=clampf(d->scale-STEP,MIN_SCALE,MAX_SCALE);d->overload_frames=0;d->cooldown=COOLDOWN;}
 else if(d->headroom_frames>=HYST){d->scale=clampf(d->scale+STEP,MIN_SCALE,MAX_SCALE);d->headroom_frames=0;d->cooldown=COOLDOWN;}
 return d->scale;
}
