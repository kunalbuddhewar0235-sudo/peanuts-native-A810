#include "a810_graphics_ir.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 const A810IrResource r[]={{.id=1,.kind=A810_IR_IMAGE,.size_bytes=16777216,.width=1920,.height=1080,.layers=1,.levels=1,.samples=1},{.id=2,.kind=A810_IR_BUFFER,.size_bytes=4096}};
 assert(a810_ir_validate_resource(&r[0])==A810_IR_VALID);assert(a810_ir_validate_resource(&r[1])==A810_IR_VALID);
 A810IrValidator v;a810_ir_validator_init(&v);
 A810IrCommand c={.opcode=A810_IR_OP_BEGIN_PASS,.sequence=1,.data.pass={.color=1,.width=1280,.height=720}};
 assert(a810_ir_validate_command(&v,&c,r,2)==A810_IR_VALID);
 c=(A810IrCommand){.opcode=A810_IR_OP_DRAW,.sequence=2};assert(a810_ir_validate_command(&v,&c,r,2)==A810_IR_VALID);
 c=(A810IrCommand){.opcode=A810_IR_OP_BARRIER,.sequence=3,.data.barrier={.resource=1,.old_layout=A810_IR_LAYOUT_COLOR_ATTACHMENT,.new_layout=A810_IR_LAYOUT_SHADER_READ,.src_stage=A810_IR_STAGE_COLOR_OUTPUT,.dst_stage=A810_IR_STAGE_FRAGMENT,.src_access=A810_IR_ACCESS_WRITE,.dst_access=A810_IR_ACCESS_READ}};
 assert(a810_ir_validate_command(&v,&c,r,2)==A810_IR_RESOURCE_ERROR);
 c=(A810IrCommand){.opcode=A810_IR_OP_END_PASS,.sequence=3};assert(a810_ir_validate_command(&v,&c,r,2)==A810_IR_VALID);
 c=(A810IrCommand){.opcode=A810_IR_OP_BARRIER,.sequence=4,.data.barrier={.resource=1,.old_layout=A810_IR_LAYOUT_COLOR_ATTACHMENT,.new_layout=A810_IR_LAYOUT_SHADER_READ,.src_stage=A810_IR_STAGE_COLOR_OUTPUT,.dst_stage=A810_IR_STAGE_FRAGMENT,.src_access=A810_IR_ACCESS_WRITE,.dst_access=A810_IR_ACCESS_READ}};
 assert(a810_ir_validate_command(&v,&c,r,2)==A810_IR_VALID);
 c=(A810IrCommand){.opcode=A810_IR_OP_PRESENT,.sequence=5,.data.present={.image=1}};assert(a810_ir_validate_command(&v,&c,r,2)==A810_IR_VALID);
 assert(a810_ir_validate_command(&v,&c,r,2)==A810_IR_SEQUENCE_ERROR);assert(v.errors==2);
 puts("A810 graphics IR validation tests passed");return 0;
}
