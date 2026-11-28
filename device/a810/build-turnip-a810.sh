#!/usr/bin/env bash
set -euo pipefail

ROOT="${RUNNER_TEMP:-$(pwd)}"
WORK="$ROOT/a810-turnip-work"
OUT="$ROOT/a810-turnip-out"
NDK_ZIP="$WORK/android-ndk-r29-linux.zip"
NDK="$WORK/android-ndk-r29"
MESA_URL="https://github.com/DiskDVD/MesaA8XX.git"
MESA_COMMIT="4679de8e41d8a9d7e89011dbd7cc656019d317fe"
BUILD_TAG="peanuts-a810-${MESA_COMMIT:0:7}"

mkdir -p "$WORK" "$OUT"
cd "$WORK"

if [[ ! -d "$NDK" ]]; then
  curl -fL --retry 3 "https://dl.google.com/android/repository/android-ndk-r29-linux.zip" -o "$NDK_ZIP"
  unzip -q "$NDK_ZIP"
fi

if [[ ! -d mesa-a8xx/.git ]]; then
  git clone --filter=blob:none --no-checkout "$MESA_URL" mesa-a8xx
fi
git -C mesa-a8xx fetch --depth=1 origin "$MESA_COMMIT"
git -C mesa-a8xx checkout --detach "$MESA_COMMIT"
cd mesa-a8xx

# The A8XX fork's register-scale option used a function call in a static
# initializer, which Clang correctly rejects. Keep the debug option but read it
# as an ordinary local value when the helper is called.
python3 - <<'PY'
from pathlib import Path
p = Path("src/freedreno/ir3/ir3_compiler.c")
s = p.read_text()
bad = 'static const int scale = debug_get_num_option("IR3_REG_SCALE", 0);'
good = 'const int scale = debug_get_num_option("IR3_REG_SCALE", 0);'
if bad in s:
    s = s.replace(bad, good, 1)
elif good not in s:
    raise SystemExit("Expected IR3_REG_SCALE initializer not found; refusing unreviewed patch")
p.write_text(s)
if good not in p.read_text():
    raise SystemExit("IR3 register-scale compile fix did not apply")
PY

printf '#define TUGEN8_DRV_VERSION "%s"\n' "$BUILD_TAG" > src/freedreno/vulkan/tu_version.h

TOOLBIN="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin"
export PATH="$TOOLBIN:$PATH"
cat > android-aarch64.txt <<CROSS
[binaries]
ar = '$TOOLBIN/llvm-ar'
c = ['ccache', '$TOOLBIN/aarch64-linux-android34-clang']
cpp = ['ccache', '$TOOLBIN/aarch64-linux-android34-clang++', '-fno-exceptions', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '--start-no-unused-arguments', '-static-libstdc++', '--end-no-unused-arguments']
c_ld = '$TOOLBIN/ld.lld'
cpp_ld = '$TOOLBIN/ld.lld'
strip = '$TOOLBIN/llvm-strip'
pkg-config = ['env', 'PKG_CONFIG_LIBDIR=$NDK/pkg-config', '/usr/bin/pkg-config']

[host_machine]
system = 'android'
cpu_family = 'aarch64'
cpu = 'armv8'
endian = 'little'
CROSS

cat > native.txt <<'NATIVE'
[binaries]
c = ['ccache', 'clang']
cpp = ['ccache', 'clang++']
ar = 'llvm-ar'
strip = 'llvm-strip'
NATIVE

rm -rf build-android-aarch64
meson setup build-android-aarch64 \
  --cross-file android-aarch64.txt \
  --native-file native.txt \
  --prefix "$OUT" \
  -Dbuildtype=release \
  -Dstrip=true \
  -Dplatforms=android \
  -Dvideo-codecs= \
  -Dplatform-sdk-version=36 \
  -Dandroid-stub=true \
  -Dgallium-drivers= \
  -Dvulkan-drivers=freedreno \
  -Dvulkan-beta=true \
  -Dfreedreno-kmds=kgsl \
  -Degl=disabled \
  -Dandroid-libbacktrace=disabled

