import struct
sys_path = r'eden-duo-companions/tools/totk'
import sys; sys.path.insert(0, sys_path)
from find_mgr_xrefs import disasm_arm64

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

target = 0x4559ae8
page = target & ~0xFFF
offset = target & 0xFFF
print(f"Target 0x{target:x} (page: 0x{page:x}, offset: 0x{offset:x})")

for pc in range(0, min(len(bin_data), 0x3000000), 4):
    w = struct.unpack('<I', bin_data[pc:pc+4])[0]
    if (w & 0x9F000000) == 0x90000000:
        imm = (((w >> 5) & 0x7FFFF) << 2) | ((w >> 29) & 0x3)
        if imm & (1 << 20): imm -= (1 << 21)
        if (pc & ~0xFFF) + (imm << 12) == page:
            for j in range(1, 4):
                p2 = pc + j * 4
                w2 = struct.unpack('<I', bin_data[p2:p2+4])[0]
                if (w2 & 0xFFC00000) == 0xF9400000 and (((w2 >> 10) & 0xFFF) * 8) == offset:
                    print(f"Match at 0x{pc:07x} -> 0x{p2:07x}: {disasm_arm64(w, pc)} ; {disasm_arm64(w2, p2)}")
                    for k in range(-2, 10):
                        pk = pc + k * 4
                        wk = struct.unpack('<I', bin_data[pk:pk+4])[0]
                        print(f"   0x{pk:07x}: {disasm_arm64(wk, pk)}")
                    print('-'*50)
                    break
