#include "a810_drs.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 PnDrs d;pn_drs_init(&d,true);
 PnDrsSample slow={25,23,16.67f,97};
 for(int i=0;i<7;i++)assert(pn_drs_update(&d,&slow)==1.0f);
 float lower=pn_drs_update(&d,&slow);assert(lower<1.0f&&lower>=.5f);
 for(int i=0;i<11;i++)assert(pn_drs_update(&d,&slow)==lower);
 pn_drs_set_enabled(&d,false);assert(pn_drs_update(&d,&slow)==1.0f);
 pn_drs_set_enabled(&d,true);
 PnDrsSample fast={9,5,16.67f,25};for(int i=0;i<100;i++)pn_drs_update(&d,&fast);
 assert(d.scale<=1.0f&&d.scale>=.5f&&d.scale>lower);
 PnDrsSample cpu={30,-1,16.67f,-1};for(int i=0;i<40;i++)pn_drs_update(&d,&cpu);
 assert(d.scale>=.5f);puts("A810 DRS controller tests passed");return 0;
}
