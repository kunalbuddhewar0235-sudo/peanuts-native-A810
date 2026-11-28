#!/usr/bin/env python3
"""Apply a Switch-inspired dark console skin to the pinned Android app."""
from pathlib import Path
import re

root = Path("upstream/android/app/src/main")
colors = root / "res/values/colors.xml"
activity = root / "java/dev/nxnative/android/MainActivity.java"
for p in (colors, activity):
    if not p.is_file():
        raise SystemExit(f"Expected Android source missing: {p}")

palette = {
    "bn_bg": "#FF101820", "bn_card": "#FF1B2733", "bn_card_stroke": "#FF344454",
    "bn_tint": "#FF263746", "bn_banana": "#FFE60012", "bn_banana_deep": "#FFB9000E",
    "bn_on_banana": "#FFFFFFFF", "bn_text": "#FFF4F7FA", "bn_text_2": "#FFB4C0CC",
    "bn_accent": "#FF38BDF8", "bn_leaf": "#FF18232D", "bn_on_leaf": "#FFFFFFFF",
    "bn_danger": "#FFFF6B6B", "bn_danger_tint": "#FF49252A", "bn_warn_tint": "#FF493A20",
}

s = colors.read_text(encoding="utf-8")
for name, value in palette.items():
    s, n = re.subn(
        r'(<color name="' + re.escape(name) + r'">)[^<]*(</color>)',
        lambda m: m.group(1) + value + m.group(2), s, count=1
    )
    if n != 1:
        raise SystemExit("Missing color resource: " + name)
colors.write_text(s, encoding="utf-8")

s = activity.read_text(encoding="utf-8")
old = 'Ui.header(this, Ui.badge(this, 44), "Peanuts Native", Prefs.buildId(), trailing)'
new = 'Ui.header(this, Ui.badge(this, 44), "Switch Library", Prefs.buildId(), trailing)'
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("Launcher header anchor not found")

# The background view is instantiated by MainActivity, not declared inside
# BananaBackgroundView.java. Hide the whole view at its actual call site.
anchor = "        bananas = new BananaBackgroundView(this);"
hide = anchor + "\n        bananas.setAlpha(0f); // Clean console-style background."
if hide not in s:
    if s.count(anchor) != 1:
        raise SystemExit(f"Expected one launcher background construction, found {s.count(anchor)}")
    s = s.replace(anchor, hide, 1)
activity.write_text(s, encoding="utf-8")

for name, value in palette.items():
    if f'<color name="{name}">{value}</color>' not in colors.read_text(encoding="utf-8"):
        raise SystemExit("Palette check failed: " + name)
if '"Switch Library"' not in activity.read_text(encoding="utf-8"):
    raise SystemExit("Header check failed")
if 'bananas.setAlpha(0f)' not in activity.read_text(encoding="utf-8"):
    raise SystemExit("Background view alpha check failed")
print("Switch-inspired dark console skin applied and verified.")
