#!/usr/bin/env python3
"""Summarise real NVN calls and called-but-unimplemented entry points.

Input TSV is emitted by the runtime with DM_NVN_TSV=<path> and
DM_NVN_COUNT=1 (or DM_NVN_TSV_CALLS=1). Log input is Android logcat /
the app's shared log. This tool never infers calls from the static export
table: only runtime-observed rows and explicit unimplemented warnings count.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

UNIMPL = re.compile(r"NVN unimplemented function called:\\s*(nvn[A-Za-z0-9_]+)")
FRAME = re.compile(r"^\\s*(\\d+)\\s+(nvn[A-Za-z0-9_]+)\\s+(\\d+)\\s*$")


def analyse(tsv_text: str = "", log_text: str = "") -> dict:
    totals: collections.Counter[str] = collections.Counter()
    frames: dict[str, set[int]] = collections.defaultdict(set)
    unimplemented: set[str] = set()

    for line in tsv_text.splitlines():
        if not line.strip() or line.lstrip().startswith("#") or line.lower().startswith("frame\\t"):
            continue
        match = FRAME.match(line)
        if not match:
            continue
        frame, name, count = match.groups()
        totals[name] += int(count)
        frames[name].add(int(frame))

    for match in UNIMPL.finditer(log_text):
        unimplemented.add(match.group(1))

    called = set(totals)
    observed_unimplemented = sorted(called & unimplemented)
    # Warnings may exist even when a TSV was not captured or was truncated.
    warning_only = sorted(unimplemented - called)
    rows = [
        {"name": name, "calls": totals[name], "frames": len(frames[name]),
         "unimplemented": name in unimplemented}
        for name in sorted(called, key=lambda n: (-totals[n], n))
    ]
    return {
        "runtime_function_count": len(called),
        "runtime_call_count": sum(totals.values()),
        "called_unimplemented_count": len(observed_unimplemented),
        "called_unimplemented": observed_unimplemented,
        "warning_only_unimplemented": warning_only,
        "functions": rows,
        "coverage_note": (
            "This is runtime-observed coverage for the captured session only. "
            "Absence from the report does not prove a function is unused by other titles or scenes."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tsv", type=Path, help="DM_NVN_TSV output")
    parser.add_argument("--log", type=Path, help="Android logcat / app log")
    parser.add_argument("--out", type=Path, help="write JSON report here")
    args = parser.parse_args()
    tsv = args.tsv.read_text(encoding="utf-8", errors="replace") if args.tsv else ""
    log = args.log.read_text(encoding="utf-8", errors="replace") if args.log else ""
    result = analyse(tsv, log)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\\n"
    if args.out:
        args.out.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
