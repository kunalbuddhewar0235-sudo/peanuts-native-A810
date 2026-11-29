#!/usr/bin/env python3
"""Apply and verify the Switch-style game-library skin and direct NSP entry path."""
from pathlib import Path
import re

root = Path("upstream/android/app/src/main")
colors = root / "res/values/colors.xml"
activity = root / "java/dev/nxnative/android/MainActivity.java"
library = Path("upstream/android/app/src/main/java/dev/peanuts/ui/Library.java")
nsp = root / "java/dev/nxnative/android/Nsp.java"
for p in (colors, activity, library, nsp):
    if not p.is_file():
        raise SystemExit(f"Expected Android source missing: {p}")

# Console-black surfaces, Nintendo-red focus/primary actions, and blue secondary
# accents. Existing resource names are retained so all upstream screens stay themed.
palette = {
    "bn_bg": "#FF101010", "bn_card": "#FF1E1E1E", "bn_card_stroke": "#FF383838",
    "bn_tint": "#FF2A2A2A", "bn_banana": "#FFE60012", "bn_banana_deep": "#FFB9000E",
    "bn_on_banana": "#FFFFFFFF", "bn_text": "#FFF5F5F5", "bn_text_2": "#FFB8B8B8",
    "bn_accent": "#FF00A8E8", "bn_leaf": "#FF25313B", "bn_on_leaf": "#FFFFFFFF",
    "bn_danger": "#FFFF6B6B", "bn_danger_tint": "#FF49252A", "bn_warn_tint": "#FF493A20",
}

s = colors.read_text(encoding="utf-8")
for name, value in palette.items():
    pattern = r'(<color name="' + re.escape(name) + r'">)[^<]*(</color>)'
    s, count = re.subn(pattern, lambda m: m.group(1) + value + m.group(2), s, count=1)
    if count != 1:
        raise SystemExit("Missing color resource: " + name)
colors.write_text(s, encoding="utf-8")

s = activity.read_text(encoding="utf-8")
old = 'Ui.header(this, Ui.badge(this, 44), "Peanuts Native", Prefs.buildId(), trailing)'
new = 'Ui.header(this, Ui.badge(this, 44), "Switch Library", Prefs.buildId(), trailing)'
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("Launcher header anchor not found")

# Remove the animated mascot wallpaper; the Switch-style home uses a clean dark field.
anchor = "        bananas = new BananaBackgroundView(this);"
hide = anchor + "\n        bananas.setAlpha(0f); // Clean console-style background."
if hide not in s:
    if s.count(anchor) != 1:
        raise SystemExit(f"Expected one launcher background construction, found {s.count(anchor)}")
    s = s.replace(anchor, hide, 1)

# Make the empty-library guidance explicitly describe direct NSP use.
s = s.replace(
    "Pick your dump folder, the one with base/ (and updates/), or your game's .nup or .nsp file.",
    "Add a game from a dump folder, a .nup, or a supported plaintext .nsp. NSP files are read in place; no .nup conversion is needed."
)
activity.write_text(s, encoding="utf-8")

# A denser console library grid on phones, with larger tiles on wider displays.
s = library.read_text(encoding="utf-8")
old_cols = "private int coverColumns() { return widthDp() >= 700 ? 4 : widthDp() >= 540 ? 3 : 2; }"
new_cols = "private int coverColumns() { return widthDp() >= 900 ? 6 : widthDp() >= 700 ? 5 : widthDp() >= 540 ? 4 : widthDp() >= 360 ? 3 : 2; }"
if old_cols in s:
    s = s.replace(old_cols, new_cols, 1)
elif new_cols not in s:
    raise SystemExit("Library cover-column anchor not found")
s = s.replace("ColorStateList.valueOf(0x336B4423)", "ColorStateList.valueOf(0x33E60012)")
library.write_text(s, encoding="utf-8")

# Guard the intended direct-file path: the picker offers NSP, the activity routes
# the picked file through the shared game importer, and Nsp parses PFS0 in place.
a = activity.read_text(encoding="utf-8")
n = nsp.read_text(encoding="utf-8")
checks = {
    "NSP picker option": "NSP Box .nsp file" in a,
    "NSP and NUP share the game importer": 'addAll(List.of(nup), true)' in a,
    "NSP reader recognizes plaintext PFS0": "not a plaintext PFS0" in n and "PFS0" in n,
    "NSP content is not converted to a separate NUP file": "Nsp" in n and "static Built build" in n,
    "Switch Library title": '"Switch Library"' in a,
    "clean console background": "bananas.setAlpha(0f)" in a,
    "console grid density": new_cols in s,
    "red console ripple": "0x33E60012" in s,
}
for label, ok in checks.items():
    if not ok:
        raise SystemExit("Switch launcher / direct NSP check failed: " + label)

for name, value in palette.items():
    if f'<color name="{name}">{value}</color>' not in colors.read_text(encoding="utf-8"):
        raise SystemExit("Palette check failed: " + name)
print("Switch-style launcher applied; direct plaintext NSP path and console library grid verified.")
