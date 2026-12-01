#!/usr/bin/env python3
"""Apply live DRS + Vulkan image-backing ledger hooks to the pinned upstream tree."""
from pathlib import Path

ROOT = Path("upstream/dm/gfx/vk_android")
DEVICE = Path("device/a810")
def edit(path, old, new, label):
    p = ROOT / path
    s = p.read_text()
    if new in s:
        return
    if old not in s:
        raise SystemExit(f"{label}: expected upstream anchor missing in {p}")
    p.write_text(s.replace(old, new, 1))

# Dynamic DRS consumes the replay's own per-frame GPU timestamps and a host frame interval.
# It changes the existing NVN render-target scaler's factor at frame boundaries.
p = ROOT / "vka.h"
s = p.read_text()
old = "uint8_t rsc, rs_no;"
new = "uint8_t rsc, rs_no, rsc_q;"
if new not in s:
    if old not in s: raise SystemExit("DRS: vka_img scale fields anchor missing")
    p.write_text(s.replace(old, new, 1))
edit("vka.h",
     "extern uint32_t vka_rs_q;   // the factor in quarters (VKRS_ONE = 1x: off), set once by vka_rs_init before anything is replayed",
     "extern uint32_t vka_rs_q;   // current render-target factor in quarters; DRS may update it at frame boundaries",
     "DRS factor declaration")
edit("vka_tex.c",
     "if (g_rswant) { im->w = vkrs_dim(im->w, vka_rs_q); im->h = vkrs_dim(im->h, vka_rs_q); im->rsc = 1; zs = 0;",
     "if (g_rswant) { im->w = vkrs_dim(im->w, vka_rs_q); im->h = vkrs_dim(im->h, vka_rs_q); im->rsc = 1; im->rsc_q = vka_rs_q; zs = 0;",
     "DRS image scale tag")
edit("vka_resscale.inc",
     "if (!!im->rsc == !!up) return 1;",
     "if (!!im->rsc == !!up && (!up || im->rsc_q == vka_rs_q)) return 1;",
     "DRS scale transition")
edit("vka_resscale.inc",
     "im->w = n->w; im->h = n->h; im->pool_fit = n->pool_fit; im->rsc = (uint8_t)(up != 0);",
     "im->w = n->w; im->h = n->h; im->pool_fit = n->pool_fit; im->rsc = (uint8_t)(up != 0); im->rsc_q = up ? vka_rs_q : 0;",
     "DRS scale swap")
edit("vka_resscale.inc",
     "if (im->rsc) return 1;   // (changes on the recording thread only, which is the one asking)",
     "if (im->rsc && im->rsc_q == vka_rs_q) return 1;   // already at the requested dynamic scale",
     "DRS scale-up request")
edit("vka_draw.c",
     "if (all) for (int i = 0; i < n; i++) if (!im[i]->rsc) { int r = vka_tex_rs_up(im[i], g_cb);",
     "if (all) for (int i = 0; i < n; i++) if (!im[i]->rsc || im[i]->rsc_q != vka_rs_q) { int r = vka_tex_rs_up(im[i], g_cb);",
     "DRS render-pass target transition")
edit("vka_draw.c",
     "if (!vka_rs_on() || !has_rt || !rt || !g_cb) return 0;",
     "if (!has_rt || !rt || !g_cb) return 0;",
     "DRS allow transitions back to native resolution")
edit("vka_draw.c",
     "if (all && !could) return 1;               // all scaled already",
     """if (vka_rs_q == VKRS_ONE) {
        if (!any) return 0;
        for (int i = 0; i < n; i++) if (im[i]->rsc && !vka_tex_rs_down(im[i], g_cb, RS_WHY_PASS_MIX)) return -1;
        return 0;
    }
    if (all && !could) {
        int changed = 0;
        for (int i = 0; i < n; i++) if (im[i]->rsc && im[i]->rsc_q != vka_rs_q) changed = 1;
        if (!changed) return 1;
    }""",
     "DRS native-resolution and factor transition")
edit("vka_draw.c",
     "if (all) for (int i = 0; i < n; i++) if (!im[i]->rsc || im[i]->rsc_q != vka_rs_q) { int r = vka_tex_rs_up(im[i], g_cb);",
     "if (all) for (int i = 0; i < n; i++) if (!im[i]->rsc || im[i]->rsc_q != vka_rs_q) { int r = vka_tex_rs_up(im[i], g_cb);",
     "DRS factor transition idempotence")
edit("vka_draw.c",
     "int rs = vka_rs_on() ? vka_rp_rs(rt, has_rt) : 0;",
     "int rs = vka_rp_rs(rt, has_rt);",
     "DRS render pass always reconciles scale")

