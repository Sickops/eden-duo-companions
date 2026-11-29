import struct
import sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from find_mgr_xrefs import disasm_arm64

with open("totk_extracted/main_1.0.0.bin", "rb") as f:
    data = f.read()

for target_str in [0x3708bd7, 0x37427cb, 0x37427c3]: # AppMap_00 or LayoutMsg/AppMap_00
    target_page = target_str & ~0xfff
    target_off = target_str & 0xfff
    for pc in range(0, 0x2500000, 4):
        w = struct.unpack_from("<I", data, pc)[0]
        if (w & 0x9f000000) == 0x90000000:
            immlo = (w >> 29) & 3
            immhi = (w >> 5) & 0x7ffff
            imm = (immhi << 2) | immlo
            if imm & 0x100000:
                imm -= 0x200000
            page = (pc & ~0xfff) + (imm << 12)
            if page == target_page:
                w2 = struct.unpack_from("<I", data, pc+4)[0]
                if (w2 & 0xffc00000) == 0x91000000:
                    add_imm = (w2 >> 10) & 0xfff
                    if add_imm == target_off:
                        print(f"Hit 0x{target_str:x} at 0x{pc:07x}:")
                        for k in range(max(0, pc-8), min(len(data), pc+40), 4):
                            print(f"  0x{k:07x}: {disasm_arm64(struct.unpack_from('<I', data, k)[0], k)}")
