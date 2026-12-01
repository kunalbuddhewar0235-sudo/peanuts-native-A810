#include "a810_drs.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    PnDrs d;
    pn_drs_init(&d, true);
    PnDrsSample slow = {25.0f, 23.0f, 16.67f, 97.0f};
    for (int i = 0; i < 8; i++) assert(pn_drs_update(&d, &slow) == 1.0f);
    float lower = pn_drs_update(&d, &slow);
    assert(lower < 1.0f && lower >= 0.50f);

    /* Cooldown blocks repeated per-frame resolution oscillation. */
    for (int i = 0; i < 12; i++) assert(pn_drs_update(&d, &slow) == lower);

    pn_drs_set_enabled(&d, false);
    assert(pn_drs_update(&d, &slow) == 1.0f);
    pn_drs_set_enabled(&d, true);

    PnDrsSample fast = {9.0f, 5.0f, 16.67f, 25.0f};
    for (int i = 0; i < 120; i++) pn_drs_update(&d, &fast);
    assert(d.scale <= 1.0f && d.scale >= 0.50f && d.scale > lower);

    float before_cpu_bound = d.scale;
    PnDrsSample cpu = {30.0f, -1.0f, 16.67f, -1.0f};
    for (int i = 0; i < 40; i++) pn_drs_update(&d, &cpu);
    assert(d.scale == before_cpu_bound);

    for (int i = 0; i < 4000; i++) pn_drs_update(&d, &slow);
    assert(d.scale == 0.50f);
    for (int i = 0; i < 4000; i++) pn_drs_update(&d, &fast);
    assert(d.scale == 1.00f);

    puts("A810 DRS controller tests passed");
    return 0;
}
