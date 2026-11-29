#!/usr/bin/env python3
"""Wire Android process telemetry and trim callbacks into the A810 Vulkan runtime."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT / "upstream"

def read(path):
    if not path.is_file():
        raise SystemExit(f"required source missing: {path}")
    return path.read_text(encoding="utf-8")

def replace_once(path, old, new):
    s = read(path)
    if new in s:
        return
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{path}: expected one exact integration anchor, found {n}: {old[:100]!r}")
    path.write_text(s.replace(old, new, 1), encoding="utf-8")

def write_identical_or_new(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_text(encoding="utf-8") != content:
            raise SystemExit(f"refusing to overwrite unexpected file: {path}")
    else:
        path.write_text(content, encoding="utf-8")

if not (UP / ".git").exists():
    raise SystemExit("upstream submodule is not initialized")

# Android Application exists independently in :game; it reports OS memory and trim events.
nxapp = UP / "android/app/src/main/java/dev/nxnative/android/NxApp.java"
replace_once(nxapp,
'''import android.app.Application;
''',
'''import android.app.ActivityManager;
import android.app.Application;
import android.content.ComponentCallbacks2;
import android.os.Debug;
''')
replace_once(nxapp,
'''public final class NxApp extends Application {
    @Override public void onCreate() {
        super.onCreate();
        PickedNup.install(this);
        dev.peanuts.ui.AppScreens.install(this);   // PEANUTS: the app's pages in other processes keep the second display's page (dev.peanuts.ui.AppScreens)
    }
}
''',
'''public final class NxApp extends Application implements ComponentCallbacks2 {
    private static volatile NxApp instance;
    private volatile int lastTrimLevel;

    @Override public void onCreate() {
        super.onCreate();
        instance = this;
        PickedNup.install(this);
        dev.peanuts.ui.AppScreens.install(this);   // PEANUTS: the app's pages in other processes keep the second display's page (dev.peanuts.ui.AppScreens)
        registerActivityLifecycleCallbacks(new ActivityLifecycleCallbacks() {
            @Override public void onActivityCreated(android.app.Activity activity, android.os.Bundle state) {}
            @Override public void onActivityStarted(android.app.Activity activity) {}
            @Override public void onActivityResumed(android.app.Activity activity) {
                lastTrimLevel = 0;
                publishMemorySample();
            }
            @Override public void onActivityPaused(android.app.Activity activity) {}
            @Override public void onActivityStopped(android.app.Activity activity) {}
            @Override public void onActivitySaveInstanceState(android.app.Activity activity, android.os.Bundle state) {}
            @Override public void onActivityDestroyed(android.app.Activity activity) {}
        });
    }

    /** Called after libnxlaunch is loaded and on each Android memory-pressure callback. */
    static void publishMemorySample() {
        NxApp app = instance;
        if (app == null) return;
        ActivityManager am = (ActivityManager) app.getSystemService(ACTIVITY_SERVICE);
        if (am == null) return;
        ActivityManager.MemoryInfo mi = new ActivityManager.MemoryInfo();
        am.getMemoryInfo(mi);
        int trim = app.lastTrimLevel;
        long pssBytes = ((long) Debug.getPss()) * 1024L;
        Native.memorySample(mi.availMem, mi.totalMem, mi.threshold, pssBytes, trim);
    }

    @Override public void onTrimMemory(int level) {
        super.onTrimMemory(level);
        lastTrimLevel = level;
        publishMemorySample();
    }

    @Override public void onLowMemory() {
        super.onLowMemory();
        lastTrimLevel = Math.max(lastTrimLevel, ComponentCallbacks2.TRIM_MEMORY_BACKGROUND);
        publishMemorySample();
    }
}
''')

# Add a guarded Java bridge: NxApp also exists in launcher/packer processes where libnxlaunch is not loaded.
native_java = UP / "android/app/src/main/java/dev/nxnative/android/Native.java"
replace_once(native_java,
'''    private Native() {}\n''',
'''    private Native() {}\n\n    /** Forward Android memory telemetry only after this process has loaded its native host. */
    static synchronized void memorySample(long available, long total, long threshold,
                                           long pss, int trim) {
        if (loaded == null) return; // NxApp also runs in launcher/packer processes without a Vulkan host.
        nativeMemorySample(available, total, threshold, pss, trim);
    }

    private static native void nativeMemorySample(long available, long total, long threshold,
                                                  long pss, int trim);
''')

# Publish the first sample immediately after the game host and JNI shim are loaded.
replace_once(native_java,
'''        loaded = titleId;\n''',
'''        loaded = titleId;\n        NxApp.publishMemorySample();\n''')

jni = UP / "dm/peanuts/peanuts_jni.c"
replace_once(jni,
'''#include <stddef.h>
''',
'''#include <stddef.h>
#include <stdint.h>

#pragma weak nxhost_a810_memory_sample
void nxhost_a810_memory_sample(uint64_t available_bytes, uint64_t total_bytes,
                               uint64_t threshold_bytes, uint64_t pss_bytes, int trim_level);

JNIEXPORT void JNICALL Java_dev_nxnative_android_Native_nativeMemorySample(
    JNIEnv *env, jclass cls, jlong available, jlong total, jlong threshold,
    jlong pss, jint trim) {
    (void)env; (void)cls;
    if (nxhost_a810_memory_sample && available >= 0 && total >= 0 &&
        threshold >= 0 && pss >= 0) {
        nxhost_a810_memory_sample((uint64_t)available, (uint64_t)total,
                                  (uint64_t)threshold, (uint64_t)pss, (int)trim);
    }
}
''')

# The host-side telemetry bridge is part of GFX_C's vk_android/*.c glob.
write_identical_or_new(UP / "dm/gfx/vk_android/a810_android_memory.h", r"""#ifndef A810_ANDROID_MEMORY_H
#define A810_ANDROID_MEMORY_H
#include <stdint.h>
typedef struct {
    uint64_t available_bytes;
    uint64_t total_bytes;
    uint64_t threshold_bytes;
    uint64_t pss_bytes;
    uint64_t sampled_ns;
    int trim_level;
} a810_android_memory_sample;
int a810_android_memory_snapshot(a810_android_memory_sample *out);
#endif
""")
write_identical_or_new(UP / "dm/gfx/vk_android/a810_android_memory.c", r"""#if defined(__ANDROID__)
#include "vka.h"
#include "a810_android_memory.h"
#include <stdatomic.h>
#include <time.h>

