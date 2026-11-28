#!/usr/bin/env python3
"""Apply narrowly scoped A810 profile overrides to the pinned Peanuts Native checkout.

This is intentionally fail-closed: if the upstream profile shape changes, the build
stops instead of silently producing an APK without the intended override.
"""
from pathlib import Path

PROFILE = Path("upstream/peanuts/dm/games/0100DCA0064A6000/game.tsv")
ANCHOR = "recommend\tdriver.id=18\toption.DM_LM3_FIXED_RES=on"
OVERRIDE = "recommend\tdriver.id=8\toption.DM_LM3_FIXED_RES=on"

text = PROFILE.read_text(encoding="utf-8")
if ANCHOR not in text:
    raise SystemExit(f"Expected upstream anchor not found in {PROFILE}; refusing to patch")
if OVERRIDE not in text:
    text = text.replace(ANCHOR, ANCHOR + "\n" + OVERRIDE, 1)
PROFILE.write_text(text, encoding="utf-8")

check = PROFILE.read_text(encoding="utf-8")
if check.count(OVERRIDE) != 1:
    raise SystemExit("A810 Luigi's Mansion 3 override verification failed")
print(f"Applied and verified: {OVERRIDE}")