ninja -C build-android-aarch64 -j2 install

LIB="$OUT/lib/libvulkan_freedreno.so"
test -s "$LIB"
ELF_HEADER="$("$TOOLBIN/llvm-readelf" -h "$LIB")"
grep -q 'Class:.*ELF64' <<< "$ELF_HEADER"
grep -q 'Type:.*DYN' <<< "$ELF_HEADER"
grep -q 'Machine:.*AArch64' <<< "$ELF_HEADER"
# Android's Vulkan HAL loader resolves HMI (HAL_MODULE_INFO_SYM). The Peanuts
# Native libadrenotools hook substitutes this library for the system Vulkan HAL,
# so an ELF with only desktop ICD entry points is not a compatible Android driver.
DYN_SYMBOLS="$("$TOOLBIN/llvm-nm" -D --defined-only "$LIB")"
grep -Eq '[[:space:]]HMI"$ROOT/peanuts-a810-turnip-experimental.zip"
PKGDIR="$WORK/package"
rm -rf "$PKGDIR"
mkdir -p "$PKGDIR"
cp "$LIB" "$PKGDIR/"
cp docs/license.rst "$PKGDIR/LICENSE-MESA.rst"
if [[ -d licenses ]]; then tar -czf "$PKGDIR/LICENSES-MESA.tar.gz" -C . licenses; fi
cat > "$PKGDIR/meta.json" <<META
{
  "schemaVersion": 1,
  "name": "Peanuts A810 Turnip Experimental",
  "description": "Unofficial Mesa A8XX fork build for Adreno 810/812. Experimental optional driver; keep System Qualcomm driver as fallback.",
  "author": "Mesa / DiskDVD A8XX fork; packaged by Peanuts Native A810 CI",
  "packageVersion": "1",
  "vendor": "Mesa Turnip",
  "driverVersion": "$BUILD_TAG",
  "minApi": 28,
  "libraryName": "libvulkan_freedreno.so"
}
META
cat > "$PKGDIR/BUILD-INFO.txt" <<INFO
Package: Peanuts A810 Turnip Experimental
Source: $MESA_URL
Pinned commit: $MESA_COMMIT
Build target: Android ARM64 / KGSL / Vulkan Freedreno
Build type: release, stripped
NDK: android-ndk-r29
Android target API: 34
Android platform SDK: 36
Parallel build jobs: 2
Built UTC: $(date -u +%Y-%m-%dT%H:%M:%SZ)
WARNING: Optional experimental driver; not device-validated. Keep System Qualcomm driver selected until Vulkan readiness and game A/B tests pass.
INFO
rm -f "$PKG"
(cd "$PKGDIR" && zip -q -9 "$PKG" *)
unzip -t "$PKG"
python3 - "$PKG" "$BUILD_TAG" <<'PY'
import json, pathlib, sys, zipfile

package = pathlib.Path(sys.argv[1])
expected_version = sys.argv[2]
with zipfile.ZipFile(package) as archive:
    names = archive.namelist()
    if len(names) != len(set(names)):
        raise SystemExit("duplicate ZIP entries")
    if any(pathlib.PurePosixPath(n).name != n for n in names):
        raise SystemExit("driver ZIP must contain flat files only")
    required = {"meta.json", "BUILD-INFO.txt", "LICENSE-MESA.rst", "libvulkan_freedreno.so"}
    missing = required.difference(names)
    if missing:
        raise SystemExit("driver ZIP missing: " + ", ".join(sorted(missing)))
    meta = json.loads(archive.read("meta.json"))
    library = meta.get("libraryName", "")
    if not library or pathlib.PurePosixPath(library).name != library or library not in names:
        raise SystemExit("meta.json libraryName does not name a flat file in the ZIP")
    if meta.get("driverVersion") != expected_version:
        raise SystemExit("meta.json driverVersion does not match pinned build")
    elf = archive.read(library)
    if len(elf) < 64 or elf[:4] != b"\x7fELF" or elf[4] != 2 or elf[5] != 1:
        raise SystemExit("driver library is not a little-endian ELF64 file")
    if int.from_bytes(elf[18:20], "little") != 183:
        raise SystemExit("driver library is not ELF AArch64")
