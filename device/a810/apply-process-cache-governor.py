#!/usr/bin/env python3
"""Apply the reviewed A810 process-aware Vulkan texture-cache governor to pinned upstream."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT / "upstream"
LIMIT = UP / "dm/gfx/vk_android/vka_texlimit.h"
TEX = UP / "dm/gfx/vk_android/vka_tex.c"

def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count == 0 and new in text:
        return
    if count != 1:
        raise SystemExit(f"{path}: expected one patch anchor, found {count}: {old[:100]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

if not (UP / ".git").exists():
    raise SystemExit("upstream submodule is not initialized")

replace_once(
    LIMIT,
    "    uint64_t img_bytes;                // the cache's own image bytes now (part of mem_total - mem_avail and of heap_usage)\n",
    "    uint64_t img_bytes;                // the cache's own image bytes now (part of mem_total - mem_avail and of heap_usage)\n"
    "    uint64_t process_rss, process_cap; // /proc/self/status VmRSS and the process-aware cache ceiling (0 = unknown/disabled)\n"
)
replace_once(
    LIMIT,
    "    if (lim == UINT64_MAX || lim < VKTL_FLOOR) lim = VKTL_FLOOR;\n",
    "    /* Keep texture-cache growth inside the remaining process working-set headroom.\n"
    "     * This is deliberately a cache-growth governor, not a hard process allocator cap:\n"
    "     * guest heaps, code, stacks and non-cache allocations remain independently owned. */\n"
    "    if (in->process_rss && in->process_cap) {\n"
    "        uint64_t growth = in->process_rss < in->process_cap ? in->process_cap - in->process_rss : 0;\n"
    "        uint64_t process_lim = in->img_bytes > UINT64_MAX - growth ? UINT64_MAX : in->img_bytes + growth;\n"
    "        if (process_lim < lim) lim = process_lim;\n"
    "    }\n"
    "    if (lim == UINT64_MAX || lim < VKTL_FLOOR) lim = VKTL_FLOOR;\n"
)
replace_once(
    TEX,
    "static uint64_t meminfo_kb(const char *buf, const char *key) { const char *p = strstr(buf, key); return p ? strtoull(p + strlen(key), NULL, 10) : 0; }\n",
    "static uint64_t meminfo_kb(const char *buf, const char *key) { const char *p = strstr(buf, key); return p ? strtoull(p + strlen(key), NULL, 10) : 0; }\n"
    "/* VmRSS is a process-wide signal. It is sampled only on the existing cache-limit cadence;\n"
    " * it is not treated as Vulkan heap usage, which remains independently budgeted below. */\n"
    "static uint64_t process_rss_bytes(void) {\n"
    "    int fd = open(\"/proc/self/status\", O_RDONLY | O_CLOEXEC);\n"
    "    if (fd < 0) return 0;\n"
    "    char b[4096]; ssize_t n = read(fd, b, sizeof b - 1); close(fd);\n"
    "    if (n <= 0) return 0;\n"
    "    b[n] = 0;\n"
    "    const char *p = strstr(b, \"VmRSS:\");\n"
    "    if (!p || (p != b && p[-1] != '\\n')) return 0;\n"
    "    p += sizeof(\"VmRSS:\") - 1;\n"
    "    while (*p == ' ' || *p == '\\t') p++;\n"
    "    char *end = NULL; unsigned long long kb = strtoull(p, &end, 10);\n"
    "    return end == p || kb > UINT64_MAX / 1024 ? 0 : (uint64_t)kb * 1024;\n"
    "}\n"
    "static uint64_t process_cache_cap_bytes(void) {\n"
    "    int mb = VKA_ENV(\"DM_VK_PROCESS_CACHE_CAP_MB\", 4096);\n"
    "    return mb > 0 ? (uint64_t)mb << 20 : 0;\n"
    "}\n"
)
replace_once(
    TEX,
    "    vktl_in in = {.img_bytes = g_img_bytes + vka_imem_zbytes(), .ws_bytes = g_img_ws};\n",
    "    vktl_in in = {.img_bytes = g_img_bytes + vka_imem_zbytes(), .ws_bytes = g_img_ws,\n"
    "                  .process_rss = process_rss_bytes(), .process_cap = process_cache_cap_bytes()};\n"
)
replace_once(
    TEX,
    "    vktl_in in = {.img_bytes = imgs, .psi_some10 = -1};\n",
    "    vktl_in in = {.img_bytes = imgs, .psi_some10 = -1,\n"
    "                  .process_rss = process_rss_bytes(), .process_cap = process_cache_cap_bytes()};\n"
)
def ensure_env_switch_row():
    table = UP / "docs/env_switches.tsv"
    row = "DM_VK_PROCESS_CACHE_CAP_MB\\tdiagnostic\\t=<MiB> soft texture-cache retention ceiling based on process VmRSS; default 4096, 0 disables; not a hard total-process cap"
    lines = table.read_text(encoding="utf-8").splitlines()
    found = [line for line in lines if line and not line.startswith("#") and line.split("\\t", 1)[0] == "DM_VK_PROCESS_CACHE_CAP_MB"]
    if found:
        if found != [row]:
            raise SystemExit(f"conflicting DM_VK_PROCESS_CACHE_CAP_MB documentation row: {found}")
        return
    table.write_text("\\n".join(lines + [row]) + "\\n", encoding="utf-8")

ensure_env_switch_row()
print("A810 process-aware texture-cache governor integrated into pinned Vulkan replay.")
