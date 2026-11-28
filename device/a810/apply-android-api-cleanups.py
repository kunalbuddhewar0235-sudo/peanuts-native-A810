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


# The remaining flagged APIs are intentional compatibility contracts, not obsolete
# implementation choices: Drawable still requires getOpacity overrides; shared
# preferences deliberately use MODE_MULTI_PROCESS for the game's :game/:pack
# processes; dynamic Intent extras need Bundle.get; Canvas matrix coordinates
# feed the HUD's host overlay; and Android's trim level/back/haptic compatibility
# callbacks must retain their existing semantics. Mark only those call sites.
intentional = [
    ("android/app/src/main/java/dev/peanuts/CompanionPage.java", "    private void pollHaptic() {", "    @SuppressWarnings(\"deprecation\") // preserve FLAG_IGNORE_GLOBAL_SETTING when the game's haptic policy explicitly overrides the system toggle\n    private void pollHaptic() {"),
    ("android/app/src/main/java/dev/peanuts/ui/BottomPanel.java", "        @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }", "        @SuppressWarnings(\"deprecation\") // required Drawable contract\n        @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }"),
    ("android/app/src/main/java/dev/peanuts/ui/Strip.java", "        @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }", "        @SuppressWarnings(\"deprecation\") // required Drawable contract\n        @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }"),
    ("android/app/src/main/java/dev/peanuts/ui/SettingsPage.java", "        @Override public int getOpacity() { return android.graphics.PixelFormat.TRANSPARENT; }", "        @SuppressWarnings(\"deprecation\") // required Drawable contract\n        @Override public int getOpacity() { return android.graphics.PixelFormat.TRANSPARENT; }"),
    ("android/app/src/main/java/dev/peanuts/ui/FocusFrame.java", "    @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }", "    @SuppressWarnings(\"deprecation\") // required Drawable contract\n    @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }"),
    ("android/app/src/main/java/dev/peanuts/ui/SettingsPage.java", "    private static void openSearch(Activity a) {", "    @SuppressWarnings(\"deprecation\") // retain resize behavior for the settings search sheet on API 31-34\n    private static void openSearch(Activity a) {"),
    ("android/app/src/main/java/dev/peanuts/ui/DriverActivity.java", "    @Override public void onBackPressed() {", "    @SuppressWarnings(\"deprecation\") // preserve legacy Back routing and controller-B handling\n    @Override public void onBackPressed() {"),
    ("android/app/src/main/java/dev/peanuts/settings/CompanionSection.java", "    private static SharedPreferences prefs(Context c) { return c.getSharedPreferences(PREFS, Context.MODE_MULTI_PROCESS); }", "    @SuppressWarnings(\"deprecation\") // intentional cross-process preference refresh for :game\n    private static SharedPreferences prefs(Context c) { return c.getSharedPreferences(PREFS, Context.MODE_MULTI_PROCESS); }"),
    ("android/app/src/main/java/dev/peanuts/pack/PackUpgrade.java", "    private static SharedPreferences prefs(Context c) { return c.getSharedPreferences(PREFS, Context.MODE_MULTI_PROCESS); }", "    @SuppressWarnings(\"deprecation\") // intentional cross-process preference refresh for :game\n    private static SharedPreferences prefs(Context c) { return c.getSharedPreferences(PREFS, Context.MODE_MULTI_PROCESS); }"),
    ("android/app/src/main/java/dev/peanuts/build/Upstream.java", "    static android.content.SharedPreferences prefs(Context c, String name) {", "    @SuppressWarnings(\"deprecation\") // preserve upstream's cross-process preference contract\n    static android.content.SharedPreferences prefs(Context c, String name) {"),
    ("android/app/src/main/java/dev/peanuts/ctl/Up.java", "    static SharedPreferences prefs(Context c, String name) { return c.getSharedPreferences(name, Context.MODE_MULTI_PROCESS); }", "    @SuppressWarnings(\"deprecation\") // preserve settings visibility across app processes\n    static SharedPreferences prefs(Context c, String name) { return c.getSharedPreferences(name, Context.MODE_MULTI_PROCESS); }"),
    ("android/app/src/main/java/dev/peanuts/overlay/HistogramSpan.java", "    private static void report(Canvas canvas, float l, float t, float r, float b, int bars, boolean plain) {", "    @SuppressWarnings(\"deprecation\") // Canvas matrix is needed to report transformed HUD bounds to the native host\n    private static void report(Canvas canvas, float l, float t, float r, float b, int bars, boolean plain) {"),
    ("android/app/src/main/java/dev/peanuts/ctl/Command.java", "    private Map<String, String> extras() {", "    @SuppressWarnings(\"deprecation\") // dynamic adb extras may have arbitrary primitive types\n    private Map<String, String> extras() {"),
    ("android/app/src/ondevice/java/dev/nxnative/android/PackService.java", "    @Override public void onTrimMemory(int level) {", "    @SuppressWarnings(\"deprecation\") // retain Android's RUNNING_LOW threshold for active pack-worker diagnostics\n    @Override public void onTrimMemory(int level) {"),
]
for args in intentional:
    replace_once(*args)

print(f"Applied {len(window_calls)} WindowCompat migrations, modern immersive handling, nonlinear SP scaling, and API-31 vibrator lookup.")