print("Driver ZIP metadata, flat layout, and ELF ABI checks passed.")
PY
sha256sum "$PKG" | tee "$ROOT/peanuts-a810-turnip-sha256.txt"
printf 'Built package: %s\n' "$PKG"
 <<< "$DYN_SYMBOLS" || {
  echo "Android Vulkan HAL entry point HMI is missing from $LIB" >&2
  exit 1
}
grep -Eq '[[:space:]]vk_icdGetInstanceProcAddr"$ROOT/peanuts-a810-turnip-experimental.zip"
PKGDIR="$WORK/package"
rm -rf "$PKGDIR"
mkdir -p "$PKGDIR"
cp "$LIB" "$PKGDIR/"
cp docs/license.rst "$PKGDIR/LICENSE-MESA.rst"
if [[ -d licenses ]]; then tar -czf "$PKGDIR/LICENSES-MESA.tar.gz" -C . licenses; fi
cat > "$PKGDIR/meta.json" <<META
{
  "schemaVersion": 1,
  "name": "Peanuts A810 Turnip Experimental",
  "description": "Unofficial Mesa A8XX fork build for Adreno 810/812. Experimental optional driver; keep System Qualcomm driver as fallback.",
  "author": "Mesa / DiskDVD A8XX fork; packaged by Peanuts Native A810 CI",
  "packageVersion": "1",
  "vendor": "Mesa Turnip",
  "driverVersion": "$BUILD_TAG",
  "minApi": 28,
  "libraryName": "libvulkan_freedreno.so"
}
META
cat > "$PKGDIR/BUILD-INFO.txt" <<INFO
Package: Peanuts A810 Turnip Experimental
Source: $MESA_URL
Pinned commit: $MESA_COMMIT
Build target: Android ARM64 / KGSL / Vulkan Freedreno
Build type: release, stripped
NDK: android-ndk-r29
Android target API: 34
Android platform SDK: 36
Parallel build jobs: 2
Built UTC: $(date -u +%Y-%m-%dT%H:%M:%SZ)
WARNING: Optional experimental driver; not device-validated. Keep System Qualcomm driver selected until Vulkan readiness and game A/B tests pass.
INFO
rm -f "$PKG"
(cd "$PKGDIR" && zip -q -9 "$PKG" *)
unzip -t "$PKG"
python3 - "$PKG" "$BUILD_TAG" <<'PY'
import json, pathlib, sys, zipfile

package = pathlib.Path(sys.argv[1])
expected_version = sys.argv[2]
with zipfile.ZipFile(package) as archive:
    names = archive.namelist()
    if len(names) != len(set(names)):
        raise SystemExit("duplicate ZIP entries")
    if any(pathlib.PurePosixPath(n).name != n for n in names):
        raise SystemExit("driver ZIP must contain flat files only")
    required = {"meta.json", "BUILD-INFO.txt", "LICENSE-MESA.rst", "libvulkan_freedreno.so"}
    missing = required.difference(names)
    if missing:
        raise SystemExit("driver ZIP missing: " + ", ".join(sorted(missing)))
    meta = json.loads(archive.read("meta.json"))
    library = meta.get("libraryName", "")
    if not library or pathlib.PurePosixPath(library).name != library or library not in names:
        raise SystemExit("meta.json libraryName does not name a flat file in the ZIP")
    if meta.get("driverVersion") != expected_version:
        raise SystemExit("meta.json driverVersion does not match pinned build")
    elf = archive.read(library)
    if len(elf) < 64 or elf[:4] != b"\x7fELF" or elf[4] != 2 or elf[5] != 1:
        raise SystemExit("driver library is not a little-endian ELF64 file")
    if int.from_bytes(elf[18:20], "little") != 183:
        raise SystemExit("driver library is not ELF AArch64")
