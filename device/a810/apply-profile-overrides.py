#!/usr/bin/env python3
"""Apply narrowly scoped A810 profile overrides to the pinned Peanuts Native checkout.

Fail closed if the pinned upstream profile changes, rather than silently building
an APK without the intended profile entries.
"""
from pathlib import Path

PROFILE = Path("upstream/dm/games/0100DCA0064A6000/game.tsv")
ANCHOR = "recommend\tdriver.id=18\toption.DM_LM3_FIXED_RES=on"
OVERRIDES = (
    "low_ram_img_cache_max_mb\t1536",
    "recommend\tdriver.id=8\toption.DM_LM3_FIXED_RES=on",
)

if not PROFILE.is_file():
    raise SystemExit(f"Upstream profile not found: {PROFILE}")

text = PROFILE.read_text(encoding="utf-8")
if ANCHOR not in text:
    raise SystemExit(f"Expected upstream anchor not found in {PROFILE}; refusing to patch")

for override in OVERRIDES:
    if override not in text:
        text = text.replace(ANCHOR, ANCHOR + "\n" + override, 1)
        PROFILE.write_text(text, encoding="utf-8")

check = PROFILE.read_text(encoding="utf-8")
for override in OVERRIDES:
    if check.count(override) != 1:
        raise SystemExit(f"A810 profile override verification failed: {override}")
print("Applied and verified A810 profile overrides:")
for override in OVERRIDES:
    print(override)
