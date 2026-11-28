#!/usr/bin/env python3
"""Apply and verify conservative A810 / 8 GiB Android profile overrides.

The guest Switch memory layout remains the title's upstream 4 GiB layout.
These keys tune Android Vulkan host memory behaviour only.
"""
from pathlib import Path

PROFILE = Path("upstream/dm/games/0100DCA0064A6000/game.tsv")
ANCHOR = "recommend\tdriver.id=18\toption.DM_LM3_FIXED_RES=on"
OVERRIDES = (
    "low_ram_place_part_mb\t256",
    "low_ram_img_cache_max_mb\t1024",
    "recommend\tdriver.id=8\toption.DM_LM3_FIXED_RES=on",
)

if not PROFILE.is_file():
    raise SystemExit(f"Upstream profile not found: {PROFILE}")

text = PROFILE.read_text(encoding="utf-8")
if ANCHOR not in text:
    raise SystemExit(f"Expected upstream anchor not found in {PROFILE}; refusing to patch")

for override in OVERRIDES:
    key = override.split("\t", 1)[0]
    if key == "recommend":
        if override not in text:
            text = text.replace(ANCHOR, ANCHOR + "\n" + override, 1)
            PROFILE.write_text(text, encoding="utf-8")
        continue
    existing = [line for line in text.splitlines() if line.split("\t", 1)[0] == key]
    if existing and existing != [override]:
        raise SystemExit(f"Conflicting upstream value for {key}: {existing}")
    if not existing:
        text = text.replace(ANCHOR, ANCHOR + "\n" + override, 1)
        PROFILE.write_text(text, encoding="utf-8")

check = PROFILE.read_text(encoding="utf-8")
for override in OVERRIDES:
    if check.splitlines().count(override) != 1:
        raise SystemExit(f"A810 profile override verification failed: {override}")
print("Applied and verified conservative A810 / 8 GiB profile overrides:")
for override in OVERRIDES:
    print(override)