print("Driver ZIP metadata, flat layout, and ELF ABI checks passed.")
PY
sha256sum "$PKG" | tee "$ROOT/peanuts-a810-turnip-sha256.txt"
printf 'Built package: %s\n' "$PKG"
 <<< "$DYN_SYMBOLS" || {
  echo "Vulkan ICD entry point vk_icdGetInstanceProcAddr is missing from $LIB" >&2
  exit 1
}

PKG="$ROOT/peanuts-a810-turnip-experimental.zip"
PKGDIR="$WORK/package"
rm -rf "$PKGDIR"
mkdir -p "$PKGDIR"
cp "$LIB" "$PKGDIR/"
cp docs/license.rst "$PKGDIR/LICENSE-MESA.rst"
if [[ -d licenses ]]; then tar -czf "$PKGDIR/LICENSES-MESA.tar.gz" -C . licenses; fi
cat > "$PKGDIR/meta.json" <<META
{
  "schemaVersion": 1,
  "name": "Peanuts A810 Turnip Experimental",
  "description": "Unofficial Mesa A8XX fork build for Adreno 810/812. Experimental optional driver; keep System Qualcomm driver as fallback.",
  "author": "Mesa / DiskDVD A8XX fork; packaged by Peanuts Native A810 CI",
  "packageVersion": "1",
  "vendor": "Mesa Turnip",
  "driverVersion": "$BUILD_TAG",
  "minApi": 28,
  "libraryName": "libvulkan_freedreno.so"
}
META
cat > "$PKGDIR/BUILD-INFO.txt" <<INFO
Package: Peanuts A810 Turnip Experimental
Source: $MESA_URL
Pinned commit: $MESA_COMMIT
Build target: Android ARM64 / KGSL / Vulkan Freedreno
Build type: release, stripped
NDK: android-ndk-r29
Android target API: 34
Android platform SDK: 36
Parallel build jobs: 2
Built UTC: $(date -u +%Y-%m-%dT%H:%M:%SZ)
WARNING: Optional experimental driver; not device-validated. Keep System Qualcomm driver selected until Vulkan readiness and game A/B tests pass.
INFO
rm -f "$PKG"
(cd "$PKGDIR" && zip -q -9 "$PKG" *)
unzip -t "$PKG"
python3 - "$PKG" "$BUILD_TAG" <<'PY'
import json, pathlib, sys, zipfile

package = pathlib.Path(sys.argv[1])
expected_version = sys.argv[2]
with zipfile.ZipFile(package) as archive:
    names = archive.namelist()
    if len(names) != len(set(names)):
        raise SystemExit("duplicate ZIP entries")
    if any(pathlib.PurePosixPath(n).name != n for n in names):
        raise SystemExit("driver ZIP must contain flat files only")
    required = {"meta.json", "BUILD-INFO.txt", "LICENSE-MESA.rst", "libvulkan_freedreno.so"}
    missing = required.difference(names)
    if missing:
        raise SystemExit("driver ZIP missing: " + ", ".join(sorted(missing)))
    meta = json.loads(archive.read("meta.json"))
    library = meta.get("libraryName", "")
    if not library or pathlib.PurePosixPath(library).name != library or library not in names:
        raise SystemExit("meta.json libraryName does not name a flat file in the ZIP")
    if meta.get("driverVersion") != expected_version:
        raise SystemExit("meta.json driverVersion does not match pinned build")
    elf = archive.read(library)
    if len(elf) < 64 or elf[:4] != b"\x7fELF" or elf[4] != 2 or elf[5] != 1:
        raise SystemExit("driver library is not a little-endian ELF64 file")
    if int.from_bytes(elf[18:20], "little") != 183:
        raise SystemExit("driver library is not ELF AArch64")
print("Driver ZIP metadata, flat layout, and ELF ABI checks passed.")
PY
sha256sum "$PKG" | tee "$ROOT/peanuts-a810-turnip-sha256.txt"
printf 'Built package: %s\n' "$PKG"
