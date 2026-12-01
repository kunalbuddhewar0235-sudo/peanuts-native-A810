#ifndef A810_GRAPHICS_IR_H
#define A810_GRAPHICS_IR_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
typedef uint64_t A810IrResourceId;
typedef enum { A810_IR_BUFFER=1, A810_IR_IMAGE=2 } A810IrResourceKind;
typedef enum { A810_IR_LAYOUT_UNDEFINED=0, A810_IR_LAYOUT_GENERAL, A810_IR_LAYOUT_COLOR_ATTACHMENT, A810_IR_LAYOUT_DEPTH_STENCIL_ATTACHMENT, A810_IR_LAYOUT_SHADER_READ, A810_IR_LAYOUT_TRANSFER_SRC, A810_IR_LAYOUT_TRANSFER_DST, A810_IR_LAYOUT_PRESENT } A810IrLayout;
typedef enum { A810_IR_STAGE_NONE=0, A810_IR_STAGE_TRANSFER=1u<<0, A810_IR_STAGE_VERTEX=1u<<1, A810_IR_STAGE_FRAGMENT=1u<<2, A810_IR_STAGE_COMPUTE=1u<<3, A810_IR_STAGE_COLOR_OUTPUT=1u<<4, A810_IR_STAGE_DEPTH=1u<<5, A810_IR_STAGE_HOST=1u<<6 } A810IrStage;
typedef enum { A810_IR_ACCESS_NONE=0, A810_IR_ACCESS_READ=1u<<0, A810_IR_ACCESS_WRITE=1u<<1 } A810IrAccess;
typedef enum { A810_IR_OP_BEGIN_PASS=1, A810_IR_OP_END_PASS, A810_IR_OP_BARRIER, A810_IR_OP_DRAW, A810_IR_OP_DISPATCH, A810_IR_OP_COPY, A810_IR_OP_PRESENT } A810IrOpcode;
typedef struct { A810IrResourceId id; A810IrResourceKind kind; uint64_t guest_address,size_bytes; uint32_t width,height,layers,levels,samples,format; bool externally_owned,sparse; } A810IrResource;
typedef struct { A810IrResourceId resource; A810IrLayout old_layout,new_layout; uint32_t src_stage,dst_stage,src_access,dst_access; } A810IrBarrier;
typedef struct { A810IrOpcode opcode; uint64_t sequence; union { A810IrBarrier barrier; struct { A810IrResourceId color,depth; uint32_t width,height; } pass; struct { uint32_t x,y,z; } dispatch; struct { A810IrResourceId src,dst; uint64_t bytes; } copy; struct { A810IrResourceId image; } present; } data; } A810IrCommand;
typedef struct { uint64_t last_sequence; uint32_t errors; bool in_render_pass,presented; } A810IrValidator;
typedef enum { A810_IR_VALID=0, A810_IR_INVALID_ARGUMENT=-1, A810_IR_SEQUENCE_ERROR=-2, A810_IR_STATE_ERROR=-3, A810_IR_RESOURCE_ERROR=-4, A810_IR_SYNC_ERROR=-5 } A810IrResult;
void a810_ir_validator_init(A810IrValidator*);
A810IrResult a810_ir_validate_resource(const A810IrResource*);
A810IrResult a810_ir_validate_command(A810IrValidator*,const A810IrCommand*,const A810IrResource*,size_t);
#endif
