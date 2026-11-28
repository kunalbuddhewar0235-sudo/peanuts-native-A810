#!/usr/bin/env python3
"""Cross-check the produced Turnip package against Peanuts Native's Android loader contract."""
import json
import pathlib
import sys
import zipfile

package = pathlib.Path(sys.argv[1])
upstream = pathlib.Path(sys.argv[2])
with zipfile.ZipFile(package) as z:
    meta = json.loads(z.read("meta.json"))
    names = set(z.namelist())
library = meta.get("libraryName", "")
assert library == "libvulkan_freedreno.so", f"unexpected driver library: {library!r}"
assert library in names, "meta.json libraryName is not present in package"
assert pathlib.PurePosixPath(library).name == library, "libraryName must be a flat filename"

gpu = (upstream / "android/app/src/main/java/dev/nxnative/android/GpuDriver.java").read_text()
loader = (upstream / "dm/gfx/vk_android/vka_driver.c").read_text()
adreno = (upstream / "dm/third_party/libadrenotools/src/driver.cpp").read_text()
assert 'new File(c.getFilesDir(), "gpu_drivers")' in gpu
assert 'env.add("DM_VK_DRIVER=" + i.dir.getPath())' in gpu
assert 'strstr(buf, "\\\"libraryName\\\"")' in loader
assert 'meta_library(drv, name, sizeof name)' in loader
assert 'open_vk(RTLD_NOW, ADRENOTOOLS_DRIVER_CUSTOM, NULL, hook, dir, name' in loader
assert 'std::string(customDriverDir) + customDriverName' in adreno
assert 'libraryName' in json.dumps(meta)
print("Turnip package metadata matches GpuDriver install, DM_VK_DRIVER launch, native meta.json lookup, and libadrenotools load path.")
