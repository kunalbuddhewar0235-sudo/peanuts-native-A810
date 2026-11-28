#!/usr/bin/env python3
"""Apply audited, semantics-preserving compiler-warning cleanups to pinned upstream.

Every edit is exact and fail-closed. If upstream moves or changes an anchor,
the build stops instead of silently compiling an unpatched source tree.
"""
from pathlib import Path

ROOT = Path("upstream")

def replace_once(relpath: str, old: str, new: str) -> None:
    path = ROOT / relpath
    if not path.is_file():
        raise SystemExit(f"Upstream source missing: {path}")
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"Expected exactly one patch anchor in {path}, found {count}; refusing to patch"
        )
    path.write_text(source.replace(old, new, 1), encoding="utf-8")
    check = path.read_text(encoding="utf-8")
    if new not in check or old in check:
        raise SystemExit(f"Patch verification failed: {path}")

# Make the intended boolean test explicit; this preserves the original 0/1
# multiplier while silencing the precedence diagnostic.
replace_once(
    "dm/gfx/vk_android/vka_pso.c",
    "h ^= fnv(&r->fs_variant, sizeof *r - offsetof(prec, fs_variant), 1469598103934665603ull) * (r->fs_variant | r->alpha_func | r->a2c | r->depth_clamp | r->poly_mode | r->vin_u | r->vin_s | (r->samples > 1) ? 1 : 0);",
    "h ^= fnv(&r->fs_variant, sizeof *r - offsetof(prec, fs_variant), 1469598103934665603ull) * ((r->fs_variant | r->alpha_func | r->a2c | r->depth_clamp | r->poly_mode | r->vin_u | r->vin_s | (r->samples > 1)) ? 1 : 0);",
)

# Both learning calls have side effects and must run independently. Do not
# replace the bitwise expression with a short-circuit expression directly.
replace_once(
    "dm/gfx/vk_android/vka_tex.c",
    "    int learned = (!lv && vl_learn(a->f.vk, f->vk, lw_, lh_)) | (!lw && f->view != f->vk && vl_learn(a->f.vk, f->view, lw_, lh_));   // PEANUTS: lw_, lh_",
    "    int learned_v = !lv && vl_learn(a->f.vk, f->vk, lw_, lh_);\n"
    "    int learned_w = !lw && f->view != f->vk && vl_learn(a->f.vk, f->view, lw_, lh_);\n"
    "    int learned = learned_v || learned_w;   // both learning calls above run; PEANUTS: lw_, lh_",
)

# im->mem is read-only in this texture descriptor path. The tex_t interface
# is mutable for other call sites, so make the same explicit cast already
# used by neighbouring image-rebuild paths.
replace_once(
    "dm/gfx/vk_android/vka_tex.c",
    "    tex_t t = {0}; t.serial = im->serial; t.mem = im->mem; t.d = im->d; t.d.flags |= NVN_TEXTURE_FLAGS_IMAGE; t.L = im->L;",
    "    tex_t t = {0}; t.serial = im->serial; t.mem = (uint8_t *)im->mem; t.d = im->d; t.d.flags |= NVN_TEXTURE_FLAGS_IMAGE; t.L = im->L;",
)

# Remove a dead profiling accumulator; it was never included in the report.
replace_once(
    "dm/gfx/vk_android/vka_gprof.c",
    "    static step s[NQ]; int ns = 0; double tot = 0, pass = 0, xfer = 0, disp = 0, bare = 0, first = 0; int npass = 0, ndisp = 0;",
    "    static step s[NQ]; int ns = 0; double tot = 0, pass = 0, xfer = 0, disp = 0, bare = 0; int npass = 0, ndisp = 0;",
)
replace_once(
    "dm/gfx/vk_android/vka_gprof.c",
    "        if (g_m[i - 1].kind == 1) first += ms;\n",
    "",
)

# Keep the nonstring annotation on compilers that support it; avoid an
# unknown-attribute warning on toolchains that do not.
replace_once(
    "dm/host/save_sync.c",
    'static const char MAGIC[8] __attribute__((nonstring)) = "DMSYNC1\\n", END[8] __attribute__((nonstring)) = "DMSYNCE\\n";',
    "#if defined(__has_attribute)\n"
    "#  if __has_attribute(nonstring)\n"
    "#    define DM_NONSTRING __attribute__((nonstring))\n"
    "#  else\n"
    "#    define DM_NONSTRING\n"
    "#  endif\n"
    "#else\n"
    "#  define DM_NONSTRING\n"
    "#endif\n"
    'static const char MAGIC[8] DM_NONSTRING = "DMSYNC1\\n", END[8] DM_NONSTRING = "DMSYNCE\\n";\n'
    "#undef DM_NONSTRING",
)

# AGP already sets packaging.jniLibs.useLegacyPackaging=false in build.gradle;
# remove the obsolete source-manifest declaration without changing packaging.
replace_once(
    "android/app/src/main/AndroidManifest.xml",
    '        android:extractNativeLibs="false"\n',
    "",
)

# The nonzero frame level is the remaining Clang warning. Starting at this
# function's own frame is safe and still walks outward through the caller chain.
replace_once(
    "dm/host/hle_sdk16.c",
    "    dm_backtrace((uint64_t)__builtin_frame_address(1));",
    "    dm_backtrace((uint64_t)__builtin_frame_address(0));",
)

# Modernize Groovy property assignments without changing the configured values.
gradle_edits = [
    ("    namespace 'dev.nxnative.android'", "    namespace = 'dev.nxnative.android'"),
    ("    ndkVersion '28.2.13676358'", "    ndkVersion = '28.2.13676358'"),
    ("        versionCode nxVersionCode", "        versionCode = nxVersionCode"),
    ("        versionName nxVersion", "        versionName = nxVersion"),
    ("    buildFeatures { buildConfig true }", "    buildFeatures { buildConfig = true }"),
    ("            signingConfig nxLive || nxRelease ? signingConfigs.live : signingConfigs.debug",
     "            signingConfig = nxLive || nxRelease ? signingConfigs.live : signingConfigs.debug"),
    ("         cmake { path 'src/main/cpp/CMakeLists.txt'; version '3.22.1' }",
     "         cmake { path = file('src/main/cpp/CMakeLists.txt'); version = '3.22.1' }"),
    ("        jniLibs { useLegacyPackaging false }",
     "        jniLibs { useLegacyPackaging = false }"),
    ("     lint { abortOnError false; checkReleaseBuilds false }",
     "     lint { abortOnError = false; checkReleaseBuilds = false }"),
]
for old, new in gradle_edits:
    replace_once("android/app/build.gradle", old, new)

# Avoid Task.project access inside task actions (Gradle 10/configuration-cache
# warning). File.deleteDir has the same recursive-delete behavior for these
# generated output directories and does not consult Task.project.
gradle = ROOT / "android/app/build.gradle"
source = gradle.read_text(encoding="utf-8")
old = "            project.delete(o); o.mkdirs()"
if source.count(old) != 2:
    raise SystemExit(f"Expected exactly two generated-directory cleanup anchors in {gradle}, found {source.count(old)}; refusing to patch")
source = source.replace(old, "            o.deleteDir(); o.mkdirs()")
gradle.write_text(source, encoding="utf-8")
if "project.delete(o)" in gradle.read_text(encoding="utf-8"):
    raise SystemExit("Gradle task cleanup patch verification failed")

print("Applied and verified 8 compiler/manifest/backtrace cleanups plus Gradle modernization.")
