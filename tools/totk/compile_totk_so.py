import os
import subprocess
import sys

NDK_BIN = r"C:\Users\Sick8\AppData\Local\Android\Sdk\ndk\28.2.13676358\toolchains\llvm\prebuilt\windows-x86_64\bin"
CLANG = os.path.join(NDK_BIN, "clang.exe")
CLANGXX = os.path.join(NDK_BIN, "clang++.exe")
STRIP = os.path.join(NDK_BIN, "llvm-strip.exe")

ROOT = r"d:\Projet IA\Gemini\Mod dual screen zelda totk"
MODULES_DIR = os.path.join(ROOT, "eden-duo-companions", "native", "modules")
EDEN_SRC = os.path.join(ROOT, "eden-duo", "src")
BC_DECODER_DIR = os.path.join(ROOT, "eden-duo", "externals", "bc_decoder")
ZSTD_LIB = os.path.join(ROOT, "eden-duo", ".cache", "cpm", "zstd", "1.5.6", "lib")

OUT_SO = os.path.join(ROOT, "eden-duo-companions", "packages", "TearsOfTheKingdom", "dualscreen", "modules", "android-arm64-v8a", "0100F2C0115B6000.so")
os.makedirs(os.path.dirname(OUT_SO), exist_ok=True)

EXPORTS_FILE = os.path.join(MODULES_DIR, "0100F2C0115B6000.exports")
with open(EXPORTS_FILE, "w") as f:
    f.write("{\n    global:\n        eden_dsmod_get_module;\n        eden_dsmod_get_extensions;\n        eden_dsmod_get_font_extensions;\n    local:\n        *;\n};\n")

c_files = [
    os.path.join(ZSTD_LIB, "common", "entropy_common.c"),
    os.path.join(ZSTD_LIB, "common", "error_private.c"),
    os.path.join(ZSTD_LIB, "common", "fse_decompress.c"),
    os.path.join(ZSTD_LIB, "common", "xxhash.c"),
    os.path.join(ZSTD_LIB, "common", "zstd_common.c"),
    os.path.join(ZSTD_LIB, "decompress", "huf_decompress.c"),
    os.path.join(ZSTD_LIB, "decompress", "zstd_ddict.c"),
    os.path.join(ZSTD_LIB, "decompress", "zstd_decompress.c"),
    os.path.join(ZSTD_LIB, "decompress", "zstd_decompress_block.c"),
]

cpp_files = [
    os.path.join(BC_DECODER_DIR, "bc_decoder.cpp"),
    os.path.join(MODULES_DIR, "totk_assets.cpp"),
    os.path.join(MODULES_DIR, "0100F2C0115B6000.cpp"),
]

obj_dir = os.path.join(MODULES_DIR, "obj_arm64")
os.makedirs(obj_dir, exist_ok=True)
obj_files = []

# 1. Compile C files
for cf in c_files:
    obj = os.path.join(obj_dir, os.path.splitext(os.path.basename(cf))[0] + ".o")
    obj_files.append(obj)
    cmd = [
        CLANG,
        "-target", "aarch64-linux-android28",
        "-c", cf,
        "-o", obj,
        "-O3",
        "-fPIC",
        "-DANDROID",
        "-D__ANDROID__",
        "-DXXH_NAMESPACE=TOTK_",
        "-DZSTD_DISABLE_ASM=1",
        f"-I{os.path.join(ZSTD_LIB, 'common')}",
        f"-I{ZSTD_LIB}",
    ]
    subprocess.check_call(cmd)

# 2. Compile C++ files
for cppf in cpp_files:
    obj = os.path.join(obj_dir, os.path.splitext(os.path.basename(cppf))[0] + ".o")
    obj_files.append(obj)
    cmd = [
        CLANGXX,
        "-target", "aarch64-linux-android28",
        "-c", cppf,
        "-o", obj,
        "-O3",
        "-std=c++20",
        "-fPIC",
        "-fvisibility=hidden",
        "-fvisibility-inlines-hidden",
        "-DANDROID",
        "-D__ANDROID__",
        "-DXXH_NAMESPACE=TOTK_",
        "-DZSTD_DISABLE_ASM=1",
        f"-I{MODULES_DIR}",
        f"-I{EDEN_SRC}",
        f"-I{BC_DECODER_DIR}",
        f"-I{os.path.join(ZSTD_LIB, 'common')}",
        f"-I{ZSTD_LIB}",
    ]
    subprocess.check_call(cmd)

# 3. Link shared library
link_cmd = [
    CLANGXX,
    "-target", "aarch64-linux-android28",
    "-shared",
    "-fPIC",
    "-static-libstdc++",
    "-Wl,--no-undefined",
    "-Wl,--exclude-libs,ALL",
    f"-Wl,--version-script={EXPORTS_FILE}",
    "-llog",
    "-o", OUT_SO,
] + obj_files

subprocess.check_call(link_cmd)
subprocess.check_call([STRIP, "--strip-all", OUT_SO])
size = os.path.getsize(OUT_SO)
print(f"SUCCESS: Built {OUT_SO} ({size:,} bytes)")

sys.path.insert(0, os.path.join(ROOT, "eden-duo-companions", "tools"))
from pathlib import Path
import build_dualscreen_package as bdp
bdp.check_module_hygiene("android-arm64-v8a", Path(OUT_SO))
print("check_module_hygiene: OK!")
