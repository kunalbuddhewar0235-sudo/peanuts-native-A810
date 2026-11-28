#!/usr/bin/env python3
"""Apply conservative A810 low-RAM defaults to every original-Switch game profile.

Existing per-title values are preserved. Luigi's Mansion 3 keeps its separately
reviewed Adreno fixed-resolution recommendation. These are Android Vulkan host
memory policy defaults, not changes to each game's Switch guest memory layout.
"""
from pathlib import Path

GAMES = Path("upstream/dm/games")
DEFAULTS = (
    "low_ram_place_part_mb\t256",
    "low_ram_img_cache_max_mb\t1024",
)
LM3_ID = "0100DCA0064A6000"
LM3_ANCHOR = "recommend\tdriver.id=18\toption.DM_LM3_FIXED_RES=on"
LM3_RECOMMENDATION = "recommend\tdriver.id=8\toption.DM_LM3_FIXED_RES=on"

if not GAMES.is_dir():
    raise SystemExit(f"Upstream game profiles not found: {GAMES}")

profiles = sorted(GAMES.glob("*/game.tsv"))
if not profiles:
    raise SystemExit(f"No upstream game profiles found under {GAMES}")

changed = []
for profile in profiles:
    lines = profile.read_text(encoding="utf-8").splitlines()
    for default in DEFAULTS:
        key = default.split("\t", 1)[0]
        existing = [line for line in lines if line.split("\t", 1)[0] == key]
        if len(existing) > 1:
            raise SystemExit(f"{profile}: duplicate {key} rows: {existing}")
        # Preserve explicit per-title tuning; supply the A810 default only if absent.
        if not existing:
            lines.append(default)
            changed.append((profile, default))
    if profile.parent.name == LM3_ID:
        if LM3_ANCHOR not in lines:
            raise SystemExit(f"Expected upstream Luigi's Mansion 3 anchor not found: {profile}")
        if LM3_RECOMMENDATION not in lines:
            lines.append(LM3_RECOMMENDATION)
            changed.append((profile, LM3_RECOMMENDATION))
    profile.write_text("\n".join(lines) + "\n", encoding="utf-8")

# Verify every discovered first-generation Switch profile has one effective row
# for each A810 default, without overwriting title-specific values.
for profile in profiles:
    lines = profile.read_text(encoding="utf-8").splitlines()
    for default in DEFAULTS:
        key = default.split("\t", 1)[0]
        rows = [line for line in lines if line.split("\t", 1)[0] == key]
        if len(rows) != 1:
            raise SystemExit(f"{profile}: expected exactly one {key} row, got {rows}")
if not any(p.parent.name == LM3_ID for p in profiles):
    raise SystemExit(f"Luigi's Mansion 3 profile {LM3_ID} missing")
lm3 = (GAMES / LM3_ID / "game.tsv").read_text(encoding="utf-8").splitlines()
if lm3.count(LM3_RECOMMENDATION) != 1:
    raise SystemExit("Luigi's Mansion 3 Adreno recommendation verification failed")

print(f"Applied A810 low-RAM defaults to {len(profiles)} original-Switch game profiles.")
print(f"Added {len(changed)} rows; existing title-specific values were preserved.")
print("Defaults: low_ram_place_part_mb=256, low_ram_img_cache_max_mb=1024")
