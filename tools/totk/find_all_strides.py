import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

# UMADDL Xd, Wn, Wm, Xa has opcode: 0x9B200000 | (Rm << 16) | (Ra << 10) | (Rn << 5) | Rd
# In 0x0d0bce4, the instruction is 0x9b292908: UMADDL X8, W8, W9, X10
# Let's search for any UMADDL where Rm == 9 (W9 = stride) and Rn == 8 (W8 = idx) and Rd == 8
# mask: 0xFFE0FC00 == 0x9B290008
target_mask = 0xFFEF001F
target_val = 0x9B290008

matches = []
for pc in range(0x0800000, 0x1500000, 4):
    w = struct.unpack('<I', bin_data[pc:pc+4])[0]
    if (w & 0xFFEF0000) == 0x9B290000:
        # Check previous 2 instructions for MOVZ W9, #stride
        w_prev = struct.unpack('<I', bin_data[pc-8:pc-4])[0]
        if (w_prev & 0xFFE0001F) == 0x52800009: # MOVZ W9, #imm
            stride = (w_prev >> 5) & 0xFFFF
            # Check next instruction for LDR
            w_next = struct.unpack('<I', bin_data[pc+4:pc+8])[0]
            matches.append((pc, stride, hex(w_next)))

for pc, stride, next_insn in matches:
    print(f"PC=0x{pc:07x}: stride=0x{stride:x}, next={next_insn}")
