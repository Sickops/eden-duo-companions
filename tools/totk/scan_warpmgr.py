import struct
sys_path = r'eden-duo-companions/tools/totk'
import sys; sys.path.insert(0, sys_path)
from find_mgr_xrefs import disasm_arm64

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

target_addr = 0x42c6a70 # WarpMgr global pointer
target_page = target_addr & ~0xFFF
target_offset = target_addr & 0xFFF

print(f"Target: 0x{target_addr:x} (page: 0x{target_page:x}, offset: 0x{target_offset:x})")

for pc in range(0, min(len(bin_data), 0x3000000), 4):
    word = struct.unpack('<I', bin_data[pc:pc+4])[0]
    if (word & 0x9F000000) == 0x90000000:
        rd = word & 0x1F
        immlo = (word >> 29) & 0x3
        immhi = (word >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1 << 20): imm -= (1 << 21)
        page = (pc & ~0xFFF) + (imm << 12)
        if page == target_page:
            # check next instructions
            for j in range(1, 4):
                next_pc = pc + j * 4
                nw = struct.unpack('<I', bin_data[next_pc:next_pc+4])[0]
                s = disasm_arm64(nw, next_pc)
                if hex(target_offset) in s:
                    print(f"Match at 0x{pc:07x}: {disasm_arm64(word, pc)} ; {s}")
                    for k in range(-2, 10):
                        p = pc + k * 4
                        w = struct.unpack('<I', bin_data[p:p+4])[0]
                        print(f"   0x{p:07x}: {disasm_arm64(w, p)}")
                    print('-'*50)
                    break
