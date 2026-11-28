#!/usr/bin/env python3
"""Apply narrowly scoped A810 profile overrides to the pinned Peanuts Native checkout.

Fail closed if the pinned upstream profile changes, rather than silently building
an APK without the intended profile entry.
"""
from pathlib import Path

PROFILE = Path("upstream/dm/games/0100DCA0064A6000/game.tsv")
ANCHOR = "recommend\tdriver.id=18\toption.DM_LM3_FIXED_RES=on"
OVERRIDE = "recommend\tdriver.id=8\toption.DM_LM3_FIXED_RES=on"

if not PROFILE.is_file():
    raise SystemExit(f"Upstream profile not found: {PROFILE}")

text = PROFILE.read_text(encoding="utf-8")
if ANCHOR not in text:
    raise SystemExit(f"Expected upstream anchor not found in {PROFILE}; refusing to patch")
if OVERRIDE not in text:
    text = text.replace(ANCHOR, ANCHOR + "\n" + OVERRIDE, 1)
    PROFILE.write_text(text, encoding="utf-8")

check = PROFILE.read_text(encoding="utf-8")
if check.count(OVERRIDE) != 1:
    raise SystemExit("A810 Luigi's Mansion 3 override verification failed")
print(f"Applied and verified: {OVERRIDE} in {PROFILE}")
