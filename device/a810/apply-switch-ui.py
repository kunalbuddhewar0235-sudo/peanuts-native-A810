#!/usr/bin/env python3
"""Apply a Switch-inspired dark console skin to the pinned Android app."""
from pathlib import Path
import re
root = Path("upstream/android/app/src/main")
colors, activity, background = root/"res/values/colors.xml", root/"java/dev/nxnative/android/MainActivity.java", root/"java/dev/nxnative/android/BananaBackgroundView.java"
for p in (colors, activity, background):
    if not p.is_file(): raise SystemExit(f"Expected Android source missing: {p}")
palette = {
"bn_bg":"#FF101820","bn_card":"#FF1B2733","bn_card_stroke":"#FF344454","bn_tint":"#FF263746",
"bn_banana":"#FFE60012","bn_banana_deep":"#FFB9000E","bn_on_banana":"#FFFFFFFF","bn_text":"#FFF4F7FA",
"bn_text_2":"#FFB4C0CC","bn_accent":"#FF38BDF8","bn_leaf":"#FF18232D","bn_on_leaf":"#FFFFFFFF",
"bn_danger":"#FFFF6B6B","bn_danger_tint":"#FF49252A","bn_warn_tint":"#FF493A20"}
s=colors.read_text(encoding="utf-8")
for name,value in palette.items():
    s,n=re.subn(r'(<color name="'+re.escape(name)+r'">)[^<]*(</color>)',lambda m:m.group(1)+value+m.group(2),s,count=1)
    if n!=1: raise SystemExit("Missing color resource: "+name)
colors.write_text(s,encoding="utf-8")
s=activity.read_text(encoding="utf-8")
old='Ui.header(this, Ui.badge(this, 44), "Peanuts Native", Prefs.buildId(), trailing)'
new='Ui.header(this, Ui.badge(this, 44), "Switch Library", Prefs.buildId(), trailing)'
if old in s: s=s.replace(old,new,1)
elif new not in s: raise SystemExit("Launcher header anchor not found")
activity.write_text(s,encoding="utf-8")
s=background.read_text(encoding="utf-8")
old='bananas = new BananaBackgroundView(this);'
new=old+'\n        bananas.setAlpha(0f); // Clean console-style background.'
if new not in s:
    if old not in s: raise SystemExit("Background anchor not found")
    s=s.replace(old,new,1)
background.write_text(s,encoding="utf-8")
for name,value in palette.items():
    if f'<color name="{name}">{value}</color>' not in colors.read_text(encoding="utf-8"): raise SystemExit("Palette check failed: "+name)
if '"Switch Library"' not in activity.read_text(encoding="utf-8"): raise SystemExit("Header check failed")
if 'bananas.setAlpha(0f)' not in background.read_text(encoding="utf-8"): raise SystemExit("Background check failed")
print("Switch-inspired dark console skin applied and verified.")
