#!/usr/bin/env python3
"""Complete the Android-to-JNI memory bridge without calling an unloaded game library."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT / "upstream"

def replace_once(path: Path, old: str, new: str) -> None:
    if not path.is_file():
        raise SystemExit(f"required upstream source missing: {path}")
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count == 0 and new in source:
        return
    if count != 1:
        raise SystemExit(
            f"{path}: expected exactly one Java/JNI bridge anchor, found {count}: {old[:100]!r}"
        )
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

if not (UP / ".git").exists():
    raise SystemExit("upstream submodule is not initialized")

native = UP / "android/app/src/main/java/dev/nxnative/android/Native.java"
native_source = native.read_text(encoding="utf-8")
if "NxApp.publishMemorySample();" not in native_source:
    replace_once(
        native,
        "        loaded = titleId;\n",
        "        loaded = titleId;\n"
        "        NxApp.publishMemorySample(); // publish after nxhost/nxlaunch are loaded\n",
    )
native_source = native.read_text(encoding="utf-8")
if "memorySample(long available" not in native_source:
    replace_once(
        native,
        "    static native int warmStatus();\n",
        """    /** Android memory telemetry; ignored in launcher processes without a loaded game host. */
    static void memorySample(long available, long total, long threshold, long pss, int trim) {
        if (loaded == null) return;
        nativeMemorySample(available, total, threshold, pss, trim);
    }
    private static native void nativeMemorySample(long available, long total,
                                                   long threshold, long pss, int trim);

    static native int warmStatus();
""",
    )

jni = UP / "dm/peanuts/peanuts_jni.c"
source = jni.read_text(encoding="utf-8")
if "Java_dev_nxnative_android_Native_nativeMemorySample" not in source:
    raise SystemExit("JNI memorySample export is missing or has an unexpected name")
if "Java_dev_nxnative_android_Native_memorySample" in source:
    raise SystemExit("unexpected JNI export name would not match Native.nativeMemorySample")
nxapp = (UP / "android/app/src/main/java/dev/nxnative/android/NxApp.java").read_text(encoding="utf-8")
if "Native.memorySample(mi.availMem" not in nxapp:
    raise SystemExit("NxApp does not publish the expected memory telemetry call")
if ("private volatile int lastTrimLevel;" not in nxapp or
        "lastTrimLevel = level;" not in nxapp or "process.trimMemoryLevel" in nxapp):
    raise SystemExit("NxApp must retain the valid ComponentCallbacks2 trim level")

print("Android memory bridge verified: launcher-safe wrapper, post-load first sample, valid Android trim field, and matching JNI symbol.")
