import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

for target in [0x36e7427, 0x36577c2, 0x3743d2c]:
    page = target & ~0xFFF
    offset = target & 0xFFF
    print(f"Scanning for ADRP to page 0x{page:x}, offset 0x{offset:x}...")
    for pc in range(0, min(len(bin_data), 0x3000000), 4):
        word = struct.unpack('<I', bin_data[pc:pc+4])[0]
        if (word & 0x9F000000) == 0x90000000:
            immlo = (word >> 29) & 0x3
            immhi = (word >> 5) & 0x7FFFF
            imm = (immhi << 2) | immlo
            if imm & (1 << 20): imm -= (1 << 21)
            p = (pc & ~0xFFF) + (imm << 12)
            if p == page:
                for j in range(1, 3):
                    p2 = pc + j * 4
                    w2 = struct.unpack('<I', bin_data[p2:p2+4])[0]
                    if (w2 & 0x7F800000) == 0x11000000:
                        imm12 = (w2 >> 10) & 0xFFF
                        if imm12 == offset:
                            print(f"Match for 0x{target:x} at 0x{pc:07x} -> 0x{p2:07x}")
                            # dump around pc
                            for k in range(-4, 15):
                                pk = pc + k * 4
                                wk = struct.unpack('<I', bin_data[pk:pk+4])[0]
                                print(f"   0x{pk:07x}: 0x{wk:08x}")
                            print('-'*50)
