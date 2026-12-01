#include "a810_graphics_ir.h"
static const A810IrResource *find_resource(const A810IrResource *r,
                                               size_t n,
                                               A810IrResourceId id) {
    if (!r || !id)
        return NULL;

    for (size_t i = 0; i < n; ++i) {
        if (r[i].id == id)
            return &r[i];
    }

    return NULL;
}
void a810_ir_validator_init(A810IrValidator *v){if(v)*v=(A810IrValidator){0};}
A810IrResult a810_ir_validate_resource(const A810IrResource *r){
 if(!r||!r->id||!r->size_bytes||(r->kind!=A810_IR_BUFFER&&r->kind!=A810_IR_IMAGE))return A810_IR_INVALID_ARGUMENT;
 if(r->kind==A810_IR_IMAGE&&(!r->width||!r->height||!r->layers||!r->levels||!r->samples))return A810_IR_RESOURCE_ERROR;
 if(r->kind==A810_IR_BUFFER&&(r->width||r->height||r->layers||r->levels||r->samples))return A810_IR_RESOURCE_ERROR;
 return A810_IR_VALID;
}
A810IrResult a810_ir_validate_command(A810IrValidator *v,const A810IrCommand *c,const A810IrResource *r,size_t n){
 if(!v||!c||(!r&&n))return A810_IR_INVALID_ARGUMENT;
 if(!c->sequence||c->sequence<=v->last_sequence){++v->errors;return A810_IR_SEQUENCE_ERROR;}
 A810IrResult e=A810_IR_VALID;
 switch(c->opcode){
 case A810_IR_OP_BEGIN_PASS:{const A810IrResource *color=find_resource(r,n,c->data.pass.color);const A810IrResource *depth=c->data.pass.depth?find_resource(r,n,c->data.pass.depth):NULL;
 if(v->in_render_pass||!c->data.pass.width||!c->data.pass.height||!color||color->kind!=A810_IR_IMAGE||c->data.pass.width>color->width||c->data.pass.height>color->height||(c->data.pass.depth&&(!depth||depth->kind!=A810_IR_IMAGE)))e=A810_IR_STATE_ERROR;else v->in_render_pass=true;break;}
 case A810_IR_OP_END_PASS:if(!v->in_render_pass)e=A810_IR_STATE_ERROR;else v->in_render_pass=false;break;
 case A810_IR_OP_BARRIER:{const A810IrBarrier *b=&c->data.barrier;if(v->in_render_pass||!find_resource(r,n,b->resource))e=A810_IR_RESOURCE_ERROR;else if((b->old_layout==b->new_layout&&b->src_access==A810_IR_ACCESS_NONE&&b->dst_access==A810_IR_ACCESS_NONE)||b->src_stage==A810_IR_STAGE_NONE||b->dst_stage==A810_IR_STAGE_NONE)e=A810_IR_SYNC_ERROR;break;}
 case A810_IR_OP_DRAW:if(!v->in_render_pass)e=A810_IR_STATE_ERROR;break;
 case A810_IR_OP_DISPATCH:if(v->in_render_pass||!c->data.dispatch.x||!c->data.dispatch.y||!c->data.dispatch.z)e=A810_IR_STATE_ERROR;break;
 case A810_IR_OP_COPY:if(v->in_render_pass||!find_resource(r,n,c->data.copy.src)||!find_resource(r,n,c->data.copy.dst)||!c->data.copy.bytes)e=A810_IR_RESOURCE_ERROR;break;
 case A810_IR_OP_PRESENT:{const A810IrResource *im=find_resource(r,n,c->data.present.image);if(v->in_render_pass||v->presented||!im||im->kind!=A810_IR_IMAGE||im->sparse)e=A810_IR_STATE_ERROR;else v->presented=true;break;}
 default:e=A810_IR_INVALID_ARGUMENT;break;
 }
 if(e==A810_IR_VALID)v->last_sequence=c->sequence;else ++v->errors;return e;
}
