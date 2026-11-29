import struct, re

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

for target_name in [b'OneshotWarpToTargetPosAndRot', b'OneshotWarpToTargetPosAndYRot', b'ExecuteEventPlayerWarpSafePos', b'WarpMgr']:
    offset = bin_data.find(target_name)
    if offset != -1:
        print(f"Found string '{target_name.decode()}' at 0x{offset:x}")
        # Search for xrefs to this string
        page = offset & ~0xFFF
        off12 = offset & 0xFFF
        print(f"  Page: 0x{page:x}, Offset: 0x{off12:x}")
        for pc in range(0, min(len(bin_data), 0x3000000), 4):
            word = struct.unpack('<I', bin_data[pc:pc+4])[0]
            if (word & 0x9F000000) == 0x90000000:
                imm = (((word >> 5) & 0x7FFFF) << 2) | ((word >> 29) & 0x3)
                if imm & (1 << 20): imm -= (1 << 21)
                if (pc & ~0xFFF) + (imm << 12) == page:
                    for j in range(1, 4):
                        p2 = pc + j * 4
                        w2 = struct.unpack('<I', bin_data[p2:p2+4])[0]
                        # ADD reg, reg, #imm12
                        if (w2 & 0x7F800000) == 0x11000000 and ((w2 >> 10) & 0xFFF) == off12:
                            print(f"  Xref to '{target_name.decode()}' at 0x{pc:x} -> 0x{p2:x}")
