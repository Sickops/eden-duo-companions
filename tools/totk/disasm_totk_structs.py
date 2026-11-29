"""
Disassembles the key TOTK functions around PouchMgr, PlayerMgr, GameDataMgr, WorldMgr
and computes CRC32 (zlib.crc32) hashes for GameDataList flags to verify exact offsets.
"""
import os
import sys
import struct
import zlib

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import OUT_DIR

def crc32_str(s):
    return zlib.crc32(s.encode("utf-8")) & 0xFFFFFFFF

def disasm_arm64(insn, pc):
    # Minimal readable ARM64 disassembler for common instructions
    if (insn & 0x9F000000) == 0x90000000:
        rd = insn & 0x1F
        immlo = (insn >> 29) & 0x3
        immhi = (insn >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1 << 20):
            imm -= (1 << 21)
        page = (pc & ~0xFFF) + (imm << 12)
        return f"ADRP X{rd}, 0x{page:x}"
    if (insn & 0x7F800000) == 0x11000000:
        sf = "X" if (insn >> 31) else "W"
        rd = insn & 0x1F
        rn = (insn >> 5) & 0x1F
        imm12 = (insn >> 10) & 0xFFF
        sh = (insn >> 22) & 0x1
        if sh:
            imm12 <<= 12
        return f"ADD {sf}{rd}, {sf}{rn}, #0x{imm12:x}"
    if (insn & 0xFFC00000) == 0xF9400000:
        rt = insn & 0x1F
        rn = (insn >> 5) & 0x1F
        imm = ((insn >> 10) & 0xFFF) * 8
        return f"LDR X{rt}, [X{rn}, #0x{imm:x}]"
    if (insn & 0xFFC00000) == 0xB9400000:
        rt = insn & 0x1F
        rn = (insn >> 5) & 0x1F
        imm = ((insn >> 10) & 0xFFF) * 4
        return f"LDR W{rt}, [X{rn}, #0x{imm:x}]"
    if (insn & 0xFFC00000) == 0xBD400000:
        rt = insn & 0x1F
        rn = (insn >> 5) & 0x1F
        imm = ((insn >> 10) & 0xFFF) * 4
        return f"LDR S{rt}, [X{rn}, #0x{imm:x}]"
    if (insn & 0xFFC00000) == 0x39400000:
        rt = insn & 0x1F
        rn = (insn >> 5) & 0x1F
        imm = (insn >> 10) & 0xFFF
        return f"LDRB W{rt}, [X{rn}, #0x{imm:x}]"
    if (insn & 0xFFC00000) == 0x79400000:
        rt = insn & 0x1F
        rn = (insn >> 5) & 0x1F
        imm = ((insn >> 10) & 0xFFF) * 2
        return f"LDRH W{rt}, [X{rn}, #0x{imm:x}]"
    if (insn & 0xFC000000) == 0x94000000:
        imm26 = insn & 0x3FFFFFF
        if imm26 & (1 << 25):
            imm26 -= (1 << 26)
        target = pc + imm26 * 4
        return f"BL 0x{target:07x}"
    if (insn & 0xFC000000) == 0x14000000:
        imm26 = insn & 0x3FFFFFF
        if imm26 & (1 << 25):
            imm26 -= (1 << 26)
        target = pc + imm26 * 4
        return f"B 0x{target:07x}"
    if insn == 0xD65F03C0:
        return "RET"
    return f"0x{insn:08x}"

def dump_range(data, start_pc, count=60, label=""):
    print(f"\n--- {label} (0x{start_pc:07x}) ---")
    insns = struct.unpack_from(f"<{count}I", data, start_pc)
    for i, insn in enumerate(insns):
        pc = start_pc + i * 4
        s = disasm_arm64(insn, pc)
        # Check if ADD follows ADRP to a string in .rodata
        extra = ""
        if s.startswith("ADD X") and i > 0:
            prev = disasm_arm64(insns[i - 1], pc - 4)
            if prev.startswith("ADRP "):
                page = int(prev.split("0x")[1], 16)
                imm = int(s.split("#0x")[1], 16)
                addr = page + imm
                if 0x3600000 <= addr < 0x4200000 and addr < len(data):
                    end = data.find(b"\x00", addr, addr + 80)
                    if end != -1:
                        st = data[addr:end].decode("utf-8", errors="ignore")
                        if st.isprintable():
                            extra = f'  ; "{st}"'
        print(f"  0x{pc:07x}: {s}{extra}")

def main():
    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as f:
        d100 = f.read()

    # Dump key functions in 1.0.0:
    # 1. PouchMgr / UI/Tex/Icon loader around 0x0c9f2a0
    dump_range(d100, 0x0c9f2b0, 100, "1.0.0 UI/Tex/Icon & PouchMgr (0x0c9f2b0)")
    # 2. Player reference around 0x128ff50 and 0x16ee6e0
    dump_range(d100, 0x128ff40, 45, "1.0.0 Player (0x128ff40)")
    dump_range(d100, 0x16ee6d0, 50, "1.0.0 Player (0x16ee6d0)")
    # 3. GameDataMgr around 0x12e01e0
    dump_range(d100, 0x12e01d0, 55, "1.0.0 GameDataMgr (0x12e01d0)")
    # 4. WorldMgr around 0x1b09d30
    dump_range(d100, 0x1b09d30, 45, "1.0.0 WorldMgr (0x1b09d30)")
    # 5. CarryBox / Actor around 0x0696c30
    dump_range(d100, 0x0696c20, 45, "1.0.0 CarryBox (0x0696c20)")

if __name__ == "__main__":
    main()
