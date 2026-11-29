import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

sys_path = r'eden-duo-companions/tools/totk'
import sys; sys.path.insert(0, sys_path)
from find_mgr_xrefs import disasm_arm64

# Let's see what methods/offsets are accessed on X8 after:
# ADRP X8, 0x4559000
# LDR X8, [X8, #0x628]
# LDR X8, [X8, #0x0]
# LDR Xn, [X8, #offset]

for pc in range(0, min(len(bin_data), 0x3000000), 4):
    w1 = struct.unpack('<I', bin_data[pc:pc+4])[0]
    if (w1 & 0x9F000000) == 0x90000000: # ADRP
        immlo = (w1 >> 29) & 0x3
        immhi = (w1 >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1 << 20): imm -= (1 << 21)
        page = (pc & ~0xFFF) + (imm << 12)
        if page == 0x4559000:
            w2 = struct.unpack('<I', bin_data[pc+4:pc+8])[0]
            s2 = disasm_arm64(w2, pc+4)
            if '0x628' in s2:
                w3 = struct.unpack('<I', bin_data[pc+8:pc+12])[0]
                w4 = struct.unpack('<I', bin_data[pc+12:pc+16])[0]
                s3 = disasm_arm64(w3, pc+8)
                s4 = disasm_arm64(w4, pc+12)
                print(f"0x{pc:07x}: {s2} ; {s3} ; {s4}")
