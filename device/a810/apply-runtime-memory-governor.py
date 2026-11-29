#!/usr/bin/env python3
"""Install the A810 process/Vulkan allocation governor into pinned Android Vulkan replay."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT / "upstream"
DEV = UP / "dm/gfx/vk_android/vka_dev.c"
DST = UP / "dm/gfx/vk_android/a810_runtime_vk_memory.h"
SRC = Path(__file__).with_name("runtime-vk-memory.h")
POLICY = Path(__file__).with_name("runtime-memory-policy.h")

def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count == 0 and new in text:
        return
    if count != 1:
        raise SystemExit(f"{path}: expected exactly one patch anchor, found {count}: {old[:100]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

if not (UP / ".git").exists():
    raise SystemExit("upstream submodule is not initialized")
if not SRC.is_file() or not POLICY.is_file():
    raise SystemExit("A810 runtime memory governor source files are missing")

# Keep the pure policy header beside the runtime hook for a reproducible build.
policy_dst = UP / "dm/gfx/vk_android/a810_runtime_memory_policy.h"
for source, target in ((POLICY, policy_dst), (SRC, DST)):
    content = source.read_text(encoding="utf-8")
    if target.exists():
        if target.read_text(encoding="utf-8") != content:
            raise SystemExit(f"{target}: refusing to overwrite a different upstream file")
    else:
        target.write_text(content, encoding="utf-8")

replace_once(
    DEV,
    '#include "vka_auto.h"\n',
    '#include "vka_auto.h"\n#include "a810_runtime_vk_memory.h"\n'
)
replace_once(
    DEV,
    '#undef D\n    if (!fm5.maintenance5)',
    '#undef D\n    a810_vk_mem_install(&vk);\n    if (!fm5.maintenance5)'
)
print("A810 runtime governor hooked into vkAllocateMemory/vkFreeMemory dispatch.")
