import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

target_addr = 0x42c6a70 # WarpMgr global pointer
target_page = target_addr & ~0xFFF
target_offset = target_addr & 0xFFF

print(f"Target: 0x{target_addr:x} (page: 0x{target_page:x}, offset: 0x{target_offset:x})")

matches = []
for pc in range(0, min(len(bin_data), 0x3000000), 4):
    word = struct.unpack('<I', bin_data[pc:pc+4])[0]
    if (word & 0x9F000000) == 0x90000000: # ADRP
        rd = word & 0x1F
        immlo = (word >> 29) & 0x3
        immhi = (word >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1 << 20): imm -= (1 << 21)
        page = (pc & ~0xFFF) + (imm << 12)
        if page == target_page:
            # Check if next 4 instructions load from target_offset using rd
            for j in range(1, 4):
                next_pc = pc + j * 4
                nw = struct.unpack('<I', bin_data[next_pc:next_pc+4])[0]
                # LDR (register): 0xf9400000
                if (nw & 0xFFC00000) == 0xF9400000:
                    rn = (nw >> 5) & 0x1F
                    imm12 = ((nw >> 10) & 0xFFF) * 8
                    if rn == rd and imm12 == target_offset:
                        matches.append((pc, next_pc, (nw & 0x1F)))

print(f"Found {len(matches)} xrefs to WarpMgr!")
for pc, next_pc, dest_reg in matches:
    print(f"\n--- Xref at PC=0x{pc:07x} (LDR X{dest_reg} at 0x{next_pc:07x}) ---")
    for k in range(-2, 18):
        p = pc + k * 4
        w = struct.unpack('<I', bin_data[p:p+4])[0]
        print(f"  0x{p:07x}: 0x{w:08x}")
