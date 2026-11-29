import os
import re

ROOT = r"d:\Projet IA\Gemini\Mod dual screen zelda totk"
CPP_PATH = os.path.join(ROOT, "eden-duo-companions", "native", "modules", "0100F2C0115B6000.cpp")
BUILD_SCRIPT = os.path.join(ROOT, "eden-duo-companions", "tools", "totk", "build_totk_manifest.py")

# 1. Update 0100F2C0115B6000.cpp if needed to publish detail dur keys
with open(CPP_PATH, "r", encoding="utf-8") as f:
    cpp = f.read()

target = 'h.publish_text(h.userdata, "totk.inv.detail.fuse_icon", it.fuse_icon.c_str());'
replacement = '''h.publish_text(h.userdata, "totk.inv.detail.fuse_icon", it.fuse_icon.c_str());
            h.publish_i64(h.userdata, "totk.inv.detail.dur_pct", it.dur_pct);
            h.publish_i64(h.userdata, "totk.inv.detail.is_breaking", it.is_breaking ? 1 : 0);'''

if "totk.inv.detail.dur_pct" not in cpp:
    if target in cpp:
        cpp = cpp.replace(target, replacement, 1)
        with open(CPP_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(cpp)
        print("Updated 0100F2C0115B6000.cpp with detail dur_pct keys!")
    else:
        print("Target for detail dur_pct not found, skipping cpp edit.")
else:
    print("0100F2C0115B6000.cpp already has detail dur_pct keys.")

print("Done with C++ check.")
