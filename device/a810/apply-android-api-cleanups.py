#!/usr/bin/env python3
"""Apply reviewed Android API deprecation cleanups to the pinned upstream tree.

Edits are exact and fail closed so an upstream change cannot silently alter a patch.
"""
from pathlib import Path

ROOT = Path("upstream")

def replace_once(relpath: str, old: str, new: str) -> None:
    p = ROOT / relpath
    if not p.is_file():
        raise SystemExit(f"Missing source: {p}")
    s = p.read_text(encoding="utf-8")
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"Expected one anchor in {p}, found {n}: {old!r}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")

# Window.setDecorFitsSystemWindows was deprecated in API 35. WindowCompat is
# the supported AndroidX compatibility entry point and preserves the behavior.
window_calls = [
    ("android/app/src/main/java/dev/peanuts/ingame/BottomScreen.java", "getWindow().setDecorFitsSystemWindows(false);", "androidx.core.view.WindowCompat.setDecorFitsSystemWindows(getWindow(), false);"),
    ("android/app/src/main/java/dev/peanuts/CompanionScreen.java", "w.setDecorFitsSystemWindows(false);", "androidx.core.view.WindowCompat.setDecorFitsSystemWindows(w, false);"),
    ("android/app/src/main/java/dev/peanuts/CompanionScreen.java", "p.setDecorFitsSystemWindows(false);", "androidx.core.view.WindowCompat.setDecorFitsSystemWindows(p, false);"),
    ("android/app/src/main/java/dev/peanuts/users/Bottom.java", "getWindow().setDecorFitsSystemWindows(false);", "androidx.core.view.WindowCompat.setDecorFitsSystemWindows(getWindow(), false);"),
    ("android/app/src/main/java/dev/peanuts/ui/GameScreen.java", "getWindow().setDecorFitsSystemWindows(false);", "androidx.core.view.WindowCompat.setDecorFitsSystemWindows(getWindow(), false);"),
    ("android/app/src/main/java/dev/peanuts/ui/PUi.java", "a.getWindow().setDecorFitsSystemWindows(false);", "androidx.core.view.WindowCompat.setDecorFitsSystemWindows(a.getWindow(), false);"),
    ("android/app/src/main/java/dev/nxnative/android/Ui.java", "a.getWindow().setDecorFitsSystemWindows(false);", "androidx.core.view.WindowCompat.setDecorFitsSystemWindows(a.getWindow(), false);"),
    ("android/app/src/main/java/dev/peanuts/ui/BottomPanel.java", "getWindow().setDecorFitsSystemWindows(false);", "androidx.core.view.WindowCompat.setDecorFitsSystemWindows(getWindow(), false);"),
    ("android/app/src/main/java/dev/nxnative/android/GameActivity.java", "getWindow().setDecorFitsSystemWindows(false);", "androidx.core.view.WindowCompat.setDecorFitsSystemWindows(getWindow(), false);"),
]
for args in window_calls:
    replace_once(*args)

# Android 15 edge-to-edge makes explicit bar colors obsolete here. The window
# already draws edge-to-edge and the colors are transparent.
replace_once("android/app/src/main/java/dev/peanuts/ingame/BottomScreen.java",
             "        getWindow().setNavigationBarColor(0);\n        getWindow().setStatusBarColor(0);\n", "")

# The old immersive flags are deprecated. API 31+ is the app's minimum, so use
# WindowInsetsController directly. Transient-by-swipe preserves the old intent.
replace_once("android/app/src/main/java/dev/peanuts/ui/ScreensOff.java",
             "            w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | WindowManager.LayoutParams.FLAG_FULLSCREEN);",
             "            w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);")
replace_once("android/app/src/main/java/dev/peanuts/ui/ScreensOff.java",
             "            w.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN\n                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LOW_PROFILE);",
             "            android.view.WindowInsetsController bars = w.getInsetsController();\n"
             "            if (bars != null) {\n"
             "                bars.setSystemBarsBehavior(android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);\n"
             "                bars.hide(android.view.WindowInsets.Type.systemBars());\n"
             "            }")

# scaledDensity is deprecated because font scaling is nonlinear. Resolve one SP
# through applyDimension, which honors the current font-scale configuration.
replace_once("android/app/src/main/java/dev/peanuts/ui/PanelPolish.java",
             "        float dp = root.getResources().getDisplayMetrics().density, sp = root.getResources().getDisplayMetrics().scaledDensity;",
             "        android.util.DisplayMetrics metrics = root.getResources().getDisplayMetrics();\n"
             "        float dp = metrics.density, sp = android.util.TypedValue.applyDimension(android.util.TypedValue.COMPLEX_UNIT_SP, 1f, metrics);")
replace_once("android/app/src/main/java/dev/nxnative/android/SidePanel.java",
             "        float sp = getResources().getDisplayMetrics().scaledDensity, fit = 16;",
             "        float sp = android.util.TypedValue.applyDimension(android.util.TypedValue.COMPLEX_UNIT_SP, 1f, getResources().getDisplayMetrics()), fit = 16;")
replace_once("android/app/src/main/java/dev/nxnative/android/ModsPanel.java",
             "        p.setTextSize(16 * bar.getResources().getDisplayMetrics().scaledDensity);",
             "        p.setTextSize(android.util.TypedValue.applyDimension(android.util.TypedValue.COMPLEX_UNIT_SP, 16f, bar.getResources().getDisplayMetrics()));")

# minSdk is 31: VibratorManager is available on every supported device. Drop
# the pre-S legacy service lookup rather than retaining a deprecated fallback.
replace_once("android/app/src/main/java/dev/peanuts/CompanionPage.java",
             "                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {\n"
             "                    VibratorManager m = (VibratorManager) getContext().getSystemService(Context.VIBRATOR_MANAGER_SERVICE);\n"
             "                    vibrator = m != null ? m.getDefaultVibrator() : null;\n"
             "                } else {\n"
             "                    vibrator = (Vibrator) getContext().getSystemService(Context.VIBRATOR_SERVICE);\n"
             "                }",
             "                VibratorManager m = getContext().getSystemService(VibratorManager.class);\n"
             "                vibrator = m != null ? m.getDefaultVibrator() : null;")

# WindowCompat is provided by AndroidX Core; the upstream app did not previously
# declare this dependency. Keep the version pinned for reproducible builds.
gradle = ROOT / "android/app/build.gradle"
gradle_text = gradle.read_text(encoding="utf-8")
if "androidx.core:core:" not in gradle_text:
    gradle.write_text(gradle_text.rstrip() + "\n\ndependencies {\n    implementation 'androidx.core:core:1.15.0'\n}\n", encoding="utf-8")

# Enable AndroidX explicitly for the AndroidX Core compatibility API.
# Gradle is invoked from android/app, whose root project is upstream/android.
wrong_props = ROOT / "gradle.properties"
if wrong_props.is_file() and wrong_props.read_text(encoding="utf-8").strip() == "android.useAndroidX=true":
    wrong_props.unlink()
props = ROOT / "android/app/gradle.properties"
props_text = props.read_text(encoding="utf-8") if props.exists() else ""
if "android.useAndroidX=false" in props_text:
    props_text = props_text.replace("android.useAndroidX=false", "android.useAndroidX=true", 1)
elif not any(line.strip() == "android.useAndroidX=true" for line in props_text.splitlines()):
    props_text = props_text.rstrip() + ("\n" if props_text.strip() else "") + "android.useAndroidX=true\n"
props.write_text(props_text, encoding="utf-8")

print(f"Applied {len(window_calls)} WindowCompat migrations, modern immersive handling, nonlinear SP scaling, and API-31 vibrator lookup.")
