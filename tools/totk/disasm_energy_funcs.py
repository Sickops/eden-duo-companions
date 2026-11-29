import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

def disasm_arm64(insn, pc):
    if (insn & 0x9F000000) == 0x90000000:
        rd = insn & 0x1F
        immlo = (insn >> 29) & 0x3
        immhi = (insn >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1 << 20): imm -= (1 << 21)
        page = (pc & ~0xFFF) + (imm << 12)
        return f"ADRP X{rd}, 0x{page:x}"
    if (insn & 0x7F800000) == 0x11000000:
        sf = "X" if (insn >> 31) else "W"
        rd = insn & 0x1F
        rn = (insn >> 5) & 0x1F
        imm12 = (insn >> 10) & 0xFFF
        sh = (insn >> 22) & 0x1
        if sh: imm12 <<= 12
        return f"ADD {sf}{rd}, {sf}{rn}, #0x{imm12:x}"
    if (insn & 0xFFC00000) == 0xF9400000:
        rt = insn & 0x1F; rn = (insn >> 5) & 0x1F
        imm = ((insn >> 10) & 0xFFF) * 8
        return f"LDR X{rt}, [X{rn}, #0x{imm:x}]"
    if (insn & 0xFFC00000) == 0xF9000000:
        rt = insn & 0x1F; rn = (insn >> 5) & 0x1F
        imm = ((insn >> 10) & 0xFFF) * 8
        return f"STR X{rt}, [X{rn}, #0x{imm:x}]"
    if (insn & 0xFFC00000) == 0xB9400000:
        rt = insn & 0x1F; rn = (insn >> 5) & 0x1F
        imm = ((insn >> 10) & 0xFFF) * 4
        return f"LDR W{rt}, [X{rn}, #0x{imm:x}]"
    if (insn & 0xFFC00000) == 0xBD400000:
        rt = insn & 0x1F; rn = (insn >> 5) & 0x1F
        imm = ((insn >> 10) & 0xFFF) * 4
        return f"LDR S{rt}, [X{rn}, #0x{imm:x}]"
    if (insn & 0xFC000000) == 0x94000000:
        imm26 = insn & 0x3FFFFFF
        if imm26 & (1 << 25): imm26 -= (1 << 26)
        target = pc + imm26 * 4
        return f"BL 0x{target:07x}"
    if (insn & 0xFC000000) == 0x14000000:
        imm26 = insn & 0x3FFFFFF
        if imm26 & (1 << 25): imm26 -= (1 << 26)
        target = pc + imm26 * 4
        return f"B 0x{target:07x}"
    if (insn & 0xFFE00000) == 0x52800000:
        rd = insn & 0x1F; imm = (insn >> 5) & 0xFFFF
        return f"MOVZ W{rd}, #0x{imm:x}"
    if (insn & 0xFFE00000) == 0x72A00000:
        rd = insn & 0x1F; imm = (insn >> 5) & 0xFFFF
        return f"MOVK W{rd}, #0x{imm:x}, LSL #16"
    return f"0x{insn:08x}"

for target_pc in [0x1a0e738, 0x1aa5a30]:
    print(f"=== Function at 0x{target_pc:x} ===")
    for k in range(-10, 40):
        pc = target_pc + k * 4
        insn = struct.unpack('<I', bin_data[pc:pc+4])[0]
        print(f"  0x{pc:07x}: {disasm_arm64(insn, pc)}")
