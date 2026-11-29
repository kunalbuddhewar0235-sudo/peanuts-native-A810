#!/usr/bin/env python3
"""Keep the NSP host-reader test pointed at a game profile present in this pin."""
from pathlib import Path

test = Path("upstream/dm/tools/tests/test_nsp.py")
profile = Path("upstream/dm/games/0100000000010000/game.tsv")
if not test.is_file():
    raise SystemExit(f"Missing NSP regression suite: {test}")
if not profile.is_file():
    raise SystemExit(f"Expected compile-only profile is missing: {profile}")

s = test.read_text(encoding="utf-8")
old = "GAME=040074A01BF12000"
new = "GAME=0100000000010000"
if old in s:
    if s.count(old) != 1:
        raise SystemExit(f"Expected one stale profile ID, found {s.count(old)}")
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("NSP host test profile anchor not found; inspect upstream test before proceeding")
test.write_text(s, encoding="utf-8")
if new not in s:
    raise SystemExit("NSP test profile correction did not persist")
print("NSP host-reader test now compiles against an existing Switch 1 profile.")
