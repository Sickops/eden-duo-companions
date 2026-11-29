import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

target = 0x2e63c00
target_page = target & ~0xFFF
target_offset = target & 0xFFF
print(f'Looking for ADRP + ADD/LDR to 0x{target:x} (page 0x{target_page:x}, off 0x{target_offset:x})')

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
            # check next instruction
            for j in range(1, 3):
                next_pc = pc + j * 4
                nw = struct.unpack('<I', bin_data[next_pc:next_pc+4])[0]
                # check if ADD with imm12 == target_offset
                if (nw & 0x7F800000) == 0x11000000:
                    imm12 = (nw >> 10) & 0xFFF
                    if imm12 == target_offset:
                        print(f'Found reference at 0x{pc:07x} -> 0x{next_pc:07x}')
