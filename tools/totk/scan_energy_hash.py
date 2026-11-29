import struct

target_h = 0xDC0CAC64 # PlayerStatus.Energy
imm_lo_expected = target_h & 0xFFFF # 0xac64
imm_hi_expected = (target_h >> 16) & 0xFFFF # 0xdc0c

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    data = f.read()

text_end = 0x3000000
u32s = struct.unpack_from(f"<{text_end // 4}I", data, 0)

for i in range(len(u32s) - 4):
    insn = u32s[i]
    if (insn & 0xFFE00000) == 0x52800000:
        imm_lo = (insn >> 5) & 0xFFFF
        if imm_lo == imm_lo_expected:
            rd = insn & 0x1F
            next_insn = u32s[i + 1]
            if (next_insn & 0xFFE00000) == 0x72A00000:
                imm_hi = (next_insn >> 5) & 0xFFFF
                rd2 = next_insn & 0x1F
                if imm_hi == imm_hi_expected and rd2 == rd:
                    pc = i * 4
                    print(f"Match Energy at PC=0x{pc:07x} in W{rd}")
                    for k in range(-4, 15):
                        p2 = (i + k) * 4
                        print(f"   0x{p2:07x}: 0x{u32s[i+k]:08x}")