# DRS controller is compiled into the existing Vulkan replay translation unit.
# A sample uses previous frame's completed GPU time; unavailable GPU timestamps are -1.
edit("vka_exec.c",
     '#include "vka_warmnote.h"   // PEANUTS',
     '#include "vka_warmnote.h"   // PEANUTS\n#include "../../../../device/a810/a810_drs.h"\n#include "../../../../device/a810/a810_drs.c"',
     "DRS controller include")
edit("vka_exec.c",
     '#include "../../../../device/a810/a810_drs.c"',
     """#include "../../../../device/a810/a810_drs.c"
static PnDrs g_a810_drs;
static int g_a810_drs_init;
static uint64_t g_a810_drs_host_ns;
double mtl_gpu_ms(uint64_t f);
int nvn_game_fps(void);""",
     "DRS controller state")
edit("vka_exec.c",
     "g_frame = f; vka_ctl_frame(f);",
     """g_frame = f; vka_ctl_frame(f);
    {
        const char *on = getenv("DM_A810_DRS");
        int drs_on = on && !strcmp(on, "1");  // opt-in only: preserve game-native resolution changes by default
        if (!g_a810_drs_init) {
            pn_drs_init(&g_a810_drs, drs_on);
            g_a810_drs_init = 1;
            VLOG("A810 DRS: %s (set DM_A810_DRS=1 in this game's Advanced settings to enable)", drs_on ? "enabled" : "disabled by default; game-native resolution");
        }
        if (g_a810_drs.enabled) {
            uint64_t now = now_ns();
            double frame_ms = g_a810_drs_host_ns && now > g_a810_drs_host_ns ? (double)(now - g_a810_drs_host_ns) / 1e6 : 0.0;
            double gpu_ms = f ? mtl_gpu_ms(f - 1) : -1.0;
            g_a810_drs_host_ns = now;
            /* Read the game's effective frame target from the NVN host. It follows
             * the title's own limiter / present interval and can change at runtime.
             * Do not impose a global 30 FPS target on 60 FPS or variable-rate titles. */
            int game_fps = nvn_game_fps();
            if (frame_ms > 0.0 && frame_ms < 1000.0 && game_fps > 0 && game_fps <= 60) {
                PnDrsSample sample = { .frame_ms = (float)frame_ms,
                    .gpu_ms = gpu_ms > 0.0 && gpu_ms < 1000.0 ? (float)gpu_ms : -1.0f,
                    .target_ms = 1000.0f / (float)game_fps, .gpu_load_pct = -1.0f };
                float scale = pn_drs_update(&g_a810_drs, &sample);
                uint32_t q = (uint32_t)(scale * 4.0f + 0.5f);
                if (q < 2) q = 2;
                if (q > 4) q = 4;
                if (q != vka_rs_q) {
                    VLOG("A810 DRS: frame %llu, %.1f ms CPU frame, %.1f ms GPU, scale %.3f -> Vulkan render-target factor %u/4",
                         (unsigned long long)f, frame_ms, gpu_ms, scale, q);
                    vka_rs_q = q;
                }
            }
        }
    }""",
     "DRS frame feedback")
# Existing controller uses a negative gpu_load_pct as unavailable; its gpu_known check is fixed by its own source in the project.
# GPU timestamp retrieval is asynchronous and can legitimately return -1; no GPU evidence means no downscale.

# Track the lifetime of real VkDeviceMemory backings used by NVN images. This intentionally monitors image memory
# only; guest pools, buffers, swapchain and non-image Vulkan allocations remain separate accounting domains.
p = ROOT / "vka_imgmem.c"
s = p.read_text()
inc = '#include "vka_zshare.h"'
add = inc + '\n#include "../../../../device/a810/guest-memory-ledger.h"\n#include "../../../../device/a810/guest-memory-ledger.c"\n#include <inttypes.h>\n#include <pthread.h>\nstatic a810_guest_memory_ledger g_a810_image_ledger;\nstatic pthread_once_t g_a810_image_ledger_once = PTHREAD_ONCE_INIT;\nstatic void a810_image_ledger_init(void) { a810_guest_ledger_init(&g_a810_image_ledger, UINT64_MAX); }\nstatic void a810_image_ledger_add(VkDeviceMemory dm, uint64_t bytes) {\n    pthread_once(&g_a810_image_ledger_once, a810_image_ledger_init);\n    a810_guest_ledger_result r = a810_guest_ledger_acquire(&g_a810_image_ledger, (uint64_t)(uintptr_t)dm, bytes, A810_GUEST_OWNER_GPU);\n    if (r != A810_GUEST_LEDGER_OK) VRED_ONCE("A810 image ledger: acquire backing %p bytes %llu failed (%d)", (void *)(uintptr_t)dm, (unsigned long long)bytes, r);\n    else if (g_a810_image_ledger.committed_bytes > (UINT64_C(4) << 30)) VRED_ONCE("A810 image ledger: tracked Vulkan image backings exceed 4 GiB: %llu MiB (image-memory domain only)", (unsigned long long)(g_a810_image_ledger.committed_bytes >> 20));\n}\nstatic void a810_image_ledger_drop(VkDeviceMemory dm) {\n    if (!dm) return;\n    pthread_once(&g_a810_image_ledger_once, a810_image_ledger_init);\n    a810_guest_ledger_result r = a810_guest_ledger_release(&g_a810_image_ledger, (uint64_t)(uintptr_t)dm, A810_GUEST_OWNER_GPU);\n    if (r != A810_GUEST_LEDGER_OK) VRED_ONCE("A810 image ledger: release backing %p failed (%d)", (void *)(uintptr_t)dm, r);\n}'
if add not in s:
    if inc not in s: raise SystemExit("ledger: include anchor missing")
    s = s.replace(inc, add, 1)
