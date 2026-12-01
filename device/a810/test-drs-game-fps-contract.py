#!/usr/bin/env python3
"""Guard the DRS contract: use the live game-owned FPS target, never a global cap."""
from pathlib import Path

source = Path("device/a810/apply-live-runtime-governors.py").read_text(encoding="utf-8")

required = (
    "int nvn_game_fps(void);",
    "int game_fps = nvn_game_fps();",
    "game_fps > 0 && game_fps <= 60",
    ".target_ms = 1000.0f / (float)game_fps",
    'int drs_on = on && !strcmp(on, "1");',
    "pn_drs_init(&g_a810_drs, drs_on)",
    "Off (game-native resolution)",
)
for token in required:
    if token not in source:
        raise SystemExit(f"DRS game-FPS contract missing: {token}")

for forbidden in (".target_ms = 1000.0f / 30.0f", ".target_ms = 1000.0f / 60.0f", '!(on && !strcmp(on, "0"))'):
    if forbidden in source:
        raise SystemExit(f"DRS must not hard-code a global FPS target: {forbidden}")

print("A810 DRS is opt-in, preserves native resolution by default, and follows the game's live effective FPS target.")