extern void vka_tex_android_trim(int level);

static _Atomic uint64_t g_available, g_total, g_threshold, g_pss, g_sampled_ns;
static _Atomic int g_trim_level;

static uint64_t a810_monotonic_ns(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) return 0;
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

/* JNI calls this in the :game process. No Java objects or Android locks cross into the render thread. */
__attribute__((visibility("default")))
void nxhost_a810_memory_sample(uint64_t available, uint64_t total,
                               uint64_t threshold, uint64_t pss, int trim) {
    atomic_store_explicit(&g_available, available, memory_order_relaxed);
    atomic_store_explicit(&g_total, total, memory_order_relaxed);
    atomic_store_explicit(&g_threshold, threshold, memory_order_relaxed);
    atomic_store_explicit(&g_pss, pss, memory_order_relaxed);
    atomic_store_explicit(&g_trim_level, trim < 0 ? 0 : trim, memory_order_relaxed);
    atomic_store_explicit(&g_sampled_ns, a810_monotonic_ns(), memory_order_release);
    vka_tex_android_trim(trim < 0 ? 0 : trim);
}

/* A stale Java sample is never treated as valid. Native /proc telemetry remains the live fallback. */
int a810_android_memory_snapshot(a810_android_memory_sample *out) {
    if (!out) return 0;
    uint64_t stamp = atomic_load_explicit(&g_sampled_ns, memory_order_acquire);
    uint64_t now = a810_monotonic_ns();
    if (!stamp || !now || now < stamp || now - stamp > 30000000000ULL) return 0;
    out->available_bytes = atomic_load_explicit(&g_available, memory_order_relaxed);
    out->total_bytes = atomic_load_explicit(&g_total, memory_order_relaxed);
    out->threshold_bytes = atomic_load_explicit(&g_threshold, memory_order_relaxed);
    out->pss_bytes = atomic_load_explicit(&g_pss, memory_order_relaxed);
    out->trim_level = atomic_load_explicit(&g_trim_level, memory_order_relaxed);
    out->sampled_ns = stamp;
    return out->total_bytes > 0 && out->available_bytes <= out->total_bytes;
}
#endif
""")

# Connect Android trim events to the existing fence-aware texture cache pruner.
tex = UP / "dm/gfx/vk_android/vka_tex.c"
replace_once(tex,
'''static vktl_psi g_psi;   // the pressure policy across updates (vktl_psi_update: hysteresis, so a spike does not flap the limit)
''',
'''static vktl_psi g_psi;   // the pressure policy across updates (vktl_psi_update: hysteresis, so a spike does not flap the limit)
static _Atomic int g_android_trim_level;
static int g_android_trim_seen;
''')
replace_once(tex,
'''    if (g_img_lim && cur_frame < g_lim_frame + (g_psi.pressed ? 15 : 60)) return;
''',
'''    int android_trim = atomic_load_explicit(&g_android_trim_level, memory_order_relaxed);
    if (g_img_lim && android_trim == g_android_trim_seen &&
        cur_frame < g_lim_frame + (g_psi.pressed ? 15 : 60)) return;
    g_android_trim_seen = android_trim;
''')
replace_once(tex,
'''    lim = vklr_ceiling(lim, ceil_mb << 20);
    // The state vktl_pressure_limit gives RAM back in, and so the one vktl_evictable may take a GPU-written image in: the policy's own shrink mark, not a literal. With the
''',
'''    lim = vklr_ceiling(lim, ceil_mb << 20);
    // Android trim callbacks lower only the reclaimable-cache target. The working-set/floor guards below still win.
    if (android_trim >= 40) {
        uint64_t pressured = lim - lim / 4;
        uint64_t keep = in.ws_bytes > VKTL_FLOOR ? in.ws_bytes : VKTL_FLOOR;
        if (pressured < keep) pressured = keep;
        if (pressured < lim) lim = pressured;
    } else if (android_trim >= 20) {
        uint64_t pressured = lim - lim / 8;
        uint64_t keep = in.ws_bytes > VKTL_FLOOR ? in.ws_bytes : VKTL_FLOOR;
        if (pressured < keep) pressured = keep;
        if (pressured < lim) lim = pressured;
    }
    // The state vktl_pressure_limit gives RAM back in, and so the one vktl_evictable may take a GPU-written image in: the policy's own shrink mark, not a literal. With the
''')
replace_once(tex,
'''    g_psi_shrink = env <= 0 && cfg.psi == 1 && pressed && in.psi_some10 >= cfg.shrink;
''',
'''    g_psi_shrink = env <= 0 && cfg.psi == 1 &&
                   ((pressed && in.psi_some10 >= cfg.shrink) || android_trim >= 20);
''')
# Append before the Android translation unit's final #endif. This only publishes pressure;
# actual pruning stays on the render path, where vka_tex_prune_locked checks holds and vka_done fences.
s = read(tex)
fn = r"""
/* Android's callback thread only publishes pressure. The next render-thread prune performs
 * eviction and still checks last-use fences, holds, dirty writes, and the protected working set. */
void vka_tex_android_trim(int level) {
    if (level < 0) level = 0;
    atomic_store_explicit(&g_android_trim_level, level, memory_order_release);
}
"""
if "void vka_tex_android_trim(int level)" not in s:
    if not s.endswith("#endif\n"):
        raise SystemExit("vka_tex.c: expected final #endif for Android-only implementation")
    tex.write_text(s[:-len("#endif\n")] + fn + "\n#endif\n", encoding="utf-8")

# The Vulkan allocation dispatcher is installed by apply-runtime-memory-governor.py.
# Do not rewrite it here: this branch has a newer single-dispatch implementation than
# the legacy heap-budget patch below. Android trim telemetry is consumed by the
# fence-aware texture-cache pruner above; the runtime allocator continues to use
# its verified /proc RSS + MemAvailable sampling until a unified guest allocator
# ledger is wired across CPU and GPU allocation sites.
print("Android ActivityManager/PSS/trim bridge integrated; Vulkan dispatch retained from the current A810 governor.")