# Dedicated image allocations: one ledger reference for the backing lifetime.
s=s.replace("m->size = mr->size;\n    pthread_mutex_lock(&g_imu); S.ded++;", "m->size = mr->size; a810_image_ledger_add(m->dm, mr->size);\n    pthread_mutex_lock(&g_imu); S.ded++;", 1)
# Shared 64 MiB block: count the allocation once when created; release only when the block is actually freed.
s=s.replace("if (!ok) S.fail++;", "if (ok) a810_image_ledger_add(nb->dm, BLOCK);\n         if (!ok) S.fail++;", 1)
s=s.replace("if (nb) { if (nb->dm) vk.vkFreeMemory(V.dev, nb->dm, NULL);", "if (nb) { if (nb->dm) { a810_image_ledger_drop(nb->dm); vk.vkFreeMemory(V.dev, nb->dm, NULL); }", 1)
s=s.replace("if (gone) { vk.vkFreeMemory(V.dev, gone->dm, NULL);", "if (gone) { a810_image_ledger_drop(gone->dm); vk.vkFreeMemory(V.dev, gone->dm, NULL);", 1)
# Zero-shared allocations: one ledger reference per actual VkDeviceMemory object, not per image.
s=s.replace("if ((r = vk.vkBindImageMemory(V.dev, img, dm, 0))) { vk.vkFreeMemory(V.dev, dm, NULL); return r; }\n        pthread_mutex_lock(&g_imu); int k = vkz_add", "if ((r = vk.vkBindImageMemory(V.dev, img, dm, 0))) { vk.vkFreeMemory(V.dev, dm, NULL); return r; }\n        a810_image_ledger_add(dm, mr->size);\n        pthread_mutex_lock(&g_imu); int k = vkz_add", 1)
s=s.replace("if (k < 0) { m->dm = dm; return VK_SUCCESS; }", "if (k < 0) { m->dm = dm; m->size = mr->size; return VK_SUCCESS; }", 1)
# The zero-share table's allocation is dropped only when the final image releases it.
s=s.replace("if (last == 1) vk.vkFreeMemory(V.dev, m->dm, NULL);", "if (last == 1) { a810_image_ledger_drop(m->dm); vk.vkFreeMemory(V.dev, m->dm, NULL); }", 1)
# Table-full fallback (m->z == 0, no block) behaves as a dedicated allocation.
s=s.replace("if (!m->blk) {\n        vk.vkFreeMemory(V.dev, m->dm, NULL);", "if (!m->blk) {\n        if (m->size) a810_image_ledger_drop(m->dm);\n        vk.vkFreeMemory(V.dev, m->dm, NULL);", 1)
p.write_text(s)

def append_tsv_row(path, row, label):
    lines = path.read_text(encoding="utf-8").splitlines()
    name = row.split("\\t", 1)[0]
    found = [line for line in lines if line and not line.startswith("#") and line.split("\\t", 1)[0] == name]
    if found:
        if found != [row]:
            raise SystemExit(f"{label}: conflicting existing row for {name}: {found}")
        return
    path.write_text("\\n".join(lines + [row]) + "\\n", encoding="utf-8")

# Expose the opt-in as a persistent per-game Advanced setting in the APK.
append_tsv_row(Path("upstream/docs/env_switches.tsv"),
               "DM_A810_DRS\\tswitch\\t1 enables optional A810 GPU-time-driven render-target scaling; default 0 preserves game-native resolution changes",
               "A810 DRS environment table")
append_tsv_row(Path("upstream/docs/advanced_settings.tsv"),
               "DM_A810_DRS\\tadvanced\\tGraphics\\tAdaptive resolution\\tGPU-bound games miss their frame-time target\\ttoggle\\tOff=0;On=1\\tOff (game-native resolution)\\tgame\\tExperimental: test each game; scaling can reduce image quality\\t\\t\\t\\t",
               "A810 DRS Advanced setting")
print("Applied live A810 DRS frame-feedback and Vulkan image-backing ledger hooks.")
