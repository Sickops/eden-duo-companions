import struct
import sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from find_mgr_xrefs import disasm_arm64

with open("totk_extracted/main_1.0.0.bin", "rb") as f:
    data = f.read()

target_page = 0x4315000

print(f"Searching for ADRP to page 0x{target_page:x}...")

for pc in range(0, 0x2500000, 4):
    w = struct.unpack_from("<I", data, pc)[0]
    if (w & 0x9f000000) == 0x90000000: # ADRP
        immlo = (w >> 29) & 3
        immhi = (w >> 5) & 0x7ffff
        imm = (immhi << 2) | immlo
        if imm & 0x100000:
            imm -= 0x200000
        page = (pc & ~0xfff) + (imm << 12)
        if page == target_page:
            rd = w & 0x1f
            w2 = struct.unpack_from("<I", data, pc+4)[0]
            # check LDR/STR
            if (w2 & 0xbfc00000) == 0xb9400000 or (w2 & 0xbfc00000) == 0xb9000000: # 32-bit
                pass
            elif (w2 & 0xffc00000) == 0xf9400000 or (w2 & 0xffc00000) == 0xf9000000: # 64-bit
                rn = (w2 >> 5) & 0x1f
                imm12 = ((w2 >> 10) & 0xfff) * 8
                if rn == rd:
                    print(f"64-bit access to 0x{target_page + imm12:x} at 0x{pc:07x}: {disasm_arm64(w2, pc+4)}")
            elif (w2 & 0xffc00000) == 0x91000000: # ADD
                rn = (w2 >> 5) & 0x1f
                imm12 = (w2 >> 10) & 0xfff
                if rn == rd:
                    print(f"ADD to 0x{target_page + imm12:x} at 0x{pc:07x}: {disasm_arm64(w2, pc+4)}")
