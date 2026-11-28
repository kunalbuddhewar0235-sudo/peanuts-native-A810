#!/usr/bin/env python3
"""Apply conservative A810 low-RAM defaults to every original-Switch game profile.

These are the pinned upstream Vulkan/guest-SDK policy keys. The app-pool value
reduces the memory total reported to the game's SDK (and can reduce SDK caches);
it does NOT cap Android process RSS or the game's SetHeapSize/map limit.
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
        if not existing:
            lines.append(default)
            changed.append((profile, default))

    app_rows = [line for line in lines if line.split("\t", 1)[0] == "app_pool"]
    if len(app_rows) != 1:
        raise SystemExit(f"{profile}: expected exactly one app_pool row, got {app_rows}")
    app_pool_mib = int(app_rows[0].split("\t", 1)[1], 0) // (1024 * 1024)
    app_limit = min(2560, app_pool_mib - 1)
    if app_limit < 1024:
        raise SystemExit(f"{profile}: app_pool {app_pool_mib} MiB is too small for A810 low-RAM reporting")
    existing_app = [line for line in lines if line.split("\t", 1)[0] == "low_ram_app_pool_mb"]
    if len(existing_app) > 1:
        raise SystemExit(f"{profile}: duplicate low_ram_app_pool_mb rows: {existing_app}")
    if not existing_app:
        row = f"low_ram_app_pool_mb\t{app_limit}"
        lines.append(row)
        changed.append((profile, row))
    else:
        current = int(existing_app[0].split("\t", 1)[1])
        if not 1024 <= current < app_pool_mib:
            raise SystemExit(f"{profile}: low_ram_app_pool_mb={current} must be >=1024 and below app_pool={app_pool_mib}")

    if profile.parent.name == LM3_ID:
        if LM3_ANCHOR not in lines:
            raise SystemExit(f"Expected upstream Luigi's Mansion 3 anchor not found: {profile}")
        if LM3_RECOMMENDATION not in lines:
            lines.append(LM3_RECOMMENDATION)
            changed.append((profile, LM3_RECOMMENDATION))
    profile.write_text("\n".join(lines) + "\n", encoding="utf-8")

for profile in profiles:
    lines = profile.read_text(encoding="utf-8").splitlines()
    for default in DEFAULTS:
        key = default.split("\t", 1)[0]
        rows = [line for line in lines if line.split("\t", 1)[0] == key]
        if len(rows) != 1:
            raise SystemExit(f"{profile}: expected exactly one {key} row, got {rows}")
    app_pool_rows = [line for line in lines if line.split("\t", 1)[0] == "app_pool"]
    app_rows = [line for line in lines if line.split("\t", 1)[0] == "low_ram_app_pool_mb"]
    if len(app_pool_rows) != 1 or len(app_rows) != 1:
        raise SystemExit(f"{profile}: app_pool policy missing or duplicated")
    app_pool_mib = int(app_pool_rows[0].split("\t", 1)[1], 0) // (1024 * 1024)
    app_limit = int(app_rows[0].split("\t", 1)[1])
    if not 1024 <= app_limit < app_pool_mib:
        raise SystemExit(f"{profile}: low_ram_app_pool_mb={app_limit} must be >=1024 and below app_pool={app_pool_mib}")

if not any(p.parent.name == LM3_ID for p in profiles):
    raise SystemExit(f"Luigi's Mansion 3 profile {LM3_ID} missing")
lm3 = (GAMES / LM3_ID / "game.tsv").read_text(encoding="utf-8").splitlines()
if lm3.count(LM3_RECOMMENDATION) != 1:
    raise SystemExit("Luigi's Mansion 3 Adreno recommendation verification failed")

print(f"Applied A810 low-RAM defaults to {len(profiles)} original-Switch game profiles.")
print(f"Added {len(changed)} rows; existing title-specific values were preserved.")
print("Defaults: place-part=256 MiB, image-cache ceiling=1024 MiB, reported app pool=min(2560 MiB, app_pool-1 MiB).")
