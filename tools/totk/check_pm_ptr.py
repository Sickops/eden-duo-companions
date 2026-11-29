import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

sys_path = r'eden-duo-companions/tools/totk'
import sys; sys.path.insert(0, sys_path)
from find_mgr_xrefs import disasm_arm64

# Check code referencing 0x4559628
for pc in range(0, min(len(bin_data), 0x3000000), 4):
    w = struct.unpack('<I', bin_data[pc:pc+4])[0]
    if (w & 0x9F000000) == 0x90000000:
        immlo = (w >> 29) & 0x3
        immhi = (w >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1 << 20): imm -= (1 << 21)
        page = (pc & ~0xFFF) + (imm << 12)
        if page == 0x4559000:
            for j in range(1, 3):
                p2 = pc + j * 4
                w2 = struct.unpack('<I', bin_data[p2:p2+4])[0]
                s = disasm_arm64(w2, p2)
                if '0x628' in s:
                    print(f'Match at 0x{pc:07x}: {disasm_arm64(w, pc)} ; {s}')
                    for k in range(-2, 10):
                        pk = pc + k * 4
                        print(f'   0x{pk:07x}: {disasm_arm64(struct.unpack("<I", bin_data[pk:pk+4])[0], pk)}')
                    print('-'*50)
                    break
