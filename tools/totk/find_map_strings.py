import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    data = f.read()

for pc in range(0x0f0c000, 0x0f16000, 4):
    w = struct.unpack_from('<I', data, pc)[0]
    if (w & 0x9F000000) == 0x90000000:
        immlo = (w >> 29) & 3
        immhi = (w >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm >= (1 << 20): imm -= (1 << 21)
        page = (pc & ~0xFFF) + (imm << 12)
        if 0x3600000 <= page <= 0x3800000:
            w2 = struct.unpack_from('<I', data, pc+4)[0]
            if (w2 & 0xFFC00000) == 0x91000000:
                imm12 = (w2 >> 10) & 0xFFF
                s_addr = page + imm12
                if s_addr < len(data):
                    s_end = data.find(b'\x00', s_addr)
                    if 0 < s_end - s_addr < 64:
                        s = data[s_addr:s_end].decode('ascii', errors='ignore')
                        if len(s) >= 4 and s.isprintable():
                            print(f'PC=0x{pc:07x}: "{s}"')
